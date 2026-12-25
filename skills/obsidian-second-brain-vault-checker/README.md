# obsidian-second-brain-vault-checker

**Find what your agent broke in your Obsidian vault, without spending tokens to read it.**

*Python CLI and Claude Code skill*

It checks a Markdown vault that an AI agent keeps for you. It has two modes, and neither one edits a note or makes a model call:

- **Daily check (`check`)** finds broken links, edited source files, future dates and other damage. A separate command, `unlogged`, finds work that never reached the log.
- **Deep clean (`deep`)** runs the same checks and also shows how large your agent's instruction files have become and what in them is worth reviewing. After you split or shorten those files, `kept` checks that no line got lost.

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
MISSING  outputs/seed-order | newest file 2026-12-21 | last log never | outputs/seed-order/order draft.md
RESULT: 1 folder(s) with work that the log does not mention
```

**Needs:** Python 3. Obsidian does not have to be installed or open; the vault is plain files.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-582377.svg) ![Language: Python](https://img.shields.io/badge/language-Python-1F3026.svg)

## Two modes

| | Daily check | Deep clean |
|---|---|---|
| Command | `check` | `deep`, then `kept` after the edits |
| When | After a batch of notes, before a session ends, or about once a week | When instruction files have grown, or before a reorganisation |
| What it reads | The vault | The vault, plus files you name with `--also` |
| What you get | Findings from 21 rules | The same 21 rules, four review rules and the size of the instruction files |

### Deep clean: when the instructions get too long

Instruction and memory files grow a line at a time: a rule after a mistake, a note after a decision. The agent reads them at every session, including the parts that have nothing to do with today's work. The usual cure is to split them: a short index that is always read, and smaller files that are opened when needed. The risk is that a rule quietly disappears on the way.

Two file sizes from the author's own cleanup:

| File | Before | After |
|---|---|---|
| Memory index | 28,217 bytes | 14,896 bytes |
| Vault index page, split into smaller index pages | 143,497 bytes | 1,290 bytes |

These are sizes of the single files. The text that was split off lives in other files, and the splits were not made by this tool. What the tool does is measure before and after, and verify such a split.

**1. Measure.** Add the instruction files that live outside the vault with `--also`:

```bash
python -B -X utf8 scripts/vault_lint.py deep "path/to/your/vault" --also "path/to/MEMORY.md" --report before.md
```

The output starts with the total and up to ten of the largest files, then lists the findings. On the demo vault, which has one small instruction file:

```
Instruction scope: 1 files, 94 characters

- 94 characters: AGENTS.md

VAULT LINT: 5 error, 10 warn, 7 info (11 notes, 12 files)
```

**2. Back up, then edit.** Keep the backup outside the vault. The tool makes neither the backup nor the edits.

**3. Verify.** `kept` looks for every old line in the new files. Here the demo vault's index page was split in two and one link was forgotten:

```bash
python -B -X utf8 scripts/vault_lint.py kept --old backup/index.md --new demo-vault/wiki/index.md demo-vault/wiki/garden/index.md
```

```
KEPT: 2 of 3 lines; old 51 characters, new 63 characters
  missing `backup/index.md`:4
