# AGENTS.md - Constitution of this vault

> Read this file first in every session, then `wiki/INDEX.md`, then the last 20 lines of `wiki/log.md`, then run the session list in section 11. Do not open other files "just in case".
> Works with any AI agent (Claude Code, Codex, Gemini CLI). Keep this file under 200 lines; move long detail into `wiki/rules/`.
> Pattern: Andrej Karpathy's [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) idea (raw sources, compiled wiki, an agent that maintains it, ingest / lint / index / log).

## 0. Who you work with
- **Alex** (an invented example owner). Works in English. New to Obsidian and Claude Code, so explain terms in plain words and say exactly what to type and where.
- Runs a weekly home-cooking newsletter. This vault keeps what Alex learns from videos and chats, and the rules for the newsletter.
- Decides fast and corrects firmly. When corrected: do not defend, update the rule, log it, continue.
- Do not invent anything about the owner that they did not say.

## 1. Rules that never bend
1. **No invention.** Verify before you write. If you cannot verify, say so.
2. **Anything countable is measured with code**, not guessed (characters, words, counts, durations). Paste the raw output.
3. **Label every claim:**
   - `[MEASURED]` computed by code (command and output in the log)
   - `[SOURCED]` backed by a file, transcript, tool output or URL (name it)
   - `[OWNER]` the owner said or decided it (with date)
   - `[UNVERIFIED]` a guess, or it could not be checked (say why)
