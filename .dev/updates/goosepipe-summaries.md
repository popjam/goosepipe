# Update summaries and order (goosepipe slug `goosepipe-summaries`)

Asked 2026-12-19 (via the Personal Assistant): on the Updates list, put every active update at the top,
and give each update a short plain-English summary of what it was for, written for a reader who doesn't
know what was changed.

## Decisions
- **Summary field.** Each update in `~/.goosepipe/updates.json` gets `summary`: one or two sentences,
  plain English, no jargon or file/function names, max 240 characters. Published as `summary` (string or
  null) in the public `updates.json`.
- **Setting it.** `gp-update summary <slug> "<text>"`, plus `--summary "<text>"` on `add`, `start` and
  `log`. `start`/`log` on an entry with no summary still work but print a warning to stderr, so agents
  following the old skill don't break.
- **Order.** `publish` writes active updates (percent < 100) first, then finished ones; each group most
  recently updated first (`updated` desc, entries with no `updated` last). The private state keeps its own
  order. Sorting at publish means goosepipe.com/updates and JLauncher (which both follow file order) get it
  for free.
- **goosepipe.com/updates.** Summary shown under the name row, muted 13px, for active and finished
  updates. No label.
- **JLauncher.** List rows stay one line (project rule: no second line). The update's page shows the
  summary first, as a card titled "About" (the existing "Summary" card on finished updates is the
  orchestrator's closing note and stays). `GoosepipeUpdates.Update` gains `summary`.
- **Agents write it.** The goosepipe-update skill and the "Progress on goosepipe" section of the global
  AGENTS.md say to pass `--summary` on `add`/`start` (and refresh it with `summary` if the job changes),
  with a good and a bad example.
- **Backfill.** Write summaries for the existing 46 entries from their thread titles, T3 threads and the
  projects' git logs.

## Tasks
| id | what | owner | state |
|---|---|---|---|
| t1 | gp-update: summary field/command/flags, publish order | orchestrator (Opus) | |
| t2 | goosepipe.com/updates shows summary | orchestrator | |
| t3 | JLauncher update page "About" card, parse `summary`, test | orchestrator | |
| t4 | skill + global AGENTS.md | orchestrator | |
| t5 | backfill summaries | Opus subagent drafts, Neon text pass | |

## Progress
- Spec written; Neon second opinion requested.

## Waiting on James
- Nothing yet.
