---
name: session-handoff-notes
description: Close an agent session cleanly and carry rule changes everywhere. Use when the user says "wrap up", "write a handoff", "start a new session", "from now on", "change this rule" or "apply this everywhere", or when the context window is about 25 percent full or the job is finished.
---

# session-handoff-notes

Two things go wrong between sessions: the next one does not know where the work stands, and it follows a rule that was changed yesterday. Part A writes a handoff note that can be checked. Part B finds every place where an old rule is still written.

## Setup check (first run)

| Tool | Check | If it is missing |
|---|---|---|
| Python 3 | `python --version` | Install Python 3 |
| Both scripts | `python -B -X utf8 ~/.claude/skills/session-handoff-notes/scripts/selftest.py` ends with `SELFTEST OK` | Do not rely on the checks until it does |
| A log file | The project has a file with lines that start with a date | Ask the user whether to start `log.md` |
| Where rules are written | List the project instruction file (such as `CLAUDE.md`), prompts, scripts, workflow documents, skills and their installed copies, scheduled tasks, rule pages, memory notes | Ask the user before searching |

## Part A: close a session

**When.** At about 25 percent of the context window or when the job is finished, whichever comes first. Stop starting new work and hand over. Keep one job per conversation: when the user opens a new topic in an old conversation, or comes back to it the next day, say so in one line and do the work anyway.

**Why 25 percent.** On a window of 1 million tokens it is about 250,000 tokens. Every message reads the whole conversation again, so 80 percent was far too late and used up the plan's limit. Going very low does not work either: 14 measured conversations already stood at 121,000 to 125,000 tokens before any work. On a smaller window, look at how full a new conversation is and set the level well above that.

1. **Create the note.** On a long job, do this early and keep the note current.

   ```
   python -B -X utf8 ~/.claude/skills/session-handoff-notes/scripts/handoff.py new notes/HANDOFF_YYYY-MM-DD.md --root . --since 4
   ```

2. **Let a small model draft it.** Give it the written messages of the conversation without tool output, and ask it to fill every section from what really happened, with `none` where there is nothing. Keep it short: at most 15 lines of content, headings not counted. If no small model is available, write the note yourself. When a private or financial subject came up, the note only says that a private topic was discussed.
3. **Decisions made for the user.** If the user handed the work over, each choice you made gets one line with `because`, so it can be reviewed. On a long job, collect these lines in a decisions file and name it in the note. Do not change prompts, workflow documents, rules or shared copies during handed-over work: list the changes you would make and ask at the end.
4. **Pending actions.** Anything that costs money or credits, renders for a long time, uploads or publishes is listed under `Waiting for approval`. It is not run while closing. State whether background processes are still running.
5. **Check the note.** The main session checks the draft against the files and the conversation, because a small model can be wrong. Then run the script, fix what it reports and run it again. A stale file (H05) means the file changed after the note was written: read the change, then update the note.

   ```
   python -B -X utf8 ~/.claude/skills/session-handoff-notes/scripts/handoff.py check notes/HANDOFF_YYYY-MM-DD.md --root .
   ```

6. **Show a summary on screen,** at most 20 lines: what was done, with file paths; what is not finished; what waits for approval; each new decision or lesson and where it would be recorded; the next step in one sentence.
7. **Record it.** Ask before writing: "Shall I record this in the project log and notes?" For a new topic, first ask whether it belongs in the notes at all. After a yes, write the decisions and lessons, update the page that shows the current state (the status page, if the project has one) and add one log line per piece of work. The line starts with the date and names the work folder (`- YYYY-MM-DD | outputs/<folder> | what was done`), dated by the computer clock, never ahead of today. Then run this until it reports 0:

   ```
   python -B -X utf8 ~/.claude/skills/session-handoff-notes/scripts/handoff.py unlogged --root . --log log.md --work outputs
   ```

   If a file listed in the note was changed here, run `check` once more. If there is no answer yet, list the question under `Open decisions`; the handoff does not wait for it.
8. **Open the next conversation.** Give the user the note's path.
   - Job not finished: start a clean conversation without asking, if your tool can, and give it the note's path as its task. Otherwise ask the user to open it. It is a new conversation, not a compacted or copied one: a copy carries the whole old context along.
   - Job finished: tell the user to start a new conversation for the next job.
   - If you start several conversations for one job, write the same limit and the same handoff steps into each task.

The next session reads the project instructions, the log's last lines and the note before doing anything. When asked where things stand, it also looks at the dates in the work folders, not only at the log.

## Part B: change a rule everywhere

1. **Write the decision in one sentence,** with the user's words and the date (`[USER YYYY-MM-DD]`). If the scope is unclear (which project, which task), ask one question.
2. **Search for the old form** with several word and number variants (a time, a count, a key word) across every location from the setup check.

   ```
   python -B -X utf8 ~/.claude/skills/session-handoff-notes/scripts/find_old_rule.py <folder> <folder> --time 20:00 --term "evening report"
   python -B -X utf8 ~/.claude/skills/session-handoff-notes/scripts/find_old_rule.py <folder> --number 3 --unit round
   ```

   A number written as a bare constant may not stand next to its unit, so also run `--number` without `--unit` and read the result. Handoff notes record the past: add `--history "*HANDOFF*"`.
3. **Look for rules that contradict it.** The search finds the old form, not a different rule about the same thing. Open the rules that sound similar. If one of them contradicts the new rule, ask the user which one holds.
4. **Show the list:** file, line, old text, new text, and wait for the user's yes. It also covers the record in step 6. Change only the places the user's words cover. Ask about anything beyond that scope (another project, an exception).
5. **Change:** back up first. For versioned files (prompt, workflow) open a new version instead of overwriting. Look before writing: another session may already have created a file with the same name. If the rule is measured by a check tool, update the tool and run its tests too.
6. **Record** the decision: a decision page with a meaningful name, the index, one log line. The page names the rule it replaces, and says which check measures it, or why none can. Choose the place yourself and tie it to the task it applies to, so it is read when that task starts, then tell the user in one line where it is. Historical records (older decision pages, logs) are not changed.
7. **Verify:** run the same search again. For any old line that remains, say why. List remote or published copies that are now behind; do not send anything by yourself. Files under `NOT SEARCHED` are mentioned to the user.

## Never

- Never write a log line, project note or decision page without approval. The handoff note itself needs none.
- Never fill the note with guesses. If you do not know whether something finished, it is `Not finished`.
- Never run a paid, publishing or destructive action as part of closing.
- Never edit history files to match a new rule.
