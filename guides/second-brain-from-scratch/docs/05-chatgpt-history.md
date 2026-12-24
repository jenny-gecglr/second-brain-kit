# 05. Import your ChatGPT history

This chapter brings your **old chats** in. To let ChatGPT itself work in the vault, see [step 7 of the setup](01-setup-from-zero.md#step-7-connect-chatgpt-to-the-same-vault-optional).

Same method as [04](04-claude-history.md). The differences are the export and one extra risk: shared accounts.

## 1. Request the export
In [ChatGPT](https://chatgpt.com): your profile, Settings, **Data controls**, **Export data**. You get an email with a download link that expires, so download the zip promptly. (The author used these steps. OpenAI changes menu names and link lifetime.)

## 2. Store it untouched
```
raw/exports/chatgpt/<export-date>/
```

## 3. List titles
```powershell
python -I -X utf8 scripts/list_export_titles.py raw/exports/chatgpt/<export-date>/<file>.zip --out outputs/chatgpt-titles.md
```
Large exports split the chats into `conversations-000.json`, `conversations-001.json` and so on; the script joins them. After your decision, read only the chosen chats with `--read 3,7-9`, as in [04](04-claude-history.md).

A large history can have hundreds of conversations. Do not let an agent read them all. Work from the title table only, in groups.

## 4. Group, then decide
Ask the agent to group the titles (titles only), and decide TAKE / SKIP / LATER per group as in [03](03-scope-rule.md).

## Shared account warning
If anyone else ever used your ChatGPT account (a partner, a sibling, a colleague), their chats are in your export. **Mark those groups yourself.** Do not let the agent guess whose chat it is. Notes about another person go in a clearly named folder with `privacy: private`, or are skipped.

## Using ChatGPT history as the "second opinion"
Imported conversations can be useful as sources for rules and lessons. Treat them like any other source: summarise, label with `[SOURCED]` and the conversation title, and do not copy long passages.

## What a good result looks like
- A decision page listing the groups and the choices.
- One hub page per topic you took (for example "marketing", "language learning") that links the notes beneath it, and those notes link back (see [hub page and links](02-vault-structure.md#hub-pages-how-the-graph-gets-its-balls)).
- A log line per import.
- Skipped groups exist only in the raw zip.