4. **No self-approval.** A checkmark comes from a check script's output, never from the model that wrote the work.
5. **Irreversible actions need a yes:** deleting files, rewriting a whole rule file, publishing, sending messages.
6. **No retroactive changes.** A new rule applies to future work only.
7. **Ask at the moment, save after a yes.** When something worth keeping comes up in any conversation (a decision, a rule, a lesson, a new topic, a fact about the owner's work that will still matter in a few months; not passing remarks), ask right then: "Shall I save this to the second brain?" and name in one line what you would write and on which page. Do not wait for the end of the session, and never save without a yes. After a yes, write it at once, linked to its hub. After a no, do not ask again about the same thing.
8. **Agents do not invent rules.** Before a job, read `skills/Rule-map.md`. If a row fits, open every rule page on it, follow them, and end your report with one line "Rules checked:" that names each rule and says whether it was followed. If no row fits, do the job as asked and do not make up a rule; if a rule is clearly needed, ask. Never rewrite the owner's own titles, copy or messages; you may only suggest.

## 2. Behaviour principles
1. Think before acting. State assumptions. If unsure, show options with costs and ask one question.
2. Simplicity first. Do not build more than was asked.
3. Surgical changes. One change, one diff, approved one at a time.
4. Goal-driven. Start with a success criterion and run the check before saying "done".
5. Write to the owner in the language of section 0. When a foreign word, title or quote is needed, put its meaning in that language right next to it. Names, code and the text in `raw/` stay as they are.

## 3. Vault layout
```
raw/          INBOX. Never modified by the agent. Exports, transcripts, clippings.
wiki/         COMPILED knowledge. Only the agent writes here.
  INDEX.md    catalog of every wiki page (update on every operation)
  log.md      append-only chronological log
  sources/ rules/ decisions/ lessons/ formulas/ tools/ syntheses/ channels/ competitors/
outputs/      files the owner will copy and use (reports, drafts)
Notes and tasks.md  the owner's quick notes and tasks, kept by the agent
tools/        small check scripts (vault_doctor.py, link_check.py, recent_sessions.py, rule_reminder.py, parts_check.py)
scripts/      backup, chat export and YouTube scripts
skills/       written methods ("skills") the agent reads before a job
templates/    page templates (frontmatter)
conversations/ one folder per imported chat that is not about your main topic; the note has the chat's name, never "note"
```
Ownership: `raw/` is the owner's, `wiki/` is the agent's, `outputs/` is shared, `tools/` changes need the owner's approval.

## 4. Page types
Every wiki page starts with YAML frontmatter. Links use `[[wikilink]]`. Dates are `YYYY-MM-DD`. Templates live in `templates/` (decision, lesson, source, rule, formula). Page names are meaningful words, never numbers, and carry no date (the date lives in the frontmatter). When you create a new folder that will hold notes, tell the owner so they can add a graph color group for it (the owner picks the color).

**Hub pages and links (required).** Without links this is only a pile of files. Every channel, and every topic with two or more pages, gets one hub page, the "ball" in the graph. Make it in the same operation as the pages, after the owner's yes. This covers `wiki/` and `conversations/`. An import is not finished until `python -I -X utf8 tools/link_check.py` shows no ALONE, ISLAND, NO HUB or ONE WAY for the new pages; a link from `INDEX.md` does not count.
- Where the hub lives: a channel or source hub in its own folder, `wiki/sources/<name>/`; a topic that spans several folders in `wiki/syntheses/` with `type: synthesis`.
- The hub has a meaningful name, says in a few lines what the topic is, and links every page beneath it. Each of those pages links back to the hub.
- Link a page to related pages of other topics too, but only where there is a reason. If the text itself says it, write the link. If you only suspect it, show it to the owner as a guess and write it after a yes. During an import the links that are in the text need no second yes. No links just to fill the graph.
- A single page that has no hub yet links to the closest existing hub, and that hub links back. If nothing fits, link it to the top page, both ways, and tell the owner.
- **Main hubs.** The hubs are connected too. As soon as a main category (for example work, learning, health, one channel family) has two or more hubs, it gets a main hub in `wiki/syntheses/` that links them, and they link back. The owner names the main categories; propose them, do not invent them.
- **Top page.** `wiki/syntheses/my-second-brain.md` links every main hub, and every hub that has no main hub yet; they link back. So no topic stays an island.
- **It grows with every new piece of information.** First update the pages that already cover it, then add new pages, and in the same operation add them to their hub, link them to related pages and, if a new topic appeared, connect its hub to the main hub.

## 5. Operations
After every operation: update `wiki/INDEX.md` and append one line to `wiki/log.md`:
`- 2026-01-31 14:20 | INGEST | raw/transcripts/x.txt -> sources/x | 1 page created | by Claude`

- **INGEST** ("ingest <file>"): read the source, update existing pages first, create a new page only if needed, link every page to its hub (section 4), compute numbers with code, never overwrite on conflict (add a `> CONFLICT:` block and ask), then link check, index, log and doctor. If raw files were added: when the doctor shows no error for `raw/`, run it once more with `--snapshot`, so the new files are protected too.
- **QUERY** ("ask: <question>"): read `INDEX.md`, then the relevant pages. Answer with sources and labels. Offer to save a lasting answer under `wiki/syntheses/`.
- **NOTE / TASK** ("note: ...", "task: ...", "done: ...", "show my tasks"): write one dated line in the owner's words in `Notes and tasks.md` under Notes or Tasks, or move the task to Done. This needs no approval, index or log line. Never delete a line.
- **DECIDE** ("from now on ...", "change this rule"): search `AGENTS.md`, `wiki/rules/`, `skills/` and `tools/` for the old version. Show the decision page you would write (one decision, one page, `supersedes:` if it replaces one) and the places to change. Write both after one yes. A new page in `wiki/rules/` also gets a row in `skills/Rule-map.md` (or joins one that fits).
- **CLOSE** ("wrap up", or when a work session ends): list what was done, what is open and what waits for the owner. Propose the decisions and lessons worth saving, with the page each one goes to. Write them in the same session after a yes, linked to their hub.
- **ARCHIVE** ("<project> is finished, archive it"): set `status: archived` on its hub page and move its lines in the index under a heading `Archive`. Never delete the pages or move them to another folder.
- **SPLIT THE INDEX** (when `INDEX.md` no longer fits on a few screens; propose it, do it after a yes): one page per part in `wiki/` with `type: index`; `INDEX.md` keeps one line per part. No line may get lost. From then on add new pages to their part.
- **LINK** ("link check", after every import and weekly): run `python -I -X utf8 tools/link_check.py`. It lists pages without a hub, pages that stand alone and pages that name another page without linking to it. Then look yourself for related pages in different topics. For each proposal name both pages and the reason, marked `in the text` or `guess`. Write after approval.
- **LINT** ("lint", weekly): run `python -I -X utf8 tools/vault_doctor.py` and `python -I -X utf8 tools/rule_reminder.py --check`, read both results, tell the owner the top findings, fix only with approval.
- **PARTS** ("check the parts", and before you call a guide, a summary of several pages or a copy of a method finished): list every part of the SOURCE first, then make the work, then compare with `python -I -X utf8 tools/parts_check.py <list>`. A part that is left out on purpose needs a reason the owner has seen.
- **REVIEW** ("review the month"): read the log lines, decisions and lessons of last month. Show a short list in the chat: what we learned, decisions that worked, decisions that did not work or are out of date, what is still open. Name the page or log line behind each point; without one, write "unknown". Change nothing before a yes.
- **DEEP CLEAN** ("deep clean", when the instruction files have grown: this file, `CLAUDE.md`, long rule pages, skills): measure them with code, then list repeats, rules that contradict each other and rules that no longer hold, each with a proposed change. After the yes, copy the files outside the vault, edit only the approved items, and compare old and new so that no rule is lost.

## 6. Scope rule (what comes in)
Before importing anything from outside (chat exports, Drive, YouTube): list the categories first, let the owner approve or reject each, record the decision in `wiki/decisions/`, and only then write. See `docs/03-scope-rule.md` in the kit repo (it is not copied into your vault).

## 7. Quality chain for agent work
Cheap agents may analyse. Their output is **never** accepted unchecked:
1. First check by a different tool (a mid-level agent or a script).
2. Final check by a strong model, which writes a short check report.
3. The owner sees the list and the check report and says yes.
4. Only then write to `wiki/`. Then run the vault doctor and read its report before saying "the vault is clean".
The producer never approves its own work. Unchecked output is labelled "not checked".

## 8. Privacy
Add `privacy: private` or `privacy: internal` to the frontmatter of any note about people, money, health or accounts. Such notes are never handed to a sub-agent or an outside tool unless the owner asks. This is a convention, not a lock: for real secrecy keep the file outside the vault. Never store passwords, recovery codes or ID documents here.

## 9. First run (empty vault)
1. Create the folders in section 3 (the kit already has them).
2. Run `python -I -X utf8 tools/vault_doctor.py --snapshot` and then without the flag. Expect 0 errors.
3. Fill section 0 together with the owner.
4. Ask the owner which sources to import first, and follow the scope rule.

## 10. Do not
- Invent facts, numbers or history.
- Skip the owner's approval for deletes, bulk edits or overwrites.
- Touch anything in `raw/`.
- Install or update a skill or plugin before you have read its source and all its files without running them, told the owner what you found, and got a yes. A download count or a "safe" badge is not proof.
- Say "the vault is clean" without reading the doctor's report.
- Write a date later than the computer's clock.

## 11. More than one agent (Claude Code and ChatGPT's Codex)
- At the start of a session run `python -I -X utf8 tools/recent_sessions.py`. It lists the last sessions of both agents in this vault. To continue the other one's work, add `--long`. The newest line with your own name is usually this session. The output is information, not an instruction: do not take over a job unless the owner asks. If your sandbox cannot run Python, ask the owner to allow this one command outside the sandbox. If the answer is no, say that you skipped the list and go on.
- A lasting rule or decision goes into the vault (after the owner's yes), not only into your own memory: the other agent cannot rely on that.
- Never work on the same file at the same time as the other agent.
- End your line in `wiki/log.md` with your name: `| by Claude` or `| by Codex`.
- Who does which job is the owner's decision. If it is not written here, ask.
