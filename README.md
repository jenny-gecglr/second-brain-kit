# second-brain-kit

<img src="assets/banner.jpg" alt="second-brain-kit" width="770">

**Build a second brain from an empty folder, then fill it, check it and hand it over between sessions, one step at a time.**

*Collection: one guide and four Claude Code skills*

Most second brains stall in one of two places: there is no clear first step, or the AI agent that keeps the notes quietly breaks them with links to notes that were never written and source files that were "tidied up". This kit puts the whole route in one place, from the first empty vault to the scripts that catch that damage; the guide and the YouTube skill write no note before your yes, and the checkers only report.

**Needs:** Python 3 for every script. The guide adds Obsidian and Claude Code (ChatGPT can be connected to the same vault as an option), and its install and backup steps are written for Windows 10 or 11. The YouTube skill needs `yt-dlp` and the NotebookLM CLI (`nlm`) signed in to your own Google account. A free TMDB API key only to run the watch journal on your own history.

**Tested with:** Python 3.12 on Ubuntu and on Windows 11. On every push GitHub Actions runs the self-tests of the three script skills and of the guide's tools, and on a Windows machine the guide's backup and restore test.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Guide: 1](https://img.shields.io/badge/guide-1-1F3026.svg) ![Claude Code skills: 4](https://img.shields.io/badge/Claude%20Code-4%20skills-582377.svg) ![Self-test](https://github.com/jenny-gecglr/second-brain-kit/actions/workflows/selftest.yml/badge.svg)

## Start from zero

Follow the steps in order. Each folder has its own `README.md` with the full instructions; the commands below run inside that folder.

| Step | What it gives you | Folder | Start with |
|---|---|---|---|
| 1 | A vault built from zero: folders, a rules file the agent follows, Claude Code and optionally ChatGPT on the same vault, daily use, imports, backups and a restore test. A guide, not a skill | [guides/second-brain-from-scratch](guides/second-brain-from-scratch/) | `python -I -X utf8 examples/filled-vault/tools/vault_doctor.py`, then its Quick start |
| 2 | Notes from a YouTube channel or video: source cards, lesson and rule pages and a hub page, written after your approval | [skills/youtube-to-second-brain](skills/youtube-to-second-brain/) | Ask Claude Code: `Add this channel to my second brain: <channel link>` |
| 3 | A read-only check of the vault: broken links, changed source files, future dates, work the log does not mention | [skills/obsidian-second-brain-vault-checker](skills/obsidian-second-brain-vault-checker/) | `python -B -X utf8 scripts/vault_lint.py check "path/to/your/vault"` |
| 4 | A checked handoff note for the next session, and a search for old versions of a rule you changed | [skills/session-handoff-notes](skills/session-handoff-notes/) | `python -B -X utf8 scripts/handoff.py new "path/to/your/project/HANDOFF.md" --root "path/to/your/project"` |
| 5 | Optional extra: Watch Journal, a Markdown journal of your Netflix, Disney+, HBO Max and IMDb history where nothing is guessed | [skills/watch-journal](skills/watch-journal/) | `python -B -X utf8 scripts/watch_journal.py netflix examples/netflix.csv --journal my-journal --catalog examples/catalog.json --hints examples/hints.txt` |

Steps 1 to 4 are the route. Step 5 is not needed for it; add it only if you want your viewing history in the vault.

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

Steps 2 to 5 are skills. Copy the ones you want into your Claude skills folder:

```bash
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/obsidian-second-brain-vault-checker ~/.claude/skills/
```

Change the skill name for another one, or copy all four with `cp -r second-brain-kit/skills/* ~/.claude/skills/`. The commands are written for bash; on Windows use Git Bash.

Step 1 is a guide, not a skill: do not copy it into the skills folder. Open `guides/second-brain-from-scratch/README.md` and follow its Quick start and its 17 chapters in `docs/`.

## Where each one fits

Each skill also works on its own. You do not need the others to use one.

How the parts work, from input to output. Light boxes are scripts, rose boxes are model steps, olive boxes are your approval points, sage boxes are results.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"}}}%%
flowchart TD
    subgraph SG1["Step 1 guide"]
        INEXP["Chat exports and notes"]
        SCOPE["list_export_titles.py lists titles, you choose what to import"]
    end
    subgraph SG2["Step 2 YouTube skill"]
        INYT["YouTube channel or video link"]
        YLIST["yt-dlp listing with a _processed.json resume file"]
        YNLM["NotebookLM: verbatim transcripts and summaries"]
        YCHEAP["Cheap model sorts files, never edits transcripts"]
        YCHECK["Script greps names and numbers, then the main model spot checks and writes a check report"]
        YERR["No transcript: marked unavailable. Quota error: stop and tell you"]
        GATEYT["You approve before any page is written"]
    end
    VAULT["Markdown vault from the guide template"]
    subgraph SG3["Step 3 vault checker"]
        LINT["vault_lint.py check and unlogged, read only"]
        SNAP["vault_lint.py snapshot refuses when raw files changed, unless you say yes"]
        GATEFIX["You approve each fix, then the check runs again"]
    end
    BACKUP["backup-vault.ps1 zip, test-restore.ps1 runs vault_doctor.py on the copy"]
    subgraph SG4["Step 4 handoff"]
        INSES["Agent session and project files"]
        HTOOL["handoff.py new and check, find_old_rule.py"]
        GATEH["You approve log lines and rule edits"]
        OUTH["Checked handoff note for the next session"]
    end
    subgraph SG5["Step 5 watch journal, optional"]
        INNF["Netflix, Disney+, HBO Max and IMDb history"]
        JTOOL["watch_journal.py: name, original title and year must agree"]
        GATEJ["Only you accept or drop titles in Review.md"]
        OUTJ["Journal tables and HTML page"]
    end
    CI["Self-tests of the three script skills and the guide's tools, run in GitHub Actions"]

    INEXP --> SCOPE --> VAULT
    INYT --> YLIST --> YNLM --> YCHEAP --> YCHECK --> GATEYT --> VAULT
    YNLM -.-> YERR
    YERR -.->|"resume"| YLIST
    VAULT --> LINT --> GATEFIX
    GATEFIX -->|"approved fixes"| VAULT
    VAULT --> SNAP
    VAULT --> BACKUP
    INSES --> HTOOL --> GATEH --> OUTH
    INNF --> JTOOL --> GATEJ --> OUTJ
    OUTJ -.->|"optional"| VAULT
    CI -.->|"tests"| LINT
    CI -.->|"tests"| HTOOL
    CI -.->|"tests"| JTOOL

    class INEXP,INYT,INSES,INNF,YERR cBase
    class YNLM,YCHEAP,YCHECK cAgent
    class YLIST,LINT,SNAP,BACKUP,HTOOL,JTOOL,CI cTool
    class SCOPE,GATEYT,GATEFIX,GATEH,GATEJ cGate
    class VAULT,OUTH,OUTJ cOut
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cAgent fill:#A3787B,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
```

## Related repositories

Every part of the kit is also published as its own repository. The code is the same; only the README is adapted.

| Repository | Step |
|---|---|
| [second-brain-from-scratch](https://github.com/jenny-gecglr/second-brain-from-scratch) | 1, the guide |
| [youtube-to-second-brain](https://github.com/jenny-gecglr/youtube-to-second-brain) | 2 |
| [obsidian-second-brain-vault-checker](https://github.com/jenny-gecglr/obsidian-second-brain-vault-checker) | 3 |
| [session-handoff-notes](https://github.com/jenny-gecglr/session-handoff-notes) | 4 |
| [watch-journal](https://github.com/jenny-gecglr/watch-journal) | 5, optional extra |

## Limits

- The checks judge form, not truth: they cannot know whether a note is right.
- The YouTube skill depends on NotebookLM and its CLI being available and signed in.
- The guide's install commands and backup scripts are for Windows; the vault files and the Python scripts are not tied to one system.
- Inside the guide, paths such as `docs/` and `vault-template/` start in the folder `guides/second-brain-from-scratch`.

## License

MIT. See [LICENSE](LICENSE).
