# 04. Import your Claude conversation history

Your past Claude chats hold decisions, rules and prompts you already paid for. This step turns them into notes without importing the noise.

## 1. Request the export
In [claude.ai](https://claude.ai): Settings, Privacy, **Export data**. You receive an email with a download link. Download it. A large export can come as several zips: `conversations-...` holds the chats, `projects-...` your project instructions and files, `memories-...` what Claude remembered about you. (The author used these steps. Menu names change from time to time, so look for "Export data" under privacy or account settings.)

## 2. Store it untouched
```
raw/exports/claude/<export-date>/   <- put the zip or zips here, do not unzip into the wiki
```
Never edit it. Keep a copy of the zip's name and date in `wiki/log.md`.

## 3. List the titles (no content is read)
```powershell
python -I -X utf8 scripts/list_export_titles.py raw/exports/claude/<export-date>/<file>.zip --out outputs/claude-titles.md
```
Use the zip that has `conversations` in its name. The script prints number, date, title and message count. A count of 0 means the export holds no text for that chat. If the layout is different from what the script knows, it says so and stops.

## 4. Group and decide
Open `outputs/claude-titles.md` and ask the agent:
```text
Group these conversation titles into categories. Use titles only; do not open any conversation.
Show a table: group, how many conversations, example titles, and a suggested TAKE / SKIP / LATER.
Write nothing yet.
```
You decide each row (see [03 scope rule](03-scope-rule.md)). The agent writes your answers as a decision page.

After your decision the agent reads only the chats you marked TAKE, by their number in the list. It never opens a chat marked SKIP:
```powershell
python -I -X utf8 scripts/list_export_titles.py raw/exports/claude/<export-date>/<file>.zip --read 3,7-9
```
Take a few at a time, about five. Then say `Show me what you would write from these chats, and wait for my yes.`

## 5. Where each kind goes
| Kind of conversation | Where it goes |
|---|---|
| Knowledge about your topics | one page per reusable idea in `wiki/lessons/`, `wiki/rules/` or `wiki/sources/`, linked to the topic's hub; not one long summary per topic |
| Off-topic but worth keeping | `conversations/<conversation-name>/<conversation-name>.md` (one folder per chat, the note has the same name) |
| Project instructions and "master prompts" | latest version verbatim in `raw/`, a short summary in `wiki/rules/` |
| Production chats (writing a script, naming a video, etc.) | NOT turned into notes. Only the **lessons, corrections and final rules** are extracted, with the project name written next to each |
| Chats you decided to SKIP | stay in the raw zip only |

In the same operation the agent makes the [hub page and links](02-vault-structure.md#hub-pages-how-the-graph-gets-its-balls) for every topic. Without them the import is not finished.

## 6. Mark privacy
Any note under `conversations/` gets `privacy: private` or `privacy: internal` in its frontmatter. The doctor warns if the field is missing.

## 7. Update and log
Agent updates `wiki/INDEX.md`, appends to `wiki/log.md`, and runs the doctor. Only then is the import done.

## Why not import everything?
- Production chats are long and repetitive. The lasting value is the correction you made ("never open with a question") and the final prompt, not the 40 drafts.
- Chats often contain other people's data or things you typed in a hurry.
- A wiki that is 90 percent chat logs cannot be searched usefully.