```

With the forgotten line added to the second file:

```
KEPT: 3 of 3 lines; old 51 characters, new 87 characters
```

Lines without a letter or digit (blank lines, `---`) are skipped. The rest must match exactly, apart from spaces at the start and end. A reworded line is therefore listed as missing. That is intended: you look at it and decide whether the meaning survived.

**4. Measure again** with `deep`, the same options and a new report name, and compare.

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

`snapshot` is the only command that writes into the vault by itself: one hidden file, `.vaultlint-raw.json`, with the size and SHA-256 of each raw file. Take it while the raw files are known to be good, and again only after you added raw files on purpose.

## Options

| Command or option | What it does |
|---|---|
| `check VAULT` | Daily check: run the 21 daily rules, read only |
| `deep VAULT` | Deep clean: daily rules, four review rules and instruction sizes, read only. Takes the same options as `check` |
| `--also FILE` | With `deep`: include an instruction or memory file from outside the vault (repeatable, files only) |
| `kept --old PATH ... --new PATH ...` | List old lines that are in none of the new files. Accepts files or folders. In a folder it reads `.md` and `.txt` files, old-side hidden ones too (hidden folders inside a `--new` folder are skipped unless named directly); any other old file is listed as not compared and the exit code is 1. Text must be UTF-8. Has `--json` |
| `--strict` | Warnings also give exit code 1 |
| `--only RULE` | Run one rule (repeatable) |
| `--max N` | Findings shown per rule, 0 for all (default 20) |
| `--report FILE` | Also write a Markdown report. The file must not exist yet |
| `--json` | Machine readable output |
| `--config FILE` | Settings file other than `VAULT/.vaultlint.json` |
| `unlogged VAULT --days N` | Work folders whose newest `.md` or `.txt` file is newer than the last log line that names them (default: last 14 days) |
| `snapshot VAULT` | Remember the raw files. Refuses to replace a snapshot when a file changed or disappeared |
| `--accept-changes` | Replace it anyway |
| `rules` | List all rules |

Exit codes: 0 clean, 1 findings, 2 input error. For `check` and `deep`, only errors count as findings unless you add `--strict`.

Settings (see [examples/vaultlint.json](examples/vaultlint.json)): folder and file names, fields required per folder, folders where dated names are fine, the "unverified" marker, `ignore` patterns and `disabled_rules`. For `deep`: `context_files` (which files count as instructions), `context_chars` (when one is reported as long, default 12000) and `repeat_chars` (shortest repeated paragraph to report, default 180). A missing setting keeps its default. An unknown one is an error, so a typing mistake does not pass silently.

## Use it as a Claude Code skill

```
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/obsidian-second-brain-vault-checker ~/.claude/skills/
```

Then ask "check my vault" or "do a deep clean". The skill runs the script, reports, proposes fixes and waits for your approval before changing anything. After the approved fixes it runs the check again and, if your vault has a log, adds one line to it.

## Why this exists

A vault that an agent maintains grows faster than anyone reads it. The damage is quiet: a link to a note that was never created, a source file "tidied up", a tag made from a hex colour, a day of work with no log line. These are mechanical questions, so a script should answer them. The rules come from a vault kept with an agent: source files in `raw/` are never edited, finished notes live in `wiki/`, and each piece of work leaves a line in a log.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart TB
    S1["Set up: run the tests, name your folders in .vaultlint.json"]:::cBase --> S2["snapshot, after your yes: remember the raw files"]:::cTool
    S2 --> Q{"Which mode?"}:::cGate
    Q -->|"Daily check"| D1["check: 21 rules"]:::cTool
    D1 --> D2["unlogged: work missing from the log"]:::cTool
    D2 --> D3["Report: top three findings, errors, warnings, info, not checked"]:::cOut
    D3 -->|"a raw file changed or was deleted"| X["Stop and tell you at once, propose a restore from backup"]:::cOut
    X --> D4
    D3 --> D4{"You approve each fix"}:::cGate
    D4 --> D5["Make only the approved fixes"]:::cBase
    D5 --> D6["check and unlogged again: new counts"]:::cTool
    D6 --> D7["snapshot again, only if raw files were added on purpose"]:::cTool
    D7 --> L["One line in the log"]:::cOut
    Q -->|"Deep clean"| C1["deep, with --also for files outside the vault: the same 21 rules, four review rules, instruction sizes"]:::cTool
    C1 --> C2["Open the files and review the candidates"]:::cBase
    C2 --> C3{"You approve one list of changes"}:::cGate
    C3 --> C4["Copy every file on the list to a backup outside the vault"]:::cBase
    C4 --> C5["Make only the approved edits"]:::cBase
    C5 --> C6["kept: is every old line in the new files?"]:::cTool
    C6 -->|"a line got lost"| C5
    C6 -->|"every missing line explained"| C7["deep again: compare before and after"]:::cTool
    C7 --> L
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

The commands do the checking. The report, the edits, the backup and the log line are the work of your agent, or yours if you run the script by hand.

`check` runs the first two groups in one pass. `deep` runs all three (`vault_lint.py rules` lists all 25):

| Group | Rules |
|---|---|
| Structure | `broken-link`, `empty-file`, `raw-changed`, `raw-deleted`, `canvas-target`, `future-date`, `log-format`, `stray-root-file`, `bom`, `mojibake`, `missing-frontmatter`, `missing-field`, `not-in-index`, `unverified` |
| What the graph view shows | `code-node`, `near-empty`, `orphan`, `dead-end`, `bad-name`, `same-name`, `no-colour-group` |
| Deep clean only | `large-context`, `repeat-block`, `opposing-rules`, `retired-link` |

Links and tags inside code blocks, inline code, comments and math are not counted. Files in the raw folder can be link targets, but their text is not judged, because you are not supposed to edit them.

The deep clean rules only name candidates for you to review:

| Rule | What it reports |
|---|---|
| `large-context` | An instruction file longer than `context_chars` |
| `repeat-block` | The same paragraph in two or more files |
| `opposing-rules` | "Always do X" and "Never do X" in the instruction files, with file and line |
| `retired-link` | A link to a note whose `status` is `superseded`, `reverted` or `deprecated` |

By default, files named `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and `MEMORY.md` in the vault root and every `SKILL.md` count as instructions. The review rules name files and never copy note text into the report.

