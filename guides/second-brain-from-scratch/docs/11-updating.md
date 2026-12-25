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

## A rule that is written but not opened
A rule helps only if the agent opens it before the job. With ten rule pages, nobody remembers which ones belong to a title and which to a newsletter. So `skills/Rule-map.md` holds one table: the job, the words that name it, and the rule pages to open. The agent adds a row when it writes a new rule page.
```text
| Write the newsletter | newsletter, recipe, draft | `wiki/rules/newsletter-recipe-rules.md` |
```
At the end of the job the agent writes one line, "Rules checked:", with each rule and whether it was followed. To see rule pages that are on no row, rows whose page is gone, and rows the script cannot use:
```powershell
python -I -X utf8 tools/rule_reminder.py --check
```
**Optional: let a script remind the agent.** Claude Code can run the reminder each time you send a message. If a word from the table is in it, the agent gets the names of the pages. Ask: `Add the rule reminder hook from chapter 11 to .claude/settings.json in this vault. Keep what is already in the file and show me the change first.` This is the hook:
```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "hooks": [ {
        "type": "command",
        "command": "python",
        "args": ["-I", "-X", "utf8", "-c",
          "import os,runpy,sys; p=sys.argv[1]; sys.argv=[p,'--hook']; os.path.isfile(p) and runpy.run_path(p, run_name='__main__')",
          "${CLAUDE_PROJECT_DIR}/tools/rule_reminder.py"]
      } ] }
    ]
  }
}
```
Then restart Claude Code in the vault folder. To switch it off, remove the block. The script only reads the map. The long line in the hook first looks whether the script is still there, so a moved or deleted script does not stop your messages. It finds words, not meaning: it reminds, it cannot tell whether a rule was followed well. ChatGPT's Codex reads the same map, because `AGENTS.md` tells it to.

## Did anything get lost? The parts list
A summary, a guide or a copy of a method can look finished and still miss the most important part. Counting works better than reading it once more:
1. The agent lists every part of the **source** first, before it looks at the finished work. A list made from the finished work misses exactly what was forgotten.
2. It makes the work.
3. A script compares the two:
```powershell
python -I -X utf8 tools/parts_check.py outputs/parts-lists/my-guide.json
```
Say `Check the parts` and the agent writes the list and runs the script. A part that is left out on purpose stays on the list with its reason, so you can disagree. The form of the list is at the top of `tools/parts_check.py`. The script finds words, not quality, and it cannot see a part that nobody put on the list.

## Weekly lint
Once a week (or after a big job) run the doctor, the link check and `rule_reminder.py --check`, read the reports, and ask the agent for a short summary: counts, top three findings, proposed fixes. Fix **with approval, one at a time**. Then run the doctor again and show the count dropped.

## When the index gets long
The agent reads `wiki/INDEX.md` in every session, so a long index costs time and usage each time. When it no longer fits on a few screens, split it. Say:
```text
Split wiki/INDEX.md by subject. Make one page per part in wiki/, for example "Sources index" and
"Decisions index", with type: index in the frontmatter. INDEX.md keeps one line per part: its link and
when to open it. Copy INDEX.md to outputs/ first, lose no line, and show me the plan before you write.
```
From then on a new page is added to its part, not to `INDEX.md`. The doctor and the link check know pages with `type: index`: what they list counts as listed, and, as with `INDEX.md`, a link there does not replace a hub. The optional vault checker knows them too, from checker version 1.1.1: the "What's new" heading in its README shows the version (1.1.1 or higher). That is not the version number of the kit.

## Finished projects and old notes
Do not delete them, and do not move them to another folder: links that name the folder would break. Say `<project> is finished, archive it`. The agent then sets `status: archived` in the frontmatter of the hub page and moves its lines in the index under a heading `Archive`. Search and the graph still find the pages, and the index you read every day stays short. A rule or decision that no longer holds is a different case: see "When a rule changes" above.

## Once a month: look back
The weekly check looks at the files. This one looks at what is in them. Say `Review the month`. The agent reads last month's log lines, decisions and lessons, and shows a short list:
- what you learned,
- decisions that worked,
- decisions that did not work or are out of date,
- what is still open.

Each point names its page or log line. If there is no evidence, it says "unknown". You choose what changes; nothing is written before your yes. A scheduled task can start the review on the first day of the month, but let it only read and ask.

## Deep clean: when the instruction files have grown
`AGENTS.md`, `CLAUDE.md`, long rule pages and skills are read again and again. They collect repeats, rules that contradict each other and rules you dropped long ago. When a file has clearly grown, or the agent starts to miss rules, say `Deep clean`:
1. **Measure.** A script counts the characters of each file, so you start with the largest.
2. **List.** The agent shows repeats, contradictions and outdated rules in one list: file, problem, proposed change, where the text goes. When two rules disagree, you say which one holds.
3. **Back up.** The files on the list are copied outside the vault first.
4. **Edit** only what you approved.
5. **Compare** the old and the new files, so that no rule got lost on the way.

You can do this with the agent alone. The optional [vault checker](https://github.com/jenny-gecglr/second-brain-kit/tree/main/skills/obsidian-second-brain-vault-checker) has scripts for steps 1 and 5, `deep` and `kept`, and points at repeats and rules that may contradict each other.

## Things that go stale
- `[UNVERIFIED]` claims older than 14 days: check them or delete them (this is manual: the doctor counts them but does not read their age).
- Tool notes: tools change, so date your tool notes (`updated:`).
- Rules that no check script can measure: ask "can code verify this?" If not, mark the rule as "not measured".

## Scheduled tasks (optional)
You can schedule a recurring agent task (for example a weekly niche scan) so that it appends results to a page. Rules for scheduled tasks: it writes only what its rule page allows, it logs every run, and anything it cannot verify is labelled `[UNVERIFIED]`. Decide which scheduled tasks to keep: not every old task deserves a place in the vault.
