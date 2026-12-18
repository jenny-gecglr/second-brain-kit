# second-brain-kit

<img src="assets/banner.jpg" alt="second-brain-kit" width="770">

**Build a second brain from an empty folder, then fill it, check it and hand it over between sessions, one step at a time.**

*Collection: one guide and four Claude Code skills*

Most second brains stall in one of two places: there is no clear first step, or the AI agent that keeps the notes quietly breaks them with links to notes that were never written and source files that were "tidied up". This kit puts the whole route in one place, from the first empty vault to the scripts that catch that damage; the guide and the YouTube skill write no note before your yes, and the checkers only report.

**Needs:** Python 3 for every script. The guide adds Obsidian and Claude Code, and its install and backup steps are written for Windows 10 or 11. The YouTube skill needs `yt-dlp` and the NotebookLM CLI (`nlm`) signed in to your own Google account. A free TMDB API key only to run the watch journal on your own history.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Guide: 1](https://img.shields.io/badge/guide-1-1F3026.svg) ![Claude Code skills: 4](https://img.shields.io/badge/Claude%20Code-4%20skills-582377.svg) ![Self-test](https://github.com/jenny-gecglr/second-brain-kit/actions/workflows/selftest.yml/badge.svg)

## Start from zero

Follow the steps in order. Each folder has its own `README.md` with the full instructions; the commands below run inside that folder.

| Step | What it gives you | Folder | Start with |
|---|---|---|---|
| 1 | A vault built from zero: folders, a rules file the agent follows, daily use, imports, backups and a restore test. A guide, not a skill | [guides/second-brain-from-scratch](guides/second-brain-from-scratch/) | `python -I -X utf8 examples/filled-vault/tools/vault_doctor.py`, then its Quick start |
| 2 | Notes from a YouTube channel or video: source cards, lesson and rule pages and a hub page, written after your approval | [skills/youtube-to-second-brain](skills/youtube-to-second-brain/) | Ask Claude Code: `Add this channel to my second brain: <channel link>` |
| 3 | A read-only check of the vault: broken links, changed source files, future dates, work the log does not mention | [skills/obsidian-second-brain-vault-checker](skills/obsidian-second-brain-vault-checker/) | `python -B -X utf8 scripts/vault_lint.py check "path/to/your/vault"` |
| 4 | A checked handoff note for the next session, and a search for old versions of a rule you changed | [skills/session-handoff-notes](skills/session-handoff-notes/) | `python -B -X utf8 scripts/handoff.py new "path/to/your/project/HANDOFF.md" --root "path/to/your/project"` |
| 5 | Optional extra: Watch History Journal, a Markdown journal of your Netflix and IMDb history with confirmed titles | [skills/imdb-netflix-watch-journal-to-second-brain](skills/imdb-netflix-watch-journal-to-second-brain/) | `python -B -X utf8 scripts/watch_journal.py netflix examples/netflix.csv --journal my-journal --catalog examples/catalog.json --hints examples/hints.txt` |

Steps 1 to 4 are the route. Step 5 is not needed for it; add it only if you want your viewing history in the vault.

## Try it, one command

The read-only vault doctor from step 1, on the guide's invented, filled-in example vault:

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

Steps 2 to 5 are skills. Copy the ones you want into your Claude skills folder:

```bash
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/obsidian-second-brain-vault-checker ~/.claude/skills/
```

Change the skill name for another one, or copy all four with `cp -r second-brain-kit/skills/* ~/.claude/skills/`. The commands are written for bash; on Windows use Git Bash.

Step 1 is a guide, not a skill: do not copy it into the skills folder. Open `guides/second-brain-from-scratch/README.md` and follow its Quick start and its 16 chapters in `docs/`.

## Where each one fits

Each skill also works on its own. You do not need the others to use one.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    G["1 second-brain-from-scratch<br/>(guide)"] --> V["Your Markdown vault"]
    Y["YouTube link"] --> YS["2 youtube-to-second-brain"]
    YS --> A{"You approve the notes"}
    A --> V
    V --> L["3 obsidian-second-brain-vault-checker"]
    L --> F{"You approve fixes"}
    F --> V
    S["Agent session"] --> H["4 session-handoff-notes"]
    H --> N["Next session"]
    E["Netflix and IMDb exports"] -.-> W["5 Watch History Journal<br/>(optional extra)"]
    W -.-> R{"You settle the uncertain titles"}
    R -.-> V
    class Y,S,N,E,V cBase
    class G,YS,H,L,W cTool
    class A,F,R cGate
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
```

## Related repositories

Every part of the kit is also published as its own repository. The code is the same; only the README is adapted.

| Repository | Step |
|---|---|
| [second-brain-from-scratch](https://github.com/jenny-gecglr/second-brain-from-scratch) | 1, the guide |
| [youtube-to-second-brain](https://github.com/jenny-gecglr/youtube-to-second-brain) | 2 |
| [obsidian-second-brain-vault-checker](https://github.com/jenny-gecglr/obsidian-second-brain-vault-checker) | 3 |
| [session-handoff-notes](https://github.com/jenny-gecglr/session-handoff-notes) | 4 |
| [imdb-netflix-watch-journal-to-second-brain](https://github.com/jenny-gecglr/imdb-netflix-watch-journal-to-second-brain) | 5, optional extra |

## Limits

- The checks judge form, not truth: they cannot know whether a note is right.
- The YouTube skill depends on NotebookLM and its CLI being available and signed in.
- The guide's install commands and backup scripts are for Windows; the vault files and the Python scripts are not tied to one system.
- Inside the guide's chapters, "this repo" means the folder `guides/second-brain-from-scratch`.

## License

MIT. See [LICENSE](LICENSE).
