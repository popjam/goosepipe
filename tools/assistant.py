#!/usr/bin/env python3
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

REPO = os.path.expanduser(os.environ.get("GOOSEPIPE_REPO", "~/goosepipe"))
SITE = os.environ.get("GOOSEPIPE_SITE", "https://goosepipe.com")
GH_REPO = "popjam/goosepipe"
SECTIONS = {"meowfia": "Mafia/meowfia project", "tama": "tama project"}

HELP = """goosepipe assistant tool

Usage: python3 tools/assistant.py <action> [args]

Read-only:
  help                          List these actions.
  status                        Is goosepipe.com up, is the live site on the latest commit,
                                does every menu link open, and when each section last changed.
  links                         The project links in the goose menu on the home page.

Need James's yes first (they change the public site):
  link-add <label> <path> [--at N] [--dry-run]
                                Add a link to the goose menu (path: a folder in the repo such as
                                "meowfia/", or an https:// address). --at puts it at position N (1 = top).
  link-remove <label> [--dry-run]
                                Remove a link from the goose menu.

No yes needed (republishes what is already live):
  redeploy                      Ask GitHub Pages to rebuild the site from main.

The Meowfia and Tama pages are published by their own projects; see AGENTS.md."""


def fail(msg, code=1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def run(args, cwd=None, check=True):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        fail(f"{' '.join(args[:3])} failed: {(p.stderr or p.stdout).strip()[:300]}")
    return p


def git(*args, cwd=None, check=True):
    return run(["git", *args], cwd=cwd or REPO, check=check).stdout.strip()


def gh_api(path, method="GET"):
    p = run(["gh", "api", "-X", method, path], check=False)
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout or "null")
    except json.JSONDecodeError:
        return None


