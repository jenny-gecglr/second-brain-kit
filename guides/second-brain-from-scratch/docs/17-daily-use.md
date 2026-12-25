# 17. Daily use: what to say

You do not need commands. Open the agent in your vault folder and talk. These sentences are enough for almost every day.

| You say | What happens |
|---|---|
| `Add this to my second brain: <text, file or link>` | the agent shows what it would write and where; after your yes it writes the pages, links them to their hub, and updates the index and the log |
| nothing special, you just work or chat | when a decision, a lesson or something new worth keeping comes up, the agent asks right then: `Shall I save this to the second brain?` You answer yes or no |
| `What do I know about <topic>?` | it answers from your notes and names the pages it used |
| `Note: <text>` | one line under Notes in `Notes and tasks.md`; no questions, no wiki page |
| `Task: <text>` | one line under Tasks |
| `Show my tasks` | the open tasks, in the chat |
| `Done: <task>` | the task moves to Done, with the date |
| `From now on <new rule>` | it looks for the old rule everywhere, shows you the decision page and the places to change, and writes them after your yes |
| `Check the parts` | before a guide or a summary is called finished: its parts are counted in the source and compared with the result |
| `Review the month` | what you learned, which decisions worked, which are out of date and what is open; you choose what changes |
| `Deep clean` | the long instruction files are measured, and repeats and contradictions are listed; only what you approve is changed |
| `Link check` | what is not connected yet, with proposals |
| `Check the vault` | the doctor runs and you get the top findings |
| `<project> is finished, archive it` | its hub page is marked as archived and its lines in the index move under `Archive`; nothing is deleted |
| `Wrap up` | what was done, what is open, and which decisions and lessons are worth saving; it saves what you approve |

## Notes are not the wiki
A quick note is for remembering. The wiki is for what you want to find and connect in a year. Once a week say `Look at my notes and propose which ones belong in the wiki`.

## End a session with "wrap up"
The agent asks during the work, but something can still slip through. `Wrap up` collects what was missed while the agent still remembers the session. If you forget it, the next session still sees the last sessions through `tools/recent_sessions.py`.

## From your phone
Claude Code can show a session from your PC on your phone, so a thought on the way becomes a note in the vault:
1. On the PC, open Claude Code in your vault folder and type `/remote-control`. It shows a link.
2. On the phone, open the Claude app, go to **Code** and choose the session. (Or open the link in a browser.)
3. Write `Note: ...` or `Task: ...` as you would on the PC.

The PC must stay on, with Claude Code open. It works with a paid Claude plan, not with an API key; [Anthropic's page](https://code.claude.com/docs/en/remote-control) has the current details. If the PC is off, write the thought in any notes app and paste it in later.

## Saving web pages
Put articles in `raw/clippings/`. The official [Obsidian Web Clipper](https://obsidian.md/clipper) saves a page as a markdown file from your browser; choose that folder as the location. Then say `Add the new files in raw/clippings to my second brain`.

## A week, for example
- **Any day:** ask, add, note, task.
- **End of a work session:** `Wrap up`.
- **Once a week:** `Check the vault`, `Link check`, and the notes question above.
- **Once a month:** `Review the month` ([chapter 11](11-updating.md)) and the restore test ([chapter 12](12-backup.md)).
- **Now and then:** `Deep clean`, when the instruction files have grown.