## What makes it different

- It checks agent habits, not only Markdown: edited source files, future dates, code-looking graph nodes, work missing from the log.
- It says what it did not check. No snapshot, no index or no graph settings appear under `NOT CHECKED` instead of counting as a pass.
- It never edits notes.
- It lists old lines that are missing from the new files: `kept` compares the backup with the new files line by line.
- Every rule has a deliberately broken case in the test scripts.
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
python -B -I -X utf8 scripts/test_deep.py
```

The first covers the daily check and ends with `SELFTEST OK 60/60`. The second covers `deep`, `--also` and `kept`, reports `Ran 10 tests` and ends with `OK`. Both build their own small vaults in a temporary folder.

## FAQ

**Will it change my notes?**
No. `check`, `deep`, `unlogged` and `kept` only read. `--report` writes a new file at the path you name, and `snapshot` writes one hidden file.

**How many tokens will a deep clean save?**
The tool does not say. It counts characters, which are not tokens, and it cannot see which files your agent really loads.

**My log, index or folders have other names.**
Put them in `.vaultlint.json`.

**My index is split into several pages.**
Give each part `type: index` in its frontmatter and link it from the index. Pages listed in a part then count as listed.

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
- Hidden files and folders are not scanned (except reading `.obsidian/graph.json`). Name an instruction file in a hidden folder with `--also`.
- `unlogged` looks at direct subfolders of the work folders, not at loose files, and cannot tell whether a log line says anything useful.
- `opposing-rules` compares only English lines that start with "Always" or "Never" and are otherwise the same. Other languages and other wordings need a human reader.
- `repeat-block` finds paragraphs with the same wording, not the same idea in other words.
- Instruction sizes are characters, not tokens and not bytes.
- `kept` checks that a line exists somewhere in the new files. It does not check order, context or how often the line appeared. A backup kept inside a `--new` folder is left out of the new side, so it cannot prove itself.
- Reports contain file names and the `--also` paths as you typed them. Read a report before you share it.

## What's new in v1.1.2

- Links written with part of a path (`[[area/Note]]`) are looked up in a table instead of searched for in the whole file list. On a generated vault of 2,000 notes with 12,000 such links, reading the vault went from about 17 seconds to about 1. The findings are the same.
- The skill names the three most important findings first, reports a changed source file at once and writes one log line at the end.
- The diagram shows every step of both modes, in order.
- Two new test cases for links with part of a path.

Earlier versions: see the GitHub Releases page.

## License

MIT. See [LICENSE](LICENSE).
