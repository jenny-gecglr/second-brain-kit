# Watch Journal

**Netflix, Disney+, HBO Max and IMDb in one private journal, with nothing guessed.**

*Python CLI and Claude Code skill*

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-582377.svg) ![Language: Python](https://img.shields.io/badge/language-Python-1F3026.svg)

## What it does for you

- **It keeps itself up to date.** Once a week a scheduled task opens your own signed-in browser and collects:

  | Source | What it reads | What happens |
  |---|---|---|
  | Netflix | Viewing history ("Download all") and Continue Watching | History is verified into the journal; unfinished titles get a note |
  | Disney+ | Watch Again and Continue Watching | Watch Again titles are added after a name and year check; unfinished titles get a note |
  | HBO Max | My Stuff, both tabs: Continue Watching and My List | Unfinished titles get a note; My List titles are only reported, since they are not watched |
  | IMDb | Your watchlist and ratings exports | Titles on your lists are added as seen, so leave the watchlist out if yours is a to-watch list; ratings, IMDb scores and genres fill empty cells |
  | IMDb dataset | The public [`title.ratings.tsv.gz`](https://datasets.imdbws.com/) (personal, non-commercial use) | Fills empty IMDb scores by IMDb id |

  Each weekly run first copies your tables into a dated backup folder. It opens only your own profile on each service, and it does not replace your online page if the new one has fewer titles.

- **Just tell your AI.** Saw something at the cinema, or on a service with no export? Say "I watched X". It asks for your rating and writes it in your journal. If you use IMDb, it checks the title and year with you, then adds it to your IMDb watchlist with the rating you gave, in your signed-in browser. If you use that list for titles still to watch, it sets only the rating.
- **Nothing is guessed.** A title from your viewing history is written only when one catalog entry matches both the name in your export and a second source (original title and year); anything else waits in `Review.md` for you. A title that has no history behind it (Watch Again, "I watched X") is checked by name and year first, and reported instead of added when it is unclear. An unfinished title that is not in your journal yet gets a row under the name the service shows.
- **Plain Markdown.** `Films.md` and `Series.md` read well in any editor, including Obsidian, and you can add your own columns.
- **One HTML page.** Search, genre filters, collections (a film series or a whole cinematic universe), a "By collection" view in release order, and a Share button.

**Needs:** Python 3. A free TMDB API key only for your own history; the sample needs no account and no key.

![The author's watch journal: a grid of posters sorted by IMDb rating](examples/journal_page.jpg)

![The same journal grouped by collection](examples/journal_collections.jpg)

The author's own journal page, with over a thousand titles. It has extras of its own; the page this skill builds is simpler.

Posters and title data: TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.

## Try it on the sample

The sample in `examples/` is invented, and the catalog is a local file, so nothing goes online:

```bash
git clone https://github.com/jenny-gecglr/second-brain-kit
cd second-brain-kit/skills/watch-journal
python -B -X utf8 scripts/watch_journal.py netflix examples/netflix.csv --journal my-journal --catalog examples/catalog.json --hints examples/hints.txt
```

```
export: 9 row(s), 6 title(s) | looked up: 6
tables: 4 added, 0 updated
waiting for your check: 2
  see my-journal/Review.md
  titles without a hint: my-journal/hints_needed.txt
```

It exits with code 1, because two titles wait for you. `Films.md` now starts like this (empty columns left out):

| Date | Title | Local title | Year | Platform | Rewatched |
|---|---|---|---|---|---|
| 2026-03-14 | The Copper Lighthouse | | 2019 | Netflix | Netflix: 2 record(s), 2026-01-02 / 2026-03-14 |
| 2026-02-01 | Glass Meridian | | 2021 | Netflix | |
| 2026-01-18 | The Paper Orchard | Jardin de Papier | 2017 | Netflix | |

The catalog holds two films called Glass Meridian; the year picked the right one. `Review.md` holds what could not be confirmed:

| OK | Export name | Last watched | Hint | Closest catalog entry |
|---|---|---|---|---|
| | Marigold Night Shift | 2026-01-11 | Marigold Night Shift (2009) | Marigold Night Shift (2016, film) |
| | Untitled Home Video | 2026-01-05 | none | not found |

Add the IMDb list and the unfinished list, fill genres and collections, record a cinema visit, and build the page:

```bash
python -B -X utf8 scripts/watch_journal.py imdb examples/imdb.csv --journal my-journal
python -B -X utf8 scripts/watch_journal.py unfinished examples/unfinished.json --journal my-journal
python -B -X utf8 scripts/watch_journal.py enrich --journal my-journal --catalog examples/catalog.json --collections examples/collections.txt
python -B -X utf8 scripts/watch_journal.py add "The Lantern Keeper" --journal my-journal --rating 8 --platform Cinema --date 2026-03-20
python -B -X utf8 scripts/watch_journal.py html --journal my-journal
```

```
IMDb export: 2 | already in the journal: 1 | added: 1 | episodes skipped: 0
marked unfinished: 1 | new rows: 0
checked: 5 | local titles added: 0 | genres added: 3 | collections added: 1 | not found: 0
collections file: 2 row(s) set
added: The Lantern Keeper (film)
written: my-journal/journal.html | 4 film(s), 2 series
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
| `--season-word TERM` | Your language's word for season, part or episode; repeat it for several words |
| `approve` | Apply the `x` and `-` marks in `Review.md` |
| `imdb EXPORT.csv` | Add a watchlist or ratings export. Matches by IMDb id first, so a title IMDb names differently is not added twice. Fills only empty cells, except `Added` and `Watchlist`, which follow the list export; leaves watch date and platform blank on new rows |
| `--journal-start DATE` | A rating older than this marks a listed title as seen before |
| `--as-of DATE` | With `imdb`: the day of the export, written next to the IMDb score (default today) |
| `unfinished LIST.json` | Note titles you have not finished; the note goes when a title leaves that service's list |
| `add "TITLE"` | Record one title, or update it if it is already there (a series is found without `--series`): `--year`, `--series`, `--rating 1-10`, `--date` (default today), `--no-date`, `--platform`, `--note` |
| `enrich` | Add posters, local titles, genres and collections; fills only empty cells |
| `--collections FILE` | With `enrich`: lines of `title or catalog collection\|collection to write` |
| `--ratings FILE` | With `enrich`: IMDb's `title.ratings.tsv.gz` fills empty IMDb cells by IMDb id |
| `html --title TEXT` | One page with search, genre filters, sorting and a view by collection. `--title` names the journal and is remembered; the skill asks for it on the first run |
| `--journal DIR` | Where your files live (all commands) |
| `--catalog FILE`, `--provider FILE.py`, `--language xx-XX` | Where titles are looked up (`netflix`, `enrich`) |

Exit codes: 0 done, 1 done but titles are waiting, 2 input error.

## Genres and collections

- **Genre.** Your IMDb export's `Genres` column wins. Other titles get genres from the catalog during `enrich`, written with IMDb's English names (for example `Sci-Fi`) whatever `--language` is.
- **Collection.** TMDB's film collection (for example a trilogy), written by `enrich`. A large universe is split into several TMDB collections, and TMDB has none for series. The `--collections` file joins them:

  ```
  # title or catalog collection|collection to write
  Copper Coast Collection|Copper Coast Saga
  Harbor Nine|Copper Coast Saga
  ```

- **On the page.** Genre buttons show a count; press one to filter, press it again to clear. The search box also finds collections, and a title it finds brings the rest of its collection with it. "By collection" shows each collection with two or more titles, oldest first. An opened card links to IMDb when the id is known. Share sends the link of a published page; for a page opened from your disk it saves a copy you can send (your notes and ratings are in it).
- **By hand.** `Genre` and `Collection` are ordinary columns. What you type stays: `enrich` fills only empty cells, and only the collections file changes a filled one.

The journal folder holds `Films.md`, `Series.md`, `Review.md`, `state.json` (what was matched) and `journal.html`. Before a table is replaced, the previous version is saved as `.bak`. The weekly run also keeps a dated copy of both tables and `state.json` under `backup/`.

A provider of your own is a Python file with `make_provider()`; the interface is described at the top of [scripts/providers.py](scripts/providers.py). It runs as code, so use only files you trust.

## Use it as a Claude Code skill

```
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/watch-journal ~/.claude/skills/
```

Give Claude your first Netflix export and ask it to start the journal. It asks before anything is sent to TMDB and never marks the review list for you. Offering the weekly update is the last step of the first run; it creates the scheduled task only after your yes and your choice of day and time. If you keep a copy of the page at a web link and agree to it, the weekly run publishes the rebuilt page to that same link, the way it was first published (the scripts publish nothing themselves). Some hosts, such as a claude.ai artifact, block images from other sites, so posters do not show there; the page only links them from TMDB.

It never types a password, never removes, hides or clears anything on a service, and never accepts an uncertain title. It sets a rating on IMDb only for a title you said you watched, with the number you said. Reading a service with a browser assistant is between you and that service, so check its terms.

## How it works

The first run goes from the setup check to the report, and its last step offers the weekly update.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart TB
    subgraph FIRST["First run"]
        direction TB
        A1["Setup check: Python, self-check, TMDB key, journal folder"]:::cTool --> A2{"You agree to what is sent to TMDB"}:::cGate
        A2 --> A3["Your exports: Netflix history, IMDb watchlist and ratings"]:::cBase
        A3 --> A4["Name the journal"]:::cGate
    end
    subgraph CHECK["Check every title from the history"]
        direction TB
        B1["Group episodes into titles"]:::cTool --> B2["Look up in TMDB or your own catalog"]:::cTool
        B2 --> B4{"Export name and hinted title on one entry, year close?"}:::cTool
        B3["Hints: original title, year"]:::cBase --> B4
        B4 -- "no" --> B5["Review.md"]:::cOut
        B5 --> B6{"You mark x or -"}:::cGate
    end
    subgraph SAID["You say: I watched X"]
        direction TB
        C1["Ask for your rating"]:::cGate --> C2{"Name and year clear?"}:::cGate
        C2 -- "yes, if you use IMDb" --> C3["IMDb watchlist and your rating"]:::cOut
        C2 -- "no" --> C4["Reported, not added"]:::cOut
    end
    subgraph BUILD["Fill in and build"]
        direction TB
        T["Films.md and Series.md"]:::cOut --> D1["Unfinished notes"]:::cTool
        D1 --> D2["Posters, local titles, genres, collections"]:::cTool
        D2 --> D3["Optional: empty IMDb scores from the IMDb dataset"]:::cTool
        D3 --> D4["journal.html: search, filters, collections, Share"]:::cOut
        D4 --> D5["Report: added, updated, waiting"]:::cOut
    end
    A4 --> B1
    B4 -- "yes" --> T
    B6 -- "x" --> T
    A3 -- "IMDb lists" --> T
    C2 -- "yes" --> T
    D5 -- "first run only" --> E0
    subgraph WEEK["Every week, in your signed-in browser, own profiles only"]
        direction TB
        E0{"Last step of the first run: you agree to a weekly update, pick day, time and optional parts"}:::cGate --> E1["Dated backup of the tables"]:::cTool
        E1 --> E2["Netflix history, checked as above"]:::cBase
        E2 --> E3["Continue Watching: Netflix, Disney+, HBO Max"]:::cBase
        E3 --> E4["Disney+ Watch Again, added after a name and year check"]:::cBase
        E4 --> E5["HBO Max My List, reported only"]:::cBase
        E5 --> E6["IMDb watchlist and ratings exports"]:::cBase
        E6 --> E7["Fill in, rebuild journal.html"]:::cTool
        E7 --> E8["Optional: same web link, not if titles went missing"]:::cOut
        E8 --> E9["Optional: new finished titles to your IMDb watchlist"]:::cOut
        E9 --> E10["Weekly report: added, unfinished, waiting, IMDb watchlist, web page, unclear, not read"]:::cOut
    end
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

The exact rule for the viewing history: the catalog entry's known names (all languages and alternative titles) must contain both the export name and the hinted original title, and the release year may differ from the hint by at most 1 for films and 2 for series. For other titles, `enrich` adds details only when the catalog has the exact name and, when the row has a year, that year. A row without a year is filled only when exactly one catalog entry has that name, and then gets its year.

## What makes it different

- Two-sided verification with a human review list, instead of "best search result".
- Several services and IMDb end up in one journal, kept current by a weekly task in your own browser.
- Your data stays in plain Markdown that reads well in any editor, including Obsidian.
- The lookup is replaceable, so it runs on the sample with no key at all.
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
| Your exports | Real use | Netflix viewing activity download; IMDb watchlist and ratings exports |
| A browser assistant in your signed-in browser | The weekly update and IMDb watchlist entries | For example Claude in Chrome |
| A web browser | Opening the page | Any current one |

No third-party Python packages.

## TMDB attribution

This product uses the TMDB API but is not endorsed or certified by TMDB.

The page shows this sentence when the journal was built with TMDB lookups. TMDB sets the terms for using its data and posters, including how attribution must look. Read their current terms before you publish anything built with it. The page loads posters from TMDB's image server when you open it.

## Self-check

```
python -B -I -X utf8 scripts/selftest.py
```

Expected last line: `SELFTEST OK 87/87`. It uses invented titles and makes no network calls.

## FAQ

**What leaves my computer?**
With TMDB: title names, years and IMDb ids. With `--catalog`: nothing. If you agree to them, the optional parts also send your rating and watchlist entries to IMDb and publish the page to your own link. The weekly task reads the services in your own browser.

**My profile is not in English.**
Pass `--language` (for example `de-DE`) so local names are known, `--season-word` once for each local word for season, part or episode (for example `--season-word Staffel --season-word Folge`), and give hints with the original titles.

**Why was a title I know is right left for review?**
Usually the hint's year is off, or the catalog does not list the name your export uses. Mark it `x`.

**A wrong title got into a table.**
Remove the row, and set that name's `status` to `dropped` in `state.json`, or the next run writes it again.

## Limitations

- The TMDB provider uses the public TMDB v3 search endpoint.
- Grouping is a heuristic: a film title with two or more colons is grouped as a series under its first part. Such a title usually ends up in the review list.
- Disney+ Watch Again shows only some titles and no dates, so those titles have an empty watch date.
- Export formats and service pages can change. The Netflix file needs `Title` and `Date`; the IMDb file needs `Const`, `Title`, `Title Type`, `Year`, `Your Rating`, `IMDb Rating` and `Created` or `Date Rated`, and uses `Genres` when it is there.
- Each uncertain or new title costs several API requests; a long history takes a while on the first run.
- The table format is plain: a `|` inside a title is written as `/`.

## Related repositories

This skill is also published as its own repository: [watch-journal](https://github.com/jenny-gecglr/watch-journal). It works on its own; the rest of the kit is not needed.

## License

MIT. See [LICENSE](LICENSE).
