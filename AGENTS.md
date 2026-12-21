# goosepipe

The static site at goosepipe.com, served by GitHub Pages from `main` (repo root). The home
page is a goose button whose menu links to the projects. `meowfia/` and `tama/` are published
here by other projects (Meowfia lab from `~/Mafia/meowfia`, Tama Encyclopedia from `~/tama`); change
them there, not here.

## Assistant
Command (WSL): `python3 ~/goosepipe/tools/assistant.py <action>`; `help` lists the actions.
It works on `origin/main` through a temporary worktree, so it is safe while other threads use
the checkout. Needs `gh` signed in (for the deploy status and redeploy).

- `status`: whether the site is up, whether the live site is on the latest commit of `main`,
  whether every menu link opens, and when Meowfia and Tama were last published.
- `links`: the links in the goose menu.
- `link-add <label> <path> [--at N]`: adds a menu link to a folder in the repo or an
  https:// address, and publishes it. Refuses paths that don't exist on `main`.
- `link-remove <label>`: removes a menu link and publishes it.
- `redeploy`: asks GitHub Pages to rebuild the site from `main`.

Needs James's yes first: `link-add` and `link-remove` (they change the public site). Show
him the `--dry-run` output when asking. `status`, `links` and `redeploy` need no yes.

Never output: `gh` tokens or anything from `gh auth`. Publishing Meowfia or Tama content
is not this tool's job; use those projects' own tools.
