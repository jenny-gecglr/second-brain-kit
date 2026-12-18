# second-brain-kit

![second-brain-kit](assets/banner.jpg)

**A kit of 3 Claude Code skills that together keep the notes your AI agent works with honest: find what it broke, hand over to the next session and log what you watched.**

*Collection of Claude Code skills, each with a Python CLI*

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skills](https://img.shields.io/badge/Claude%20Code-3%20skills-582377.svg)

## The skills

| Skill | What it does | Needs |
|---|---|---|
| [obsidian-second-brain-vault-checker](skills/obsidian-second-brain-vault-checker/) | Finds broken links, edited sources, future dates and unlogged work in a vault | Python 3 |
| [session-handoff-notes](skills/session-handoff-notes/) | Writes a checked handoff note and finds old versions of a changed rule | Python 3 |
| [imdb-netflix-watch-journal-to-second-brain](skills/imdb-netflix-watch-journal-to-second-brain/) | Turns Netflix and IMDb exports into a Markdown journal with verified titles | Python 3, optional TMDB key |

Every skill folder has its own `README.md` (examples, options, limits) and `SKILL.md`.

## Why this exists

When an AI agent keeps your notes, the damage is quiet: a link to a note that was never written, a source file "tidied up", a handoff summary that names a file which does not exist. Each of these can be found by a script, without a model reading the notes. The checkers here only report; changes to your notes wait for your yes.

## See it in ten seconds

session-handoff-notes checking a handoff note that looked finished, on its demo project:

```
H02 empty section (write 'none'): Background processes
H03 unfilled placeholder: <which model did which part, or 'none'>
H05 changed after the note was written: outputs/weekly-summary/draft.md
H04 listed file does not exist: outputs/weekly-summary/chart.png
H07 decision without a reason: - Kept the old subject line
RESULT: 5 problem(s)
```

obsidian-second-brain-vault-checker on its demo vault (two of the findings):

```
VAULT LINT: 5 error, 10 warn, 7 info (11 notes, 12 files)

[error] broken-link: Link to a note or file that does not exist (2)
  `Soil test` linked from wiki/Garden plan.md
  `beds.json` linked from wiki/Garden plan.md

[error] raw-changed: Source file in the raw folder was changed (1)
  `raw/interview.txt`
```

## Where each one fits

Each skill works on its own. You do not need the others to use one.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    S["Agent session"] --> H["session-handoff-notes"]
    H --> N["Next session"]
    S --> V["Your Markdown vault"]
    E["Netflix and IMDb exports"] --> W["imdb-netflix-watch-journal-to-second-brain"]
    W --> R{"You settle the uncertain titles"}
    R --> V
    V --> L["obsidian-second-brain-vault-checker"]
    L --> F{"You approve fixes"}
    F --> V
    class S,N,E,V cBase
    class H,W,L cTool
    class R,F cGate
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

## Related repositories

| Repository | How it relates |
|---|---|
| [second-brain-from-scratch](https://github.com/jenny-gecglr/second-brain-from-scratch) | No vault yet? This is a guide and template to build one with Claude Code. |
| [youtube-to-second-brain](https://github.com/jenny-gecglr/youtube-to-second-brain) | Fills a vault with notes taken from YouTube channels. |

## Install

```bash
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/obsidian-second-brain-vault-checker ~/.claude/skills/
```

Change the skill name for another one, or copy all of them with `cp -r second-brain-kit/skills/* ~/.claude/skills/`. The commands are written for bash; on Windows use Git Bash.

To try a skill without installing it:

```bash
cd second-brain-kit/skills/obsidian-second-brain-vault-checker
python scripts/selftest.py
```

## Limits

- The checks judge form, not truth: they cannot know whether a note is right.

## License

MIT. See [LICENSE](LICENSE).
