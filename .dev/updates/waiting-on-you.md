# Waiting on you (goosepipe slug `waiting-on-you`)

Moderate update. Orchestrator: Opus 5.5 (T3 thread e4075912…, PC).

## Problem
An update whose only remaining work needs James (e.g. `pc-stats`: the Mac is asleep and needs the new
T3 Mod build installed) still looks mid-build: "53% · Phase Build · Step: Done on the PC and phone; the
Mac updates when it wakes". There is no update-level "waiting on James" state with a reason.

## Decisions
1. **gp-update** (`~/.goosepipe/bin/gp-update`, PC/WSL, not in git; back it up before editing):
   - New command `gp-update wait <slug> "<reason>"` sets the update's waiting reason; `gp-update wait <slug> ""`
     clears it. Reason follows the Summaries rules: one plain sentence saying what James has to do
     ("Open the Mac so it can install the update."), 120 characters max, public, nothing private.
   - Cleared automatically by `finish`, `start` and `log` (the job moved on or ended). Not by `done`, `phase`,
     `step` or `beat`: the agent that set it clears it when the blocker is gone.
   - Setting or clearing it stamps `updated` (it's a change of state the owner should see at the top).
   - Public JSON gains `waiting`: the reason string, or null. `list` prints it.
2. **goosepipe.com/updates**: an unfinished update with `waiting` shows an amber line
   "Waiting on you: <reason>" (same box style as health lines), and the "No check-in for …: may have stopped"
   warning is suppressed while waiting (waiting on James is not a stall). The step line is hidden while waiting
   (the reason replaces it). Lanes still show.
3. **JLauncher** (T3 › Updates):
   - Parse `waiting` into `Update.waiting`.
   - Update page (Progress card): when waiting and not finished, a line under the bar/summary reading
     "Waiting on you" (amber, bold) with the reason under it; the Step row is hidden.
   - Updates list row: value "Waiting" in amber instead of the percent (fits 320 px).
   - T3 menu / Projects hint ("55%") unchanged.
4. **Docs**: goosepipe-update SKILL.md (command, when to use, JSON field) and global AGENTS.md
   "Progress on goosepipe": when an update's only remaining work needs James (an approval, a physical action
   like waking the Mac, a sign-in), set `gp-update wait`; clear it once unblocked.
5. **pc-stats**: set `wait` with a reason; tick test and check phases (done on PC and phone per its thread),
   leave release open until the Mac installs.

## Tasks (owner: orchestrator)
- cmd: gp-update `wait` + JSON field
- page: goosepipe.com/updates rendering
- launcher: JLauncher card + list row, unit test for parse, phone build
- docs: SKILL.md + AGENTS.md
- pcstats: apply to pc-stats

## Progress
- Spec written; Neon second opinion pending.
