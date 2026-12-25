# second-brain-kit

<img src="assets/banner.jpg" alt="second-brain-kit" width="770">

**Build a second brain from an empty folder, then fill it, check it and hand it over between sessions, one step at a time.**

*Collection: one guide and four Claude Code skills*

Most second brains stall in one of two places: there is no clear first step, or the AI agent that keeps the notes quietly breaks them with links to notes that were never written and source files that were "tidied up". This kit puts the whole route in one place, from the first empty vault to the scripts that catch that damage; the guide and the YouTube skill write no wiki page before your yes, and the checkers only report.

**Needs:** Python 3 for every script except the guide's backup scripts, which use Windows PowerShell. The guide adds Obsidian, Claude Code and a cloud folder for the daily backup: Google Drive, OneDrive or Dropbox (ChatGPT can be connected to the same vault as an option), and its install and backup steps are written for Windows 10 or 11. The YouTube skill needs `yt-dlp` and the NotebookLM CLI (`nlm`) signed in to your own Google account. A free TMDB API key only to run the watch journal on your own history.

**Tested with:** Python 3.12 on Ubuntu and on Windows 11. On every push GitHub Actions runs the self-tests of the three script skills and of the guide's tools, and on a Windows machine the guide's backup and restore test.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Guide: 1](https://img.shields.io/badge/guide-1-1F3026.svg) ![Claude Code skills: 4](https://img.shields.io/badge/Claude%20Code-4%20skills-582377.svg) ![Self-test](https://github.com/jenny-gecglr/second-brain-kit/actions/workflows/selftest.yml/badge.svg)

## Start from zero

The route runs from top to bottom: first the empty vault, then your own data, sorted into category folders and connected by topic, then daily use and upkeep. Blocks C to G repeat for each source. "Guide" numbers are the chapters of the guide in step 1; steps 2 to 5 are the skills in the table below. Dark red boxes are what you set up, bring in or ask for, light boxes are scripts, rose boxes are model work, olive boxes are your decisions, sage boxes are results.

> [!IMPORTANT]
> **You do not need every box. No source in block D is required: bring in the ones you use, skip the rest. Even one is enough.**
>
> **Required:** the vault, its rules file (`AGENTS.md`) and a daily backup to a cloud folder: Google Drive, OneDrive or Dropbox, your choice.
>
> **Optional:** every box with a dashed border; its text starts with "Optional". Whatever you do bring in still goes through your approval (E) and gets linked to your other notes (G).

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"}}}%%
flowchart TD
    subgraph SA["A. Set up the empty vault (guide 01, skills: see Install below)"]
        direction LR
        A1["Install Obsidian, Python and Claude Code"] --> A2["Copy the vault template and open it in Obsidian: folders, rules file (AGENTS.md), page templates, skills list"] --> A3["First run: first snapshot of raw/, then the vault doctor"] --> A4["The agent asks about you and your language and fills in the rules file"] -.-> A5["Optional: install the skills you want from steps 2 to 4"]
    end
    subgraph SB["B. Make it safe before it fills up (guide 01, 10, 12)"]
        direction LR
        B1["Required: daily backup to a cloud folder (Google Drive, OneDrive or Dropbox)"] --> B2["Restore test on a copy"] --> B3["Privacy: what never goes in"] -.-> B4["Optional: connect ChatGPT to the same vault and rules"]
    end
    subgraph SC["C. Decide what comes in (guide 03, exports: 04 to 09)"]
        direction LR
        C1["Only for the sources you use: request your chat exports, connect Drive or NotebookLM"] --> C2["List titles and folder names only"] --> C3["Sort them into groups"] --> C4["You mark each group: take, skip or later"] --> C5["The choice is saved as a decision page"]
    end
    subgraph SD["D. Bring in only the sources you use, skip the rest (guide 04 to 09 and 17, YouTube also as step 2)"]
        direction LR
        D1["Optional: chats from Claude, ChatGPT or Gemini, also their saved instructions"] --> D6["What you bring in stays untouched in raw/: exports, transcripts, chosen files"]
        D2["Optional: Google Drive files and PDFs"] --> D6
        D3["Optional: web pages you clipped"] --> D6
        D4["Optional: YouTube channels and videos"] --> D6
        D5["Optional: NotebookLM notebooks"] --> D6
    end
    subgraph SE["E. Check before anything is written (guide 08 and 14)"]
        direction LR
        E1["A cheap model drafts summaries and rules"] --> E2["A different tool or script checks them"] --> E3["A strong model writes a check report"] --> E4["New notes are compared with your existing pages, conflicts are shown to you"] --> E5["You see the groups and the check report, then approve"]
    end
    subgraph SF["F. Sort the notes into category folders (guide 02)"]
        direction LR
        F1["Sources, rules, decisions, lessons, formulas, tools"] --> F2["Other topics: one folder per conversation"] --> F3["Existing pages are updated first; every new page gets a meaningful name, its type and date, private ones also a privacy level"] --> F4["Every claim gets a label: measured, sourced, said by you, or unverified"]
    end
    subgraph SG["G. Connect the notes by topic, then back to C for the next source (guide 02 and 11)"]
        direction LR
        G1["One hub page per channel and per topic with two or more pages, linked both ways"] --> G2["You name the main categories"] --> G3["Main hubs join the topics, one top page joins them all"] --> G4["Links between related topics"] --> G5["Link check, index and log updated, vault doctor, then a new snapshot of raw/"]
    end
    subgraph SH["H. Make the graph readable (guide 16)"]
        direction LR
        H1["Optional: pick a theme"] --> H2["Folder colors in the graph: already set, change what you like"] --> H3["A new folder gets its own color"] -.-> H4["Optional: colored folder names in the sidebar"]
    end
    subgraph SI["I. Use it every day (guide 17, handoff notes: step 4)"]
        direction LR
        I1["Ask, add, note, task, from the PC or the phone; answers name the pages they used"] --> I2["A job: the rule map names the rule pages to open first, a parts list shows what is still missing at the end"] --> I3["The agent asks: shall I save this decision or lesson? A changed rule: old versions are listed, you approve the edits and the decision page"] --> I4["Wrap up: what is done and what is open; optional: a checked handoff note"] --> I5["The next session starts from the rules, the index, the log, the last sessions and, if you made one, the handoff note"]
    end
    subgraph SJ["J. Keep it healthy (guide 11, 12, 13 and 17, vault checker: step 3)"]
        direction LR
        J1["Add new videos and exports"] --> J2["Every week: vault doctor, optional vault checker, link check, rule map check, work missing from the log and your quick notes; you approve each fix"] --> J3["Deep clean: long instruction files are measured, repeats and contradictions listed, a backup made, then checked again after the edits you approve"] --> J4["After your yes: split a long index, archive finished projects, recheck old unverified claims and tool notes"] --> J5["Once a month: the restore test, and a look back at what you learned and which decisions worked; you choose what changes"]
    end
    subgraph SK["K. Optional extras, last (guide 15, watch journal: step 5)"]
        direction LR
        K1["Optional: speech to text"] ~~~ K2["Optional: a second AI tool for the checks"] ~~~ K3["Optional: scheduled tasks"] ~~~ K4["Optional: a new skill. Its source and files are read first, you decide"] ~~~ K5["Optional: watch journal of films and series"]
    end
    SA --> SB --> SC --> SD --> SE --> SF --> SG --> SH --> SI --> SJ -.-> SK
    class A1,A2,A5,B4,C1,D1,D2,D3,D4,D5,H4,I1,J1,K1,K2,K3,K5 cBase
    class A3,B1,B2,C2,E2,G5,I2,J3 cTool
    class A4,C3,E1,E3,E4,F3,F4,G1,G3,G4,J4 cAgent
    class B3,C4,E5,G2,H1,H2,H3,I3,J2,J5,K4 cGate
    class C5,D6,F1,F2,I4,I5 cOut
    class A5,B4,D1,D2,D3,D4,D5,H1,H4,K1,K2,K3,K4,K5 cOpt
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cAgent fill:#A3787B,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    classDef cOpt stroke:#F2E8DD,stroke-width:2px,stroke-dasharray:6 4
```

The table lists the parts of the kit; the diagram shows when you use each one. Each folder has its own `README.md` with the full instructions; the commands below run inside that folder.

| Step | Do you need it? | What it gives you | Folder | Start with |
|---|---|---|---|---|
| 1 | **Yes.** This is the second brain itself. Inside it, the cloud backup is required and every source is optional | A vault built from zero: folders, a rules file the agent follows (`AGENTS.md`), Claude Code and optionally ChatGPT on the same vault, daily use, imports, hub pages that connect the notes by topic, backups and a restore test. A guide, not a skill | [guides/second-brain-from-scratch](guides/second-brain-from-scratch/) | `python -I -X utf8 examples/filled-vault/tools/vault_doctor.py`, then its Quick start |
| 2 | Optional: only if you want YouTube in your vault. It needs NotebookLM; if you do not use that, skip it | Notes from a YouTube channel or video: source cards, lesson and rule pages and a hub page, written after your approval | [skills/youtube-to-second-brain](skills/youtube-to-second-brain/) | Ask Claude Code: `Add this channel to my second brain: <channel link>` |
| 3 | Optional: a second check. The guide already has its own, the vault doctor | A read-only check of the vault: broken links, changed source files, future dates, work the log does not mention | [skills/obsidian-second-brain-vault-checker](skills/obsidian-second-brain-vault-checker/) | `python -B -X utf8 scripts/vault_lint.py check "path/to/your/vault"` |
| 4 | Optional: only if you carry work from one session to the next | A checked handoff note for the next session, and a search for old versions of a rule you changed | [skills/session-handoff-notes](skills/session-handoff-notes/) | `python -B -X utf8 scripts/handoff.py new "path/to/your/project/HANDOFF.md" --root "path/to/your/project"` |
| 5 | Optional: only if you want your viewing history in the vault | Watch Journal, a Markdown journal of your Netflix, Disney+, HBO Max and IMDb history where nothing is guessed | [skills/watch-journal](skills/watch-journal/) | `python -B -X utf8 scripts/watch_journal.py netflix examples/netflix.csv --journal my-journal --catalog examples/catalog.json --hints examples/hints.txt` |

**Only step 1 is required.** Steps 2 to 5 are optional skills: add the ones you will use, now or later. Each skill also works on its own; you do not need the others to use one.

## Try it, one command

The vault doctor from step 1, on the guide's invented, filled-in example vault:

```bash
git clone https://github.com/jenny-gecglr/second-brain-kit
cd second-brain-kit/guides/second-brain-from-scratch
python -I -X utf8 examples/filled-vault/tools/vault_doctor.py
```

```
VAULT DOCTOR: ERROR 0 | WARNING 0 | INFO 0
Report: outputs/vault-doctor/vault-doctor-report.md
```

It changes no note. It rewrites one report file, `examples/filled-vault/outputs/vault-doctor/vault-doctor-report.md`.

The checker from step 3 on a demo vault that is broken on purpose:

```bash
cd ../../skills/obsidian-second-brain-vault-checker
python -B -X utf8 scripts/make_demo_vault.py demo-vault
python -B -X utf8 scripts/vault_lint.py check demo-vault
```

```
Demo vault created: demo-vault
VAULT LINT: 5 error, 10 warn, 7 info (11 notes, 12 files)

[error] broken-link: Link to a note or file that does not exist (2)
```

The rest of the findings follow, and the check exits with code 1. The demo commands of the other skills are in their own README files.

## Install as Claude Code skills

Steps 2 to 5 are skills, and all of them are optional. Copy the ones you want into your Claude skills folder:

```bash
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/obsidian-second-brain-vault-checker ~/.claude/skills/
```

Change the skill name for another one, or copy all four with `cp -r second-brain-kit/skills/* ~/.claude/skills/`. The commands are written for bash; on Windows use Git Bash.

Step 1 is a guide, not a skill: do not copy it into the skills folder. Open `guides/second-brain-from-scratch/README.md` and follow its Quick start. In its 17 chapters in `docs/`, skip the ones for sources and extras you do not use.

## Related repositories

Every part of the kit is also published as its own repository. The code is the same; only the README is adapted.

| Repository | Step |
|---|---|
| [second-brain-from-scratch](https://github.com/jenny-gecglr/second-brain-from-scratch) | 1, the guide: required |
| [youtube-to-second-brain](https://github.com/jenny-gecglr/youtube-to-second-brain) | 2, optional |
| [obsidian-second-brain-vault-checker](https://github.com/jenny-gecglr/obsidian-second-brain-vault-checker) | 3, optional |
| [session-handoff-notes](https://github.com/jenny-gecglr/session-handoff-notes) | 4, optional |
| [watch-journal](https://github.com/jenny-gecglr/watch-journal) | 5, optional |

## Limits

- The checks judge form, not truth: they cannot know whether a note is right.
- The YouTube skill depends on NotebookLM and its CLI being available and signed in.
- The guide's install commands and backup scripts are for Windows; the vault files and the Python scripts are not tied to one system.
- Inside the guide, paths such as `docs/` and `vault-template/` start in the folder `guides/second-brain-from-scratch`.

## License

MIT. See [LICENSE](LICENSE).
