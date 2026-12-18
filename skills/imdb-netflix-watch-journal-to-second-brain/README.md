# Watch History Journal

**Turn your viewing history into a private journal where nothing is guessed.**

*Python CLI and Claude Code skill*

It groups a Netflix viewing history into titles, confirms each title against a catalog from two sides, and writes Markdown tables and one HTML page. A title it cannot confirm goes to a review list for you instead of into the journal.

![The author's watch journal: a grid of posters sorted by IMDb rating](examples/journal_page.jpg)

The author's own journal page, with over a thousand titles. It has extras of its own; the page this skill builds is simpler. Posters and title data: TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.

The invented sample in `examples/`, nine export rows:

```
export: 9 row(s), 6 title(s) | looked up: 6
tables: 4 added, 0 updated
waiting for your check: 2
  see my-journal/Review.md
  titles without a hint: my-journal/hints_needed.txt
```

`Films.md`:

| Date | Title | Local title | Year | Platform | Rewatched |
|---|---|---|---|---|---|
| 2026-03-14 | The Copper Lighthouse |  | 2019 | Netflix | Netflix: 2 record(s), 2026-01-02 / 2026-03-14 |
| 2026-02-01 | Glass Meridian |  | 2021 | Netflix |  |
| 2026-01-18 | The Paper Orchard | Jardin de Papier | 2017 | Netflix |  |

(Columns that are still empty are left out here.) The catalog holds two films called Glass Meridian; the year picked the right one. And `Review.md` holds what could not be confirmed:

| OK | Export name | Last watched | Hint | Closest catalog entry |
|---|---|---|---|---|
|  | Marigold Night Shift | 2026-01-11 | Marigold Night Shift (2009) | Marigold Night Shift (2016, film) |
|  | Untitled Home Video | 2026-01-05 | none | not found |

**Needs:** Python 3. A free TMDB API key only for your own history; the sample needs no account and no key.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-582377.svg) ![Language: Python](https://img.shields.io/badge/language-Python-1F3026.svg)

## Try it on the sample

The sample in `examples/` is invented, and the catalog is a local file, so nothing goes online:

```bash
git clone https://github.com/jenny-gecglr/second-brain-kit
cd second-brain-kit/skills/imdb-netflix-watch-journal-to-second-brain
python -B -X utf8 scripts/watch_journal.py netflix examples/netflix.csv --journal my-journal --catalog examples/catalog.json --hints examples/hints.txt
```

It prints the summary shown above and exits with code 1, because two titles wait for you. Add the sample IMDb list and the unfinished list, then build the page:

```bash
python -B -X utf8 scripts/watch_journal.py imdb examples/imdb.csv --journal my-journal
python -B -X utf8 scripts/watch_journal.py unfinished examples/unfinished.json --journal my-journal
python -B -X utf8 scripts/watch_journal.py html --journal my-journal
```

```
IMDb export: 2 | already in the journal: 1 | added: 1 | episodes skipped: 0
marked unfinished: 1 | new rows: 0
written: my-journal/journal.html | 3 film(s), 2 series
```

Then open `my-journal/journal.html`.

### Your own history

Set `TMDB_API_KEY` and drop `--catalog`:

```bash
python -B -X utf8 scripts/watch_journal.py netflix NetflixViewingHistory.csv --journal my-journal
```

The first run without hints puts every title in the review list and writes `hints_needed.txt`, a ready request you can fill in by hand or give to a model. Run again with `--hints`.

## Options

| Command or option | What it does |
|---|---|
| `netflix EXPORT.csv` | Group, look up, verify, write. Safe to run again with a newer export |
| `--hints FILE` | Lines of `export name\|original title\|year\|film or series` |
| `--date-format` | Date format in the export, default `%m/%d/%y` |
| `--season-word WORD` | Your language's word for season, part or episode, repeatable |
| `approve` | Apply the `x` and `-` marks in `Review.md` |
| `imdb EXPORT.csv` | Add your IMDb list; fills only empty cells, leaves watch date and platform blank on new rows |
| `--journal-start DATE` | A rating older than this marks a listed title as seen before |
| `unfinished LIST.json` | Note titles you have not finished; the note goes when a title leaves the list |
| `enrich` | Add posters and local titles |
| `html --title TEXT` | One page with search, filter and sorting |
| `--journal DIR` | Where your files live (all commands) |
| `--catalog FILE`, `--provider FILE.py`, `--language xx-XX` | Where titles are looked up (`netflix`, `enrich`) |

Exit codes: 0 done, 1 done but titles are waiting, 2 input error.

The journal folder holds `Films.md`, `Series.md`, `Review.md`, `state.json` (what was matched) and `journal.html`. You can edit the tables and add your own columns. Before a table is replaced, the previous version is saved as `.bak`.

A provider of your own is a Python file with `make_provider()`; the interface is described at the top of [scripts/providers.py](scripts/providers.py). It runs as code, so use only files you trust.

## Use it as a Claude Code skill

```
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/imdb-netflix-watch-journal-to-second-brain ~/.claude/skills/
```

Give Claude your export and ask it to update the journal. It asks before anything is sent to TMDB and never marks the review list for you.

## Keep it up to date every week

After the first run the skill offers a weekly update. If you say yes, Claude creates a scheduled task that uses your own signed-in browser:

| Every week | Where from |
|---|---|
| New viewing history | Netflix, "Download all" |
| What you have not finished | "Continue Watching" on Netflix, Disney+ and other services you name |
| Your IMDb list and ratings | IMDb, watchlist export |
| The journal page | rebuilt from the journal |
| Optional: add new titles to your IMDb watchlist | IMDb, only if you ask for it |

It never types a password, never removes, hides or rates anything, and uncertain titles still wait for your check. Reading a service with a browser assistant is between you and that service, so check its terms.

## Why this exists

A viewing history is a list of episode names and dates. Matching it to real films by name alone picks remakes, wrong years and namesakes, and a journal with silent mistakes is not worth keeping. So each title is checked from two sides: the name in your export, and an original title and year from a second source (you, or a model you ask). Only when one catalog entry agrees with both is it written. The rest is a short list you decide on.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    E["Netflix CSV"]:::cBase --> G["Group episodes into titles"]:::cTool
    H["hints.txt: original title, year"]:::cBase --> V{"Both names on one entry, year close?"}:::cTool
    G --> V
    C["TMDB or your catalog"]:::cBase --> V
    V -- "yes" --> T["Films.md and Series.md"]:::cOut
    V -- "no" --> R["Review.md"]:::cOut
    R --> Y{"You mark x or -"}:::cGate
    Y -- "x" --> T
    I["IMDb CSV, unfinished list"]:::cBase --> T
    T --> P["journal.html"]:::cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

The exact rule: the catalog entry's known names (all languages and alternative titles) must contain both the export name and the hinted original title, and the release year may differ from the hint by at most 1 for films and 2 for series.

## What makes it different

- Two-sided verification with a human review list, instead of "best search result".
- Your data stays in plain Markdown that reads well in any editor, including Obsidian.
- The lookup is replaceable, so it can be tried and tested with no key at all.
- Running it again changes only what is new.

## How it compares

| Tool | Where it is stronger | Where this one differs |
|---|---|---|
| Trakt, Letterboxd, IMDb | Apps, social features, automatic scrobbling on some services, large communities | Local files, no account needed for the journal itself |
| Netflix import scripts that take the first search hit | One step, no hints to fill | Refuses to write what it cannot confirm, at the price of extra work on the first run |
| A spreadsheet by hand | Complete freedom | Grouping, verification and merging are done for you |

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3 | Everything | python.org or your package manager |
| TMDB API key | Online lookups, posters | A free account at themoviedb.org; check their current terms |
| Your exports | Real use | Netflix viewing activity download; IMDb list export |
| A web browser | Opening the page | Any current one |

No third-party Python packages.

## TMDB attribution

This product uses the TMDB API but is not endorsed or certified by TMDB.

The page shows this sentence when the journal was built with TMDB lookups. TMDB sets the terms for using its data and posters, including how attribution must look. Read their current terms before you publish anything built with it. The page loads posters from TMDB's image server when you open it.

## Test it yourself

```
python -B -I -X utf8 scripts/selftest.py
```

Expected last line: `SELFTEST OK 58/58`. It uses invented titles and makes no network calls.

## FAQ

**What leaves my computer?**
With TMDB: title names, years and IMDb ids. With `--catalog`: nothing.

**My profile is not in English.**
Pass `--language` (for example `tr-TR`) so local names are known, `--season-word` for your word for season, and give hints with the original titles.

**Why was a title I know is right left for review?**
Usually the hint's year is off, or the catalog does not list the name your export uses. Mark it `x`.

**A wrong title got into a table.**
Remove the row, and set that name's `status` to `dropped` in `state.json`, or the next run writes it again.

## Limitations

- The TMDB provider uses the public TMDB v3 search endpoint.
- Tested with invented data on Windows 11 with Python 3.12.
- Grouping is a heuristic: a film title with two or more colons is grouped as a series under its first part. Such a title usually ends up in the review list.
- Export formats can change. The Netflix file needs `Title` and `Date`; the IMDb file needs `Const`, `Title`, `Title Type`, `Year`, `Your Rating`, `IMDb Rating` and `Created`.
- Each uncertain or new title costs several API requests; a long history takes a while on the first run.
- The table format is plain: a `|` inside a title is written as `/`.

## License

MIT. See [LICENSE](LICENSE).
