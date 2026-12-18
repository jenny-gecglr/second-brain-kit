# obsidian-second-brain-vault-checker

**Find what your agent broke in your Obsidian vault, without spending tokens to read it.**

*Python CLI and Claude Code skill*

It checks a Markdown vault that an AI agent keeps for you: broken links, edited source files, future dates, and work that never reached the log. It only reads, and it makes no model calls.

Output for the demo vault that `scripts/make_demo_vault.py` builds (shortened after the sixth rule):

```
VAULT LINT: 5 error, 10 warn, 7 info (11 notes, 12 files)

[error] broken-link: Link to a note or file that does not exist (2)
  `Soil test` linked from wiki/Garden plan.md
  `beds.json` linked from wiki/Garden plan.md

[error] empty-file: Empty (0 byte) file (1)
  `Untitled.md`

[error] raw-changed: Source file in the raw folder was changed (1)
  `raw/interview.txt`

[error] future-date: Date later than today in frontmatter or log (1)
  `wiki/decisions/drip-line.md`: 2099-01-01

[warn] stray-root-file: Unexpected file in the vault root (1)
  `Untitled.md`

[warn] missing-frontmatter: Page has no frontmatter but its folder requires fields (1)
  `wiki/note 3.md`
```

And the question a structure check cannot answer, "was the work written down?":

```
MISSING  outputs/seed-order | newest file 2026-12-13 | last log never | outputs/seed-order/order draft.md
RESULT: 1 folder(s) with work that the log does not mention
```

