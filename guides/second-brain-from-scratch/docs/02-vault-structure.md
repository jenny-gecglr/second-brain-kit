# 02. Vault structure

```
MyVault/
  AGENTS.md          the constitution: every rule, read at the start of every session
  CLAUDE.md          short entry point that sends Claude Code to AGENTS.md
  Notes and tasks.md quick notes and tasks you say in the chat (see chapter 17)
  raw/               INBOX: exports, transcripts, clippings. Never edited by the agent
    exports/ transcripts/ clippings/ srt/ analytics/ notes/
  wiki/              COMPILED knowledge. Only the agent writes here
    INDEX.md         catalog of every page
    log.md           append-only log, one line per operation
    sources/ rules/ decisions/ lessons/ formulas/ tools/ syntheses/ channels/ competitors/
  outputs/           things you will copy and use (reports, drafts, doctor report)
  conversations/     one folder per imported chat that is off your main topic
  tools/             small check scripts (vault_doctor.py, link_check.py, recent_sessions.py,
                     rule_reminder.py, parts_check.py)
                     and private_words.txt, your own words for the session list
  scripts/           jobs you start now and then: backup, chat export list, YouTube list
  skills/            written methods the agent reads before a job (Skill-list.md),
                     and Rule-map.md: which rule pages belong to which job (see chapter 11)
  templates/         page templates with frontmatter
  .vaultlint.json    settings for the optional vault checker of second-brain-kit; without it, leave it alone
```
The folders `channels/` and `competitors/` are examples from a YouTube-research vault. Rename or delete the ones you do not need; just keep `INDEX.md` honest.

How the parts relate:

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#1F3026"}}}%%
flowchart LR
    R["raw/<br/>exports, transcripts, clippings<br/>never edited"] -- "agent reads,<br/>you approve" --> W["wiki/<br/>sources, rules, decisions,<br/>lessons, tools"]
    W --> O["outputs/<br/>reports, drafts,<br/>doctor report"]
    A["AGENTS.md<br/>the rules, read first"] -.-> W
    W --> I["INDEX.md and log.md<br/>updated every time"]
    D["Vault doctor<br/>(script)"] -. "checks structure" .-> W
    D -. "checks raw was not deleted or changed" .-> R
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cAsk fill:#582377,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cDone fill:#8F8E66,stroke:#C7B3A3,color:#14201A,stroke-width:1.5px
    class R,O,I cBase
    class A,D cAsk
    class W cDone
