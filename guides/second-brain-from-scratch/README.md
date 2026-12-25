# Second Brain from Scratch

**Build your own second brain from zero: an Obsidian vault that an AI agent maintains for you, fed by the sources you choose (chat history, Google Drive, YouTube), checked by rules instead of trust, and backed up with a restore you have actually tested.**

*Guide, with a vault template and helper scripts*

A 17-part guide, an empty vault template, an invented filled-in example and helper scripts, for an Obsidian vault that Claude Code keeps for you. The vault is plain Markdown files, and nothing is written to it before you approve.

![A growing vault in Obsidian's graph view, zoomed out, with one color per folder](assets/graph-example.png)

*A growing vault: the author's own, in the graph view zoomed far out (names hidden). Every color is one folder; chapter 16 shows how to set that up. Yours starts much smaller, and that is fine.*

**Needs:** Windows 10 or 11, Obsidian, Python 3.8 or newer, Claude Code, and a cloud folder for the daily backup (Google Drive, OneDrive or Dropbox). Trying the example vault below needs only Python.

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Platform: Windows tested](https://img.shields.io/badge/platform-Windows%20tested-blue)
![Approval first](https://img.shields.io/badge/notes%20written%20only%20after-your%20approval-brightgreen)

## Try it on the example vault

The read-only doctor on the invented, filled-in example vault:

```powershell
git clone https://github.com/jenny-gecglr/second-brain-kit
cd second-brain-kit/guides/second-brain-from-scratch
python -I -X utf8 examples/filled-vault/tools/vault_doctor.py
```

```
VAULT DOCTOR: ERROR 0 | WARNING 0 | INFO 0
Report: outputs/vault-doctor/vault-doctor-report.md
```

It does not change any note. It rewrites one report file, `examples/filled-vault/outputs/vault-doctor/vault-doctor-report.md`. No git? Download the ZIP as in step 0 below.

## Quick start

0. Get the kit onto your PC: on the [second-brain-kit](https://github.com/jenny-gecglr/second-brain-kit) page click the green **Code** button, then **Download ZIP**, then right-click the zip and **Extract All**. (If you know git, `git clone` works too.) This guide is the folder `guides/second-brain-from-scratch` inside it; every path below starts there.
1. Install Obsidian, Python and Claude Code (full steps with commands in [01. Setup from zero](docs/01-setup-from-zero.md)).
2. Copy the folder `vault-template/` to a place of your own and open the copy in Obsidian. Everything your vault needs is inside it.
3. In that folder run `claude` and paste the first-run message ([docs/01, step 5](docs/01-setup-from-zero.md): open PowerShell in your vault folder, run `claude`, paste it; it also takes the first snapshot of `raw/`).
4. Run the doctor and expect `ERROR 0 | WARNING 0 | INFO 0`:
```powershell
python -I -X utf8 tools/vault_doctor.py
```
5. Required: set up the daily backup to a cloud folder with one command ([chapter 12](docs/12-backup.md)). Google Drive, OneDrive or Dropbox, whichever you already use.
6. Optional: connect ChatGPT to the same vault, so both agents follow the same rules ([docs/01, step 7](docs/01-setup-from-zero.md#step-7-connect-chatgpt-to-the-same-vault-optional)).
7. Bring in only the sources you use, one at a time, and skip the chapters for the rest. No single source is required.
8. Optional: make it yours, pick a theme and color the graph by folder ([chapter 16](docs/16-make-it-yours.md)).

**Contents:** [Try it](#try-it-on-the-example-vault) · [Quick start](#quick-start) · [Why](#why-this-exists) · [What it looks like](#what-it-looks-like) · [What you get](#what-you-get) · [What makes it different](#what-makes-it-different) · [How it works](#how-it-works) · [The guide](#the-guide) · [Requirements](#requirements) · [Who does what](#who-does-what) · [Publishing your own version](#publishing-your-own-version) · [Tested](#tested) · [Credits](#credits) · [License](#license)

## Why this exists

Most people who try a "second brain" end up with one of two things: a folder of notes they never open, or a pile of AI chat logs they cannot search. This kit takes a different route. Your notes are plain markdown files in a vault. One constitution file (`AGENTS.md`) tells any AI agent how to maintain it. Everything that comes in, from chat exports, Drive or YouTube, passes a scope decision first and a quality check after, and nothing is written to the wiki until you say yes.

**The idea behind it.** The pattern used here (raw sources you never edit, a wiki an AI agent writes and maintains, and a rules file that tells the agent how) comes from Andrej Karpathy's [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) idea file (April 2026). This kit is one practical, tested way to build it on Windows with Obsidian and Claude Code; it adds the import steps, the quality chain, the doctor and the backups.

It grew out of a real vault built over several weeks, and the guide keeps the mistakes that happened along the way, so you can skip them.

## What it looks like

![The same graph close up: every dot is a note, every line is a link between notes](assets/graph-example-zoom.png)

*Close up: every dot is a note and every line is a link. The big dots are hub pages that many notes point to.*

## What you get

| Piece | What it is |
|---|---|
| `vault-template/` | an empty, ready vault: folders, `AGENTS.md`, `CLAUDE.md`, index, log, page templates, a vault-doctor skill, and the tools and scripts below |
| `vault-template/tools/vault_doctor.py` | a health check that changes no note and writes only its own report: broken links, empty files, changed raw files, future dates, privacy fields |
| `vault-template/tools/link_check.py` | a read-only list of notes that are not connected yet: alone, without a hub page, linked one way, or named but not linked |
| `vault-template/tools/recent_sessions.py` | a read-only list of the last Claude Code and Codex (ChatGPT) sessions in the vault, so one agent can continue where the other stopped |
| `vault-template/tools/rule_reminder.py` | names the rule pages to open before a job, from the table in `skills/Rule-map.md`; can run by itself through an optional Claude Code hook |
| `vault-template/tools/parts_check.py` | compares a list of the parts of a source with the finished work and names what is missing |
| `docs/` | a 17-part guide from "download Obsidian" to "restore a backup" and "make it yours" |
| `examples/filled-vault/` | an invented, filled-in vault: decisions, a Drive folder map, one channel import with its check report, a lesson, a rule and a private note. The doctor reports 0 findings on it |
| `vault-template/scripts/list_export_titles.py` | lists the conversations in a Claude or ChatGPT export by title, then reads only the ones you chose |
| `vault-template/scripts/youtube_list.py` | lists a YouTube channel and keeps a resume file you update with `--mark`, so finished videos are not processed twice |
| `vault-template/scripts/youtube_details.py` | proposes which videos to take on a big channel, then collects the description links and chapter titles of the chosen ones |
| `schedule-backup.ps1`, `backup-vault.ps1` and `test-restore.ps1` in `vault-template/scripts/` | a daily zip backup to a cloud folder of your choice (Google Drive, OneDrive or Dropbox), set up with one command, and a restore test that proves it works |

## What makes it different

- **Scope before import.** Every source (Claude, ChatGPT, Gemini, Drive, YouTube, NotebookLM) starts with a titles-only list, a TAKE / SKIP / LATER decision by you, and a recorded decision page. Passwords, ID papers, finance and other people's data are on the default "never" list.
- **A quality chain, not trust.** Cheap models analyse, a different tool checks, a strong model writes a short check report, you approve, and only then is anything written. The producer never approves its own work.
- **A doctor that reads raw as evidence.** `raw/` is never edited; a snapshot lets the doctor flag any raw file that was deleted or changed (by size for every file, by content hash for files up to 50 MB).
- **Labels on every claim.** `[MEASURED]`, `[SOURCED]`, `[OWNER]`, `[UNVERIFIED]`: a reader can tell a computed number from a remembered one. The labels are a convention the agent follows; the doctor only counts `[UNVERIFIED]`.
- **Two agents, one vault.** Claude Code and ChatGPT's Codex follow the same `AGENTS.md`, and each session starts with a list of what the other one did last, also when nobody saved a handoff.
- **It asks at the right moment.** When a decision, a lesson or something new comes up while you work, the agent asks "Shall I save this to the second brain?" and saves only after your yes.
- **Rules that get opened, work that gets counted.** A rule map names the rule pages for each job before it starts, and a parts list, written from the source, shows what a finished guide or summary still misses.
- **Made for every day.** Say `note`, `task`, `from now on` or `wrap up` in the chat; the agent files it in the right place.
- **Linked, not just stored.** Every import ends with hub pages and links between the notes, so the graph shows topics with their notes around them instead of loose files.
- **A restore test, not just a backup.** The kit ships the script that unzips the newest backup and runs the doctor on the copy.
- **An archive you can use without the agent.** The vault is plain files in folders, with an index and a graph. When you need something, you can find it yourself in a few seconds (Obsidian's search, `wiki/INDEX.md`, the graph) instead of asking an AI and waiting for an answer that may be wrong.
- **Honest limits.** The doctor checks structure, not truth; the guide says so.

## How it works

The whole route, from an empty PC to a vault you use every day. Purple boxes are the points where you decide. Stages C to G repeat for every new source.

> [!IMPORTANT]
> **You do not need every box. No source in stage D is required: bring in the ones you use, skip the rest. Even one is enough.**
>
> **Required:** the vault, its rules file (`AGENTS.md`) and a daily backup to a cloud folder: Google Drive, OneDrive or Dropbox, your choice.
>
> **Optional:** every box with a dashed border; its text starts with "Optional". Whatever you do bring in still goes through your approval (E) and gets linked to your other notes (G).

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#1F3026","secondaryColor":"#1F3026","tertiaryColor":"#14201A","clusterBkg":"#14201A","clusterBorder":"#8F8E66","titleColor":"#C7B3A3"}}}%%
flowchart TD
    subgraph SA["A. Set up the empty vault (chapters 01, 02)"]
        direction LR
        A1["Install Obsidian, Python and Claude Code"] --> A2["Copy the vault template: folders, AGENTS.md with the rules, page templates, skills list"] --> A3["First run: vault doctor and first snapshot of raw/"] --> A4["The agent asks about you and your language, and fills in the first section of AGENTS.md"]
    end
    subgraph SB["B. Make it safe before it fills up (chapters 01, 10, 12)"]
        direction LR
        B1["Required: daily backup to a cloud folder (Google Drive, OneDrive or Dropbox)"] --> B2["Restore test on a copy"] --> B3["Privacy: three levels, and what never goes in"] -.-> B4["Optional: connect ChatGPT to the same vault and rules"]
    end
    subgraph SC["C. Decide what comes in (chapter 03; how to export or connect: 04 to 09)"]
        direction LR
        C1["Only for the sources you use: request your chat exports, connect Drive or NotebookLM"] --> C2["List titles and folder names only"] --> C3["Sort them into groups"] --> C4["You mark each group: take, skip or later"] --> C5["The choice is saved as a decision page"]
    end
    subgraph SD["D. Bring in only the sources you use, skip the rest (chapters 04 to 09, 17)"]
        direction LR
        D1["Optional: chats from Claude, ChatGPT or Gemini, also their saved instructions"] --> D6["What you bring in stays untouched in raw/: exports, transcripts, chosen files"]
        D2["Optional: Google Drive files and PDFs"] --> D6
        D3["Optional: web pages you clipped"] --> D6
        D4["Optional: YouTube channels and videos"] --> D6
        D5["Optional: NotebookLM notebooks"] --> D6
    end
    subgraph SE["E. Check before anything is written (chapter 14 and AGENTS.md)"]
        direction LR
        E1["A cheap model drafts summaries and rules"] --> E2["A different tool or script checks them"] --> E3["A strong model writes a check report"] --> E4["New notes are compared with your existing pages, conflicts are shown to you"] --> E5["You see the list and the check report, then approve"]
    end
    subgraph SF["F. Sort the notes into category folders (chapters 02, 13)"]
        direction LR
        F1["Sources, rules, decisions, lessons, formulas, tools"] --> F2["Other topics: one folder per conversation"] --> F3["Existing pages are updated first; a new page gets a meaningful name, its type and date, private ones also a privacy level"] --> F4["Every claim gets a label: measured, sourced, said by you, or unverified"]
    end
    subgraph SG["G. Connect the notes by topic, then back to C for the next source (chapter 02)"]
        direction LR
        G1["One hub page per channel and per topic with two or more pages, linked both ways"] --> G2["You name the main categories"] --> G3["Main hubs join the topics, one top page joins them all"] --> G4["Links between related topics"] --> G5["Link check, index and log updated, vault doctor, then a new snapshot of raw/"]
    end
    subgraph SH["H. Make the graph readable (chapter 16)"]
        direction LR
        H1["Optional: pick a theme"] --> H2["Folder colors in the graph: already set, change what you like"] --> H3["A new folder gets its own color"] -.-> H4["Optional: colored folder names in the sidebar"]
    end
    subgraph SI["I. Use it every day (chapters 01, 11, 17)"]
        direction LR
        I1["Ask, add, note, task, from the PC or the phone; answers name the pages they used"] --> I2["A job: the rule map names the rule pages to open first, a parts list shows what is still missing at the end"] --> I3["The agent asks: shall I save this decision or lesson? A changed rule: old versions are listed, you approve the edits"] --> I4["Wrap up: what is done, what is open, what is worth saving"] --> I5["The next session starts from the rules, the index, the log and the list of last sessions, so work you forgot to save shows up"]
    end
    subgraph SJ["J. Keep it healthy (chapters 11, 12, 17)"]
        direction LR
        J1["Add new videos and exports"] --> J2["Every week: vault doctor, link check, rule map check and your quick notes; you approve each fix"] --> J3["When needed, after your yes: split a long index, archive finished projects, recheck old unverified claims and tool notes"] --> J4["Deep clean: long instruction files are measured, repeats and contradictions are listed, you approve each edit"] --> J5["Once a month: the restore test, and a look back at what you learned and which decisions worked; you choose what changes"]
    end
    subgraph SK["K. Optional extras, last (chapter 15)"]
        direction LR
        K1["Optional: speech to text"] ~~~ K2["Optional: a second AI tool for the checks"] ~~~ K3["Optional: scheduled tasks"] ~~~ K4["Optional: a new skill. Its source and files are read first, you decide"]
    end
    SA --> SB --> SC --> SD --> SE --> SF --> SG --> SH --> SI --> SJ -.-> SK
    class A1,A2,B4,C1,D1,D2,D3,D4,D5,H4,I1,J1,K1,K2,K3 cBase
    class A4,C3,E1,E3,E4,F3,F4,G1,G3,G4,I2 cAgent
    class A3,B1,B2,C2,E2,G5 cTool
    class B3,C4,E5,G2,H1,H2,H3,I3,J2,J3,J4,J5,K4 cGate
    class C5,D6,F1,F2,I4,I5 cOut
    class B4,D1,D2,D3,D4,D5,H1,H4,K1,K2,K3,K4 cOpt
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cAgent fill:#C7B3A3,stroke:#8F8E66,color:#14201A,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#3F5B49,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#14201A,stroke-width:1.5px
    classDef cOpt stroke:#F2E8DD,stroke-width:2px,stroke-dasharray:6 4
```

| Stage | Do you need it? | What happens | Where it is explained |
|---|---|---|---|
| A. Set up | Yes | you install three programs and copy one folder; the first run checks the empty vault and fills in who you are and which language you want | [01](docs/01-setup-from-zero.md), [02](docs/02-vault-structure.md) |
| B. Make it safe | Yes: the cloud backup, the restore test and your privacy choice. ChatGPT is optional | a zip leaves the PC every day, and a restore test proves that it opens; you decide what never goes in; ChatGPT can join the same vault | [01](docs/01-setup-from-zero.md), [10](docs/10-privacy.md), [12](docs/12-backup.md) |
| C. Decide | Yes, for each source you bring in | titles only, nothing is read yet; you choose per group, and the choice is saved as a decision page | [03](docs/03-scope-rule.md) |
| D. Bring in | Your choice: every source is optional, and one is enough to start | one source at a time; the exports, transcripts and files you choose stay untouched in `raw/` | [04](docs/04-claude-history.md), [05](docs/05-chatgpt-history.md), [06](docs/06-gemini-history.md), [07](docs/07-google-drive.md), [08](docs/08-youtube-data.md), [09](docs/09-notebooklm-notebooks.md), [17](docs/17-daily-use.md) |
| E. Check | Yes, nothing is written without your approval | cheap agent, then a different tool, then a strong model; conflicts with your existing pages are shown to you; nothing reaches `wiki/` before your yes | [14](docs/14-quality-chain.md), [AGENTS.md](vault-template/AGENTS.md) |
| F. Sort | Yes | every page goes into its category folder, with a meaningful name, a type, a date and a label on each claim | [02](docs/02-vault-structure.md), [13](docs/13-lessons-and-pitfalls.md) |
| G. Connect | Yes, this is what makes it more than loose files | hub pages and links both ways join the notes of a topic, main hubs join the topics, one top page joins everything; then the index, the log and the checks | [02](docs/02-vault-structure.md) |
| H. Make it readable | Theme and sidebar colors are optional; the graph colors are already set, and a new folder gets its own | a theme, and one color per folder in the graph | [16](docs/16-make-it-yours.md) |
| I. Use it | Yes, this is what the vault is for | plain sentences in the chat; answers name their pages, the rules for a job are opened before it starts, and the agent asks before it saves a decision or a lesson | [01](docs/01-setup-from-zero.md), [11](docs/11-updating.md), [17](docs/17-daily-use.md) |
| J. Keep it healthy | Yes: the weekly check and the monthly restore test. The rest when you need it | a weekly check, a monthly look back and restore test, a deep clean of long instruction files, and a method for new exports, changed rules, old claims and a long index | [11](docs/11-updating.md), [12](docs/12-backup.md), [17](docs/17-daily-use.md) |
| K. Extras | Optional, all of it | only when you have a reason; a new skill is read before it is installed | [15](docs/15-optional-tools.md) |

## The guide

| # | Page | What it covers |
|---|---|---|
| 01 | [Setup from zero](docs/01-setup-from-zero.md) | Obsidian, Python, Claude Code, your first vault, first run, and connecting ChatGPT to the same vault |
| 02 | [Vault structure](docs/02-vault-structure.md) | folders, raw versus wiki, naming, frontmatter, links, hub pages for the graph |
| 03 | [Scope rule](docs/03-scope-rule.md) | what comes in, what stays out, decision pages |
| 04 | [Claude history](docs/04-claude-history.md) | export, list, decide, import |
| 05 | [ChatGPT history](docs/05-chatgpt-history.md) | same, plus the shared-account warning |
| 06 | [Gemini history](docs/06-gemini-history.md) | Google Takeout, gems |
| 07 | [Google Drive](docs/07-google-drive.md) | map first, open later; what never comes in; PDFs |
| 08 | [YouTube data](docs/08-youtube-data.md) | list, select, transcripts, summaries, resume file |
| 09 | [NotebookLM notebooks](docs/09-notebooklm-notebooks.md) | bringing existing notebooks in |
| 10 | [Privacy](docs/10-privacy.md) | three levels, what never goes in |
| 11 | [Updating](docs/11-updating.md) | new videos, new exports, changing a rule, the rule map, the parts list, weekly lint, monthly review, deep clean, splitting a long index, finished projects |
| 12 | [Backup and restore](docs/12-backup.md) | script, schedule, restore test |
| 13 | [Lessons and pitfalls](docs/13-lessons-and-pitfalls.md) | what went wrong and the rule it became |
| 14 | [Quality chain](docs/14-quality-chain.md) | cheap agents analyse, others check, a script audits |
| 15 | [Optional tools](docs/15-optional-tools.md) | speech to text, second agent, scheduled tasks, checking a skill before you install it |
| 16 | [Make it yours](docs/16-make-it-yours.md) | pick an Obsidian theme, color the graph by folder, optional folder colors |
| 17 | [Daily use](docs/17-daily-use.md) | what to say: add, ask, note, task, change a rule, wrap up; writing from your phone |

## Requirements

| Item | Needed for | Notes |
|---|---|---|
| Windows 10 or 11 with PowerShell | everything | The install commands and backup scripts are Windows only; the vault files and Python scripts are system independent |
| [Obsidian](https://obsidian.md/download) | reading and editing the vault | free download from the official site |
| [Python](https://www.python.org/downloads/) 3.8+ (tested with 3.14) | the doctor and the scripts | standard library only, except `yt-dlp` and the NotebookLM tool; that tool needs Python 3.11 or newer |
| [Claude Code](https://code.claude.com/docs/en/setup) | the agent | needs a paid Claude plan or a Console account |
| [ChatGPT with Codex](https://learn.chatgpt.com/docs/codex/cli) | a second agent in the same vault | optional; desktop app or command line, see [step 7](docs/01-setup-from-zero.md#step-7-connect-chatgpt-to-the-same-vault-optional) |
| [Git for Windows](https://git-scm.com/downloads/win) | only if you want `git clone` or your own GitHub copy | optional; "Download ZIP" works without it |
| [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) | YouTube listing (chapter 08) | optional, only if you bring in YouTube; `pip install yt-dlp` |
| [NotebookLM](https://notebook.google.com) and its command-line tool [`notebooklm-mcp-cli`](https://pypi.org/project/notebooklm-mcp-cli/) | transcripts and summaries (chapters 08, 09) | optional, only if you bring in YouTube or NotebookLM notebooks; `pip install notebooklm-mcp-cli`, then `nlm login --storage protected` (you sign in yourself). It uses undocumented Google interfaces: personal use, at your own risk |
| [Google Takeout](https://takeout.google.com) | the Gemini history (chapter 06) | optional, only if you bring in Gemini chats; a Google account; nothing to install |
| A cloud folder | the daily backup that leaves your PC | required, one of them: [Google Drive for desktop](https://workspace.google.com/products/drive/), OneDrive or Dropbox |

If a tool is missing, the guide tells you what to install and asks you to do the sign-in yourself.

## Who does what

| You | The agent |
|---|---|
| install the tools, sign in, pay | reads `AGENTS.md`, `INDEX.md`, the log |
| decide TAKE / SKIP / LATER | proposes categories, titles only |
| approve before anything is written | writes pages, index and log lines |
| read the doctor report | runs the doctor and summarises it |
| keep passwords and recovery codes out of the vault | never imports them |

## Publishing your own version

Do not publish your vault. If you build a public template from your own work:
1. Start from a clean copy, not from your vault.
2. Remove names, employers, paths, e-mail addresses and anything private.
3. Scan mechanically (a script, not a reading): look for your name, your username, drive letters, e-mail patterns, keys and tokens.
4. Make the repo **private** first, read every file yourself, and only then decide to make it public.

## Tested

Tested on Windows 11 with PowerShell 5.1 and Python 3.14:
- the doctor with `tests/test_vault_doctor.py` (27 checks): a clean vault gives 0 findings, and every injected fault (such as a broken link, an empty file, a changed or deleted raw file, a future date) is found; a vault with 3,000 invented notes takes about 6 seconds;
- `backup-vault.ps1` and `test-restore.ps1` with `tests/test_backup.ps1` (11 checks): backup, restore, the doctor on the restored copy, files that are open or locked in another program, a missing source, a backslash after the folder name;
- `schedule-backup.ps1`: a daily task was created, run and removed, with spaces, accents and an apostrophe in the folder names;
- `list_export_titles.py` with `tests/test_list_export_titles.py` (8 checks on invented Claude and ChatGPT exports, also split ones), and its title list on a real Claude export;
- `youtube_details.py` with `tests/test_youtube_details.py` (17 checks, without a network), and on a real public channel;
- `youtube_list.py` on a public channel (tested by the author on a public channel with network access; the offline parts were re-run independently): listing, the resume file not being overwritten, `--mark` with a valid and an invalid status, and the incomplete list;
- Codex CLI 0.172.0 started in a copy of `vault-template/`: `codex debug prompt-input` shows that it loads `AGENTS.md` by itself and does not load `CLAUDE.md`;
- `link_check.py` with `tests/test_link_check.py` (12 checks on an invented vault) and on the example vault (nothing found);
- `recent_sessions.py` with `tests/test_recent_sessions.py` (19 checks on invented session files) and on real Claude Code and Codex session files;
- `rule_reminder.py` and `parts_check.py` with `tests/test_rules_and_parts.py` (26 checks on an invented vault), and the reminder hook in a real Claude Code session on a copy of the example vault.

Used by the author in a real working vault on Windows (November 2026):
- importing the Claude, ChatGPT and Gemini (Google Takeout) histories and a Google Drive folder, with the menu steps described in the guide;
- the NotebookLM command-line steps for YouTube transcripts and summaries;
- a daily scheduled backup to a cloud folder;
- the folder colors in the graph view.

These are real, but the apps change their menus often, so check each step against what you see on screen.

The core rules (approval gate, raw is never edited, producer is not checker, scope before import, the doctor checks, the YouTube selection rule, daily backups) come from a vault that has been used in practice. The doctor in this kit is an English port with more checks than the original; it was run on the template and the example vault. The default backup run with `-KeepDays 30` was tested.

## Credits

- The raw / wiki / agent pattern and the ingest / lint / index / log workflow idea come from Andrej Karpathy's [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) (a public gist, April 2026). This kit contains none of its text, only the idea, explained in my own words. It is not written, reviewed or endorsed by Andrej Karpathy.
- Install commands come from the official Claude Code setup page.
- Written by the kit's author from a real working vault.
- All product names (Obsidian, Claude, ChatGPT, Gemini, Google Drive, YouTube, NotebookLM and others) are trademarks of their respective owners. This kit is an independent, non-commercial project. It is not affiliated with, sponsored by or endorsed by Obsidian, Anthropic or OpenAI.

## License

MIT. See the kit's [LICENSE](../../LICENSE).