**Needs:** Python 3. Obsidian does not have to be installed or open; the vault is plain files.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-582377.svg) ![Language: Python](https://img.shields.io/badge/language-Python-1F3026.svg)

## Try it on a demo vault

The first command builds a small vault that is broken on purpose, the second checks it:

```bash
git clone https://github.com/jenny-gecglr/second-brain-kit
cd second-brain-kit/skills/obsidian-second-brain-vault-checker
python -B -X utf8 scripts/make_demo_vault.py demo-vault
python -B -X utf8 scripts/vault_lint.py check demo-vault
```

```
Demo vault created: demo-vault
VAULT LINT: 5 error, 10 warn, 7 info (11 notes, 12 files)
```

The findings shown above follow, and the check exits with code 1. `python -B -X utf8 scripts/vault_lint.py unlogged demo-vault` prints the second block, the work missing from the log.

### Your own vault

```bash
python -B -X utf8 scripts/vault_lint.py check "path/to/your/vault"
python -B -X utf8 scripts/vault_lint.py snapshot "path/to/your/vault"
```

`snapshot` is the only command that writes into the vault: one hidden file, `.vaultlint-raw.json`, with the size and SHA-256 of each raw file.

## Options

| Command or option | What it does |
|---|---|
| `check VAULT` | Run the rules, read only |
| `--strict` | Warnings also give exit code 1 |
| `--only RULE` | Run one rule (repeatable) |
| `--max N` | Findings shown per rule, 0 for all (default 20) |
| `--report FILE` | Also write a Markdown report |
| `--json` | Machine readable output |
| `--config FILE` | Settings file other than `VAULT/.vaultlint.json` |
| `unlogged VAULT --days N` | Work folders whose newest `.md` or `.txt` file is newer than the last log line that names them (default: last 14 days) |
| `snapshot VAULT` | Remember the raw files. Refuses to replace a snapshot when a file changed or disappeared |
| `--accept-changes` | Replace it anyway |

Exit codes: 0 clean, 1 findings, 2 input error.

Settings (see [examples/vaultlint.json](examples/vaultlint.json)): folder and file names, fields required per folder, folders where dated names are fine, the "unverified" marker, `ignore` patterns and `disabled_rules`. A missing setting keeps its default. An unknown one is an error, so a typing mistake does not pass silently.

## Use it as a Claude Code skill

```
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/obsidian-second-brain-vault-checker ~/.claude/skills/
```

Then ask "check my vault". The skill runs the script, reports, proposes fixes and waits for your approval before changing anything.

## Why this exists

A vault that an agent maintains grows faster than anyone reads it. The damage is quiet: a link to a note that was never created, a source file "tidied up", a tag made from a hex colour, a day of work with no log line. These are mechanical questions, so a script should answer them. The rules come from a vault kept with an agent: source files in `raw/` are never edited, finished notes live in `wiki/`, and each piece of work leaves a line in a log.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    V["Vault folder"]:::cBase --> S["vault_lint.py check"]:::cTool
    V --> U["vault_lint.py unlogged"]:::cTool
    C[".vaultlint.json (optional)"]:::cBase --> S
    M[".vaultlint-raw.json snapshot"]:::cBase --> S
    S --> R["errors, warnings, info, not checked"]:::cOut
    U --> W["work with no log line"]:::cOut
    R --> H{"You approve each fix"}:::cGate
    W --> H
    H --> F["Fix, then run again"]:::cBase
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

`check` runs two groups of rules in one pass (`vault_lint.py rules` lists all 21):

| Group | Rules |
|---|---|
| Structure | `broken-link`, `empty-file`, `raw-changed`, `raw-deleted`, `canvas-target`, `future-date`, `log-format`, `stray-root-file`, `bom`, `mojibake`, `missing-frontmatter`, `missing-field`, `not-in-index`, `unverified` |
| What the graph view shows | `code-node`, `near-empty`, `orphan`, `dead-end`, `bad-name`, `same-name`, `no-colour-group` |

Links and tags inside code blocks, inline code, comments and math are not counted. Files in the raw folder can be link targets, but their text is not judged, because you are not supposed to edit them.

## What makes it different

- It checks agent habits, not only Markdown: edited source files, future dates, code-looking graph nodes, work missing from the log.
- It says what it did not check. No snapshot, no index or no graph settings appear under `NOT CHECKED` instead of counting as a pass.
- It never edits notes.
- Every rule has a deliberately broken case in the selftest.
- One folder of Python, standard library only, no model calls.

## How it compares

| Tool | Where it is stronger | Where this one differs |
|---|---|---|
| Obsidian community plugins for broken links and orphan files | They run inside the app, use Obsidian's own link resolution and let you click through | This runs from a terminal or an agent, without Obsidian open |
| The Obsidian Linter plugin | It formats and fixes notes | This does not format or fix; it checks the vault as a whole |
| Markdown style checkers | Far more rules on Markdown style | They do not know about wikilinks across a vault, snapshots or logs |
| Asking a model to review the vault | Can judge whether a note is true or useful | This is repeatable and costs no tokens, but judges form only |

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3 | Everything | python.org or your package manager |
| Obsidian | Not needed to run; the vault is plain files | obsidian.md |
| Claude Code | Only to use it as a skill | Anthropic |

## Test it yourself

```
python -B -I -X utf8 scripts/selftest.py
```

Expected last line: `SELFTEST OK 53/53`. It builds its own small vaults in a temporary folder.

## FAQ

**Will it change my notes?**
No. `check` and `unlogged` only read. `--report` writes the file you name, and `snapshot` writes one hidden file.

**My log, index or folders have other names.**
Put them in `.vaultlint.json`.

**Why is a tag like `#ff8800` or `#m3` reported?**
It shows up as a node in the graph and is almost always a colour or a code number that was meant as text. Put it in backticks.

**Why does `unlogged` miss work done today?**
It compares days, not times. A log line written this morning covers a file saved tonight.

**Do I have to fix every `info` line?**
No. A log or an instructions file without links is normal. Info lines are there to be looked at.

## Limitations

- Developed and run on Windows 11 with Python 3.12.
- Tested on generated vaults.
- Link resolution follows Obsidian's behaviour approximately. Aliases are not resolved.
- Frontmatter is read with simple line matching, not a YAML parser.
- `bad-name` and `code-node` are heuristics. A real name that looks like code will be reported; use `ignore` or `disabled_rules`.
- `mojibake` looks for the common byte patterns of UTF-8 read as a Western or Turkish code page, not every encoding fault.
- Hidden files and folders are not scanned (except reading `.obsidian/graph.json`).
- `unlogged` looks at direct subfolders of the work folders, not at loose files, and cannot tell whether a log line says anything useful.

## License

MIT. See [LICENSE](LICENSE).