```

## Why it is built this way

**Raw and wiki are separate.** `raw/` holds what came in, untouched, so you can always go back to the source and prove where a fact came from. `wiki/` holds what was understood. If an agent damages a wiki page, you rebuild it from raw. If it could damage raw, you lose the evidence. After you take a snapshot (`python -I -X utf8 tools/vault_doctor.py --snapshot`), the doctor reports an ERROR if anything in `raw/` is deleted or changed: by size for every file, and also by content (a sha256 hash) for files up to 50 MB. Files added to `raw/` after the snapshot are not flagged (new imports are normal), so take a new snapshot after you deliberately add raw files.

The [vault checker](https://github.com/jenny-gecglr/second-brain-kit/tree/main/skills/obsidian-second-brain-vault-checker) in second-brain-kit is a second, optional tool with its own snapshot. The two do not read each other's file:

| Tool | Its snapshot of `raw/` | Command that renews it |
|---|---|---|
| the doctor in your vault | `tools/raw_manifest.json` | `python -I -X utf8 tools/vault_doctor.py --snapshot` |
| the optional vault checker | `.vaultlint-raw.json` in the vault root | its own `snapshot` command |

If you use both, renew both after you add raw files. If you use only the doctor, there is only the first one.

**One constitution file.** `AGENTS.md` holds all rules. `CLAUDE.md` only points to it. Other agents (Codex, Gemini CLI) read `AGENTS.md` too, so the rules are the same whoever works in the vault. Keep it under 200 lines: a long rule file is not read carefully. Move detail into `wiki/rules/`.

**An index and a log, always.** After every operation the agent updates `wiki/INDEX.md` and appends one line to `wiki/log.md`. The index lets it find things without opening everything. The log lets you (and the next session) see what happened and when.

**Labels on claims.** `[MEASURED]`, `[SOURCED]`, `[OWNER]`, `[UNVERIFIED]` (see `AGENTS.md`). The point is that a reader can tell a computed number from a remembered one.

## Find things yourself
The vault is an archive first. You do not need the agent to look something up:
- **Search:** Obsidian's search pane (by default `Ctrl+Shift+F`) finds any word in any note.
- **Index:** `wiki/INDEX.md` lists every page by type; open it and scroll or press `Ctrl+F`.
- **Graph and links:** open a page and follow its links, or open the graph view to see what sits next to it.
- **Folders:** `raw/` has the original files, `wiki/` the written pages, `conversations/` your chats.
Ask the agent when you want a summary or a comparison; look yourself when you only want to know where something is.

## Page naming
- Meaningful names, no numbers, no dates in the file name (`engagement-rules.md`, not `01-rules-2026-03-04.md`). The date goes in the frontmatter. A graph node is named after the file, so numbered names become unreadable graphs.
- The same name in two folders confuses links. The doctor reports it as INFO.

## Frontmatter
Every wiki page starts with:
```yaml
---
type: source        # source | rule | decision | lesson | formula | tool | synthesis | index
updated: 2026-01-31
privacy: open       # optional: open | internal | private
---
```
Templates exist in `templates/` for decision, lesson, source, rule and formula. Tool and synthesis pages use the same frontmatter (`type:`, `updated:`).

## Links
Use `[[page-name]]`. Obsidian then shows backlinks and a graph. The doctor reports broken links and orphan pages so the graph stays connected.

## Hub pages: how the graph gets its "balls"
A hub page is the main page of a topic. It links every page of that topic, and those pages link back, so the graph shows one big dot with its notes around it. This is what turns a pile of files into a second brain: from one note you reach everything that belongs to it. So it is a required part of every import, not an extra. You do not draw it by hand. It happens in this order:

| When | What happens | Who |
|---|---|---|
| You copy the template | the folders are already there; the graph is almost empty | you |
| You import a source (chapters 04 to 09) | the agent shows the groups it found and you choose | you decide |
| After your yes | it writes the pages, one hub page for every channel and every topic with two or more pages, and the links between them | the agent |
| In the same operation | it updates `INDEX.md` and `log.md` and runs the link check and the doctor, which report broken links, pages without a hub and pages nobody links to | the agent |
| A new folder with notes appears | it tells you, and you add a color for it ([chapter 16](16-make-it-yours.md)) | you pick the color |
| A category has two or more hubs | a main hub joins them, for example "Work" or "Learning" | you name it, the agent builds it |
| Later, with every new piece of information you approve | existing pages are updated, new pages are added to their hub and linked to related pages | the agent |

So the graph has levels: **top page, main hubs, topic hubs, notes**, with links between topics across them. It starts small and gets denser with every import.

A channel hub lives in its own folder under `wiki/sources/`. A topic hub that joins notes from several folders, and every main hub, lives in `wiki/syntheses/`. The top page is `wiki/syntheses/my-second-brain.md`; the template has it already. It links every main hub, so no topic stays an island.

**Links between topics** are the second half. When a lesson from one topic helps another, the two pages link to each other. The agent writes a link when the text itself gives the reason, and shows you the ones it only guesses.

**See what is missing yourself.** The kit has its own small link checker. It only reads, needs nothing installed besides Python and uses no AI:
```powershell
python -I -X utf8 tools/link_check.py
```
| It says | Meaning |
|---|---|
| `ALONE` | the page is connected to nothing |
| `ISLAND` | a group of pages is linked inside, but not to the rest |
| `NO HUB` | the page has a link, but no hub page is linked with it both ways |
| `ONE WAY` | the page has no hub yet: a hub links to it, but it does not link back |
| `MENTION` | the page names another page in its text without linking to it |

It compares names and links, not meaning. So say `link check` to the agent: it runs the script, adds the related pages it finds by reading, and proposes the links with a reason. You approve, then it writes them.

**Already have a vault from this kit?** Copy the files of `vault-template/tools` into your vault's `tools` folder (keep your own `private_words.txt` if you have one) and `vault-template/wiki/syntheses/my-second-brain.md` into your `wiki/syntheses`, `vault-template/Notes and tasks.md` into the vault root, `vault-template/skills/Rule-map.md` into your `skills` folder (only if you do not have one yet), and the files of `vault-template/scripts` into your `scripts` folder. In `AGENTS.md` replace rules 7 and 8 of section 1, the `tools/` line of section 3, the part "Hub pages and links" of section 4 and all of section 5, and copy point 5 of section 2 (your language) and the line about installing a skill in section 10. Add `[[my-second-brain]]` to `wiki/INDEX.md`. Then ask: `List the topics in wiki/ that have two or more pages and no hub page, and the pages without any link. Propose the hubs and links, and write nothing until I say yes.` If you already have rule pages, ask as well: `Fill skills/Rule-map.md from my pages in wiki/rules/ and show me the rows first.`

## Graph colors (optional)
Obsidian can color graph nodes by folder (Settings, Graph view, Groups). When you add a new folder that will hold notes, add a group for it. This setting is stored in `.obsidian/graph.json`; edit it only while Obsidian is closed, and copy the file first.

## Hex colors in notes
Write hex codes in code format: put a backtick (the character `` ` ``) before and after the code, for example `#00FF41`. If you cannot find that key on your keyboard, ask the agent to do it. A bare `#00FF41` is read as a tag and creates an empty tag node.
