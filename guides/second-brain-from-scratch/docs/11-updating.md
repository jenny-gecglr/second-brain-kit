# 11. Keeping the vault current

A second brain is only useful if it stays true. Updating is small, regular and always ends the same way: links, index, log, doctor.

## The closing routine (after every operation)
1. Every new page is linked with its hub, both ways; `python -I -X utf8 tools/link_check.py` shows what is missing ([Hub pages](02-vault-structure.md#hub-pages-how-the-graph-gets-its-balls)).
2. `wiki/INDEX.md` lists every new or changed page.
3. One line is appended to `wiki/log.md`: `- 2026-01-31 14:20 | INGEST | source -> pages | what changed | by Claude`.
4. `python -I -X utf8 tools/vault_doctor.py`, and the report is **read**. If raw files were added and the report shows no error for `raw/`, run it once more with `--snapshot`. That protects the new files too. (The optional vault checker has [its own snapshot](02-vault-structure.md#why-it-is-built-this-way).)

## Per source

| Source | How to update | What prevents duplicates |
|---|---|---|
| YouTube channel | run `youtube_list.py` again; only ids in `new_videos.txt` and `incomplete.txt` are processed | `_processed.json` resume file |
| Chat exports (Claude, ChatGPT) | request a new export, store it as a new dated folder in `raw/exports/`, list titles, import only conversations newer than the last import | the dated decision page records the last import |
| Gemini / Takeout | a new Takeout, same steps | same |
| Drive | re-run the folder map; compare counts with the stored map; open only new or changed files you choose | the map page |
| NotebookLM | re-list notebooks; add cards for new notebooks | the card list in `INDEX.md` |
| Your own rules | change one rule at a time through a decision page | `supersedes:` field |

## When a rule changes
- Add a new decision page with `supersedes:` and set the old one to `status: superseded`.
- A new rule applies from now on. Do not rewrite finished work unless you ask.
- In a long master prompt or rule file, never mention removed rules inside the file. History lives in decisions and the log.
- Keep the previous version of any master in `raw/` with the date.

## Weekly lint
Once a week (or after a big job) run the doctor and the link check, read the reports, and ask the agent for a short summary: counts, top three findings, proposed fixes. Fix **with approval, one at a time**. Then run the doctor again and show the count dropped.

## When the index gets long
The agent reads `wiki/INDEX.md` in every session, so a long index costs time and usage each time. When it no longer fits on a few screens, split it. Say:
```text
Split wiki/INDEX.md by subject. Make one page per part in wiki/, for example "Sources index" and
"Decisions index", with type: index in the frontmatter. INDEX.md keeps one line per part: its link and
when to open it. Copy INDEX.md to outputs/ first, lose no line, and show me the plan before you write.
```
From then on a new page is added to its part, not to `INDEX.md`. The doctor and the link check know pages with `type: index`: what they list counts as listed, and, as with `INDEX.md`, a link there does not replace a hub. The optional vault checker knows them too, from checker version 1.1.1: its README then says "What's new in v1.1.1". That is not the version number of the kit.

## Finished projects and old notes
Do not delete them, and do not move them to another folder: links that name the folder would break. Say `<project> is finished, archive it`. The agent then sets `status: archived` in the frontmatter of the hub page and moves its lines in the index under a heading `Archive`. Search and the graph still find the pages, and the index you read every day stays short. A rule or decision that no longer holds is a different case: see "When a rule changes" above.

## Things that go stale
- `[UNVERIFIED]` claims older than 14 days: check them or delete them (this is manual: the doctor counts them but does not read their age).
- Tool notes: tools change, so date your tool notes (`updated:`).
- Rules that no check script can measure: ask "can code verify this?" If not, mark the rule as "not measured".

## Scheduled tasks (optional)
You can schedule a recurring agent task (for example a weekly niche scan) so that it appends results to a page. Rules for scheduled tasks: it writes only what its rule page allows, it logs every run, and anything it cannot verify is labelled `[UNVERIFIED]`. Decide which scheduled tasks to keep: not every old task deserves a place in the vault.