def http_code(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, method="GET", headers={"User-Agent": "goosepipe-assistant"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(1 + attempt)
    return None


NAV_RE = re.compile(r'(<nav class="ring"[^>]*style="--n: )(\d+)(">)(.*?)(\n\s*</nav>)', re.S)
LINK_RE = re.compile(r'<a href="([^"]*)" style="--i: \d+">(.*?)</a>')


def parse_links(html):
    m = NAV_RE.search(html)
    if not m:
        fail("could not find the goose menu in index.html")
    return [(label, href) for href, label in LINK_RE.findall(m.group(4))]


def render_links(html, links):
    m = NAV_RE.search(html)
    indent = re.search(r"\n(\s*)<a ", m.group(4))
    pad = indent.group(1) if indent else "        "
    body = "".join(f'\n{pad}<a href="{href}" style="--i: {i}">{label}</a>' for i, (label, href) in enumerate(links))
    return html[: m.start()] + m.group(1) + str(len(links)) + m.group(3) + body + m.group(5) + html[m.end():]


def main_html():
    git("fetch", "-q", "origin")
    return git("show", "origin/main:index.html")


def cmd_links(_args):
    links = parse_links(main_html())
    if not links:
        print("The goose menu has no links.")
    for n, (label, href) in enumerate(links, 1):
        print(f"{n}. {label} -> {href}")


def cmd_status(_args):
    git("fetch", "-q", "origin")
    head = git("rev-parse", "origin/main")
    subject = git("log", "-1", "--format=%s (%cs)", "origin/main")
    code = http_code(SITE + "/")
    print(f"Site: {SITE} {'up' if code == 200 else 'DOWN'} ({code or 'no answer'})")
    build = gh_api(f"repos/{GH_REPO}/pages/builds/latest")
    if build is None:
        print("Deploy: could not read GitHub Pages (is gh signed in?)")
    else:
        live = (build.get("commit") or "")
        state = build.get("status")
        if live == head and state == "built":
            print(f"Deploy: live site is on the latest commit: {subject}")
        elif state in ("building", "queued"):
            print(f"Deploy: {state}, live site will update shortly. Latest commit: {subject}")
        elif live == head:
            print(f"Deploy: last build {state}. Latest commit: {subject}")
        else:
            print(f"Deploy: live site is behind main ({live[:7]} live, {head[:7]} on main, build {state}). Latest: {subject}")
    links = parse_links(git("show", "origin/main:index.html"))
    print("Menu links:")
    for label, href in links:
        url = href if re.match(r"https?://", href) else f"{SITE}/{href}"
        c = http_code(url)
        print(f"  {label} -> {href}: {'ok' if c == 200 else 'BROKEN'} ({c or 'no answer'})")
    print("Sections:")
    for name, source in SECTIONS.items():
        when = git("log", "-1", "--format=%cs", "origin/main", "--", name) or "never"
        print(f"  {name}: last updated {when}, published from the {source}")


def edit_menu(args, change, message):
    dry = "--dry-run" in args
    git("fetch", "-q", "origin")
    tmp = tempfile.mkdtemp(prefix="goosepipe-assistant-")
    wt = os.path.join(tmp, "wt")
    git("worktree", "add", "-q", "--detach", wt, "origin/main")
    try:
        path = os.path.join(wt, "index.html")
        with open(path, encoding="utf-8") as f:
            html = f.read()
        links = parse_links(html)
        new_links = change(links, wt)
        new_html = render_links(html, new_links)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_html)
        print("Menu now: " + ", ".join(label for label, _ in new_links))
        if dry:
            print("Dry run: nothing published.")
            print(git("diff", cwd=wt))
            return
        git("add", "index.html", cwd=wt)
        git("commit", "-q", "-m", message, cwd=wt)
        git("push", "-q", "origin", "HEAD:main", cwd=wt)
        print(f"Published: {message}. The live site updates within a few minutes.")
    finally:
        git("worktree", "remove", "--force", wt, check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def find(links, label):
    for i, (l, _) in enumerate(links):
        if l.lower() == label.lower():
            return i
    return -1


def cmd_link_add(args):
    pos = [a for a in args if not a.startswith("--")]
    at = None
    if "--at" in args:
        i = args.index("--at")
        try:
            at = int(args[i + 1])
        except (IndexError, ValueError):
            fail("--at needs a number")
        pos = [a for a in pos if a != args[i + 1]]
    if len(pos) != 2:
        fail("usage: link-add <label> <path> [--at N] [--dry-run]")
    label, href = pos
    if not re.fullmatch(r"[\w .'-]{1,30}", label):
        fail("label must be 1-30 letters, digits, spaces or . ' -")
    if re.search(r'[<>"\s]', href):
        fail("path must not contain spaces, quotes or < >")

    def change(links, wt):
        nonlocal href
        if find(links, label) >= 0:
            fail(f'the menu already has "{label}"')
        if not re.match(r"https://", href):
            if href.startswith(("http:", "/", "..")) or ":" in href:
                fail("path must be a folder in the repo (like meowfia/) or an https:// address")
            target = os.path.join(wt, href)
            if not os.path.exists(target):
                fail(f'"{href}" does not exist on main, so the link would be broken')
            if os.path.isdir(target) and not href.endswith("/"):
                href += "/"
        n = len(links) if at is None else max(0, min(len(links), at - 1))
        return links[:n] + [(label, href)] + links[n:]

    edit_menu(args, change, f"Hub menu: add {label}")


def cmd_link_remove(args):
    pos = [a for a in args if not a.startswith("--")]
    if len(pos) != 1:
        fail("usage: link-remove <label> [--dry-run]")
    label = pos[0]

    def change(links, _wt):
        i = find(links, label)
        if i < 0:
            fail(f'the menu has no "{label}" (it has: {", ".join(l for l, _ in links)})')
        return links[:i] + links[i + 1:]

    edit_menu(args, change, f"Hub menu: remove {label}")


def cmd_redeploy(_args):
    r = gh_api(f"repos/{GH_REPO}/pages/builds", method="POST")
    if r is None:
        fail("GitHub Pages refused the rebuild (is gh signed in?)")
    print("Rebuild requested. Run status in a minute or two to see it finish.")


ACTIONS = {
    "help": lambda a: print(HELP),
    "status": cmd_status,
    "links": cmd_links,
    "link-add": cmd_link_add,
    "link-remove": cmd_link_remove,
    "redeploy": cmd_redeploy,
}


if __name__ == "__main__":
    if not os.path.isdir(os.path.join(REPO, ".git")) and not os.path.isfile(os.path.join(REPO, ".git")):
        fail(f"{REPO} is not the goosepipe checkout")
    action = sys.argv[1] if len(sys.argv) > 1 else "help"
    if action not in ACTIONS:
        fail(f'unknown action "{action}". Run help for the list.')
    ACTIONS[action](sys.argv[2:])
