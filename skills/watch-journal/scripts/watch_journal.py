#!/usr/bin/env python3
"""A private watch journal in Markdown, built from your own exports.

  python watch_journal.py netflix EXPORT.csv --journal DIR [--hints FILE]
  python watch_journal.py approve --journal DIR
  python watch_journal.py imdb EXPORT.csv --journal DIR [--journal-start YYYY-MM-DD]
  python watch_journal.py add "TITLE" --journal DIR [--year Y] [--series] [--rating N] [--platform P]
  python watch_journal.py unfinished LIST.json --journal DIR
  python watch_journal.py enrich --journal DIR [--collections FILE] [--ratings FILE]
  python watch_journal.py html --journal DIR [--title TEXT]

Lookups use TMDB (TMDB_API_KEY), a local --catalog FILE, or your own --provider FILE.py.

Exit codes: 0 done, 1 done but titles are waiting for your check, 2 input error.
"""
import argparse
import csv
import datetime
import gzip
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import netflix          # noqa: E402
import page             # noqa: E402
import providers        # noqa: E402
from journal import (adopt, KINDS, JournalError, cell, genre_text, load_state, load_tables,   # noqa: E402
                     normalise, row_key, save_state, write_file)

IMDB_SERIES = {"tv series", "tv mini series", "tvseries", "tvminiseries"}


def save(folder, tables, state):
    for table in tables.values():
        table.save()
    save_state(folder, state)


def used(state, provider):
    if provider.name not in state["sources"]:
        state["sources"].append(provider.name)


def cmd_netflix(args, provider):
    state, tables = load_state(args.journal), load_tables(args.journal)
    approved, dropped = netflix.apply_marks(args.journal, state)
    rows = netflix.read_export(args.export, args.date_format)
    grouped = netflix.group(rows, state["netflix"], netflix.season_pattern(args.season_word))
    looked_up = netflix.update_state(state, grouped, netflix.read_hints(args.hints), provider)
    used(state, provider)
    added, updated = netflix.fill_rows(state, tables)
    save(args.journal, tables, state)
    waiting = netflix.write_review(args.journal, state)
    print("export: %d row(s), %d title(s) | looked up: %d" % (len(rows), len(grouped), looked_up))
    if approved or dropped:
        print("your marks: %d accepted, %d left out" % (approved, dropped))
    print("tables: %d added, %d updated" % (added, updated))
    print("waiting for your check: %d" % waiting)
    if waiting:
        print("  see %s" % os.path.join(args.journal, netflix.REVIEW_FILE).replace(os.sep, "/"))
    if os.path.exists(os.path.join(args.journal, netflix.HINT_FILE)):
        print("  titles without a hint: %s" % os.path.join(args.journal, netflix.HINT_FILE).replace(os.sep, "/"))
    return 1 if waiting else 0


def cmd_approve(args, provider):
    state, tables = load_state(args.journal), load_tables(args.journal)
    approved, dropped = netflix.apply_marks(args.journal, state)
    added, updated = netflix.fill_rows(state, tables)
    save(args.journal, tables, state)
    waiting = netflix.write_review(args.journal, state)
    print("accepted: %d, left out: %d | tables: %d added, %d updated | still waiting: %d"
          % (approved, dropped, added, updated, waiting))
    return 1 if waiting else 0


def cmd_imdb(args, provider):
    try:
        with open(args.export, encoding="utf-8-sig", newline="") as handle:
            entries = list(csv.DictReader(handle))
    except (OSError, UnicodeError, csv.Error) as error:
        raise JournalError("cannot read %s (IMDb exports are UTF-8): %s" % (args.export, error))
    needed = {"Const", "Title", "Title Type", "Year", "Your Rating", "IMDb Rating"}
    if not entries or needed - set(entries[0]) or not {"Created", "Date Rated"} & set(entries[0]):
        raise JournalError("%s needs the columns %s" % (args.export, ", ".join(sorted(needed) + ["Created or Date Rated"])))
    state, tables = load_state(args.journal), load_tables(args.journal)
    existing = {}
    for table in tables.values():
        for row in table.rows:
            existing[(normalise(row.get("Title")), row.get("Year", ""))] = row
    by_imdb = {}   # the same title can be named differently by IMDb, so the id is tried first
    for table in tables.values():
        for row in table.rows:
            tt = state["titles"].get(row_key(row), {}).get("imdb")
            if tt:
                by_imdb[tt] = row
    fresh = {kind: [] for kind in KINDS}
    matched = added = skipped = 0
    for r in entries:
        type_name = r["Title Type"].strip().lower()
        if type_name in ("tv episode", "tvepisode"):
            skipped += 1
            continue
        kind = "series" if type_name in IMDB_SERIES else "film"
        rating = r["Your Rating"]
        genres = genre_text(r.get("Genres", ""))   # IMDb list exports have it; older ones may not
        score = "%s (export %s)" % (r["IMDb Rating"], args.as_of) if r["IMDb Rating"] else ""
        key = (normalise(r["Title"]), r["Year"])
        # only a list export says the title is on a list; a ratings export has no Created column
        is_list = "Created" in r
        row = by_imdb.get(r["Const"])
        if row is None:
            row = existing.get(key)
        adopted = row is None and adopt(tables, state, r["Title"], r["Year"])
        if adopted:
            row = existing[key] = by_imdb[r["Const"]] = adopted
            fresh[kind].append(row)
        if row is None:
            # watch date, local title and platform stay empty: the export does not know them
            row = {"Title": cell(r["Title"]), "Year": r["Year"], "Genre": genres, "My rating": rating,
                   "IMDb": score, "Watchlist": "yes" if is_list else "no", "Added": r.get("Created", "")}
            fresh[kind].append(row)
            existing[key] = by_imdb[r["Const"]] = row
            added += 1
        else:
            matched += 1
            if is_list:
                row["Added"] = r.get("Created") or row.get("Added", "")
                row["Watchlist"] = "yes"
            row["My rating"] = row.get("My rating") or rating
            row["IMDb"] = row.get("IMDb") or score
            row["Genre"] = row.get("Genre") or genres
            rated = r.get("Date Rated", "")
            if args.journal_start and rated and rated < args.journal_start and not row.get("Rewatched"):
                row["Rewatched"] = "rated on IMDb on %s, so seen before" % rated
        state["titles"].setdefault(row_key(row), {})["imdb"] = r["Const"]
    for kind in KINDS:
        fresh[kind].sort(key=lambda x: (x["Added"], x["Title"]), reverse=True)
        tables[kind].rows += fresh[kind]
    save(args.journal, tables, state)
    print("IMDb export: %d | already in the journal: %d | added: %d | episodes skipped: %d"
          % (len(entries), matched, added, skipped))
    return 0


def cmd_add(args, provider):
    """One title you tell it about: a cinema visit, a disc, a platform with no export."""
    title, day = cell(args.title_name), "" if args.no_date else args.date or datetime.date.today().isoformat()
    if not title:
        raise JournalError("give the title")
    if args.rating is not None and not 1 <= args.rating <= 10:
        raise JournalError("--rating is a whole number from 1 to 10")
    try:
        if day:
            datetime.date.fromisoformat(day)
    except ValueError:
        raise JournalError("--date is written YYYY-MM-DD")
    state, tables = load_state(args.journal), load_tables(args.journal)
    kind = "series" if args.series else "film"
    def called(k):
        return [r for r in tables[k].rows
                if normalise(title) in (normalise(r.get("Title")), normalise(r.get("Local title")) or None)
                and (not args.year or r.get("Year") in (args.year, "", None))]

    same = called(kind)
    if not same and not args.series and called("series"):   # a series named without --series
        kind, same = "series", called("series")
    if args.year and any(r.get("Year") == args.year for r in same):
        same = [r for r in same if r.get("Year") == args.year]
    if len(same) > 1:
        raise JournalError("%d titles are called %s: add --year" % (len(same), title))
    if same:
        row = same[0]
        if args.year and not row.get("Year"):
            old = state["titles"].pop(row_key(row), None)
            row["Year"] = args.year
            if old is not None:
                state["titles"][row_key(row)] = old
        again = "again on %s" % day
        if day and row.get("Date") and row["Date"] != day and again not in row.get("Rewatched", ""):
            row["Rewatched"] = "; ".join(x for x in (row.get("Rewatched"), again) if x)
        row["Date"] = row.get("Date") or day
    else:
        row = {"Title": title, "Year": args.year, "Date": day, "Watchlist": "no"}
        tables[kind].rows.insert(0, row)
    # what you say now replaces what was there; what you leave out stays
    if args.rating is not None:
        row["My rating"] = str(args.rating)
    if args.platform:
        row["Platform"] = cell(args.platform)
    if args.note:
        row["Note"] = cell(args.note)
    save(args.journal, tables, state)
    print("%s: %s (%s)" % ("updated" if same else "added", row["Title"], kind))
    return 0


def cmd_unfinished(args, provider):
    try:
        with open(args.list, encoding="utf-8-sig") as handle:
            platforms = json.load(handle)
        items = [(p, o) for p, objects in platforms.items() for o in objects]
        for _, o in items:
            o["name"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise JournalError('%s must look like {"Platform": [{"name": "..."}]}: %s' % (args.list, error))
    state, tables = load_state(args.journal), load_tables(args.journal)
    # notes written by an earlier run are removed for the platforms in this list only
    for table in tables.values():
        for row in table.rows:
            note = row.get("Note", "")
            for platform in platforms:
                note = re.sub(r"(?: · )?Unfinished \(%s(?:, [^)]*)?\)" % re.escape(cell(platform)), "", note)
            row["Note"] = note.strip(" ·")
    marked, added = 0, []
    for platform, o in items:
        info = o.get("info", "")
        text = "Unfinished (%s%s)" % (cell(platform), ", " + cell(info).replace(")", "]") if info else "")
        target = None
        for kind, table in tables.items():
            if o.get("kind") and o["kind"] != kind:
                continue
            for row in table.rows:
                if normalise(o["name"]) in (normalise(row.get("Title")), normalise(row.get("Local title")) or None):
                    target = target or row
        if target is None:
            kind = "series" if o.get("kind") == "series" else "film"
            target = {"Title": cell(o["name"]), "Platform": cell(platform), "Watchlist": "no"}
            tables[kind].rows.insert(0, target)
            added.append(o["name"])
        target["Note"] = ("%s · %s" % (target.get("Note", ""), text)).strip(" ·")
        marked += 1
    save(args.journal, tables, state)
    print("marked unfinished: %d | new rows: %d %s" % (marked, len(added), ", ".join(added)))
    return 0


def read_collections(path):
    """{normalised name: collection} from 'title or catalog collection|collection to write' lines."""
    mapping = {}
    if not path:
        return mapping
    try:
        with open(path, encoding="utf-8-sig") as handle:
            lines = handle.read().splitlines()
    except (OSError, UnicodeError) as error:
        raise JournalError("cannot read %s: %s" % (path, error))
    for line in lines:
        if line.strip().startswith("#") or "|" not in line:
            continue
        name, collection = (p.strip() for p in line.rsplit("|", 1))
        if normalise(name) and collection:
            mapping[normalise(name)] = cell(collection)
    return mapping


def apply_collections(tables, state, mapping):
    """Put each row whose title, local title or catalog collection is in the file into that collection."""
    changed = 0
    for table in tables.values():
        for row in table.rows:
            info = state["titles"].get(row_key(row), {})
            for name in (row.get("Title"), row.get("Local title"), info.get("collection"), row.get("Collection")):
                wanted = mapping.get(normalise(name)) if normalise(name) else None
                if wanted:
                    if row.get("Collection") != wanted:
                        row["Collection"] = wanted
                        changed += 1
                    break
    return changed


def fill_ratings(path, tables, state):
    """Fill empty IMDb cells from IMDb's title.ratings.tsv(.gz), matched by the IMDb id only."""
    empty = {}
    for table in tables.values():
        for row in table.rows:
            tt = state["titles"].get(row_key(row), {}).get("imdb")
            if tt and not row.get("IMDb"):
                empty.setdefault(tt, []).append(row)
    filled = 0
    try:
        opener = gzip.open if path.endswith(".gz") else open
        with opener(path, "rt", encoding="utf-8") as handle:
            if handle.readline().split("\t")[:2] != ["tconst", "averageRating"]:
                raise JournalError("%s is not IMDb's title.ratings file" % path)
            for line in handle:
                part = line.split("\t")
                for row in empty.get(part[0], []):
                    row["IMDb"] = part[1].strip()
                    filled += 1
    except (OSError, UnicodeDecodeError) as error:
        raise JournalError("cannot read %s: %s" % (path, error))
    return filled


def cmd_enrich(args, provider):
    state, tables = load_state(args.journal), load_tables(args.journal)

    def look_up(job):
        kind, row = job
        info = state["titles"].get(row_key(row), {})
        found = None
        if info.get("id") is not None:
            found = (info.get("kind", kind), info["id"])
        elif info.get("imdb"):
            found = provider.find_imdb(info["imdb"])
        if not found:   # by name: the name must match exactly, and the year when the row has one
            exact = []
            for ident in provider.search(kind, row.get("Title", ""), row.get("Year", ""))[:5]:
                d = provider.details(kind, ident)
                if d and normalise(row.get("Title")) in {normalise(t) for t in d["titles"]}:
                    exact.append((kind, ident))
            # without a year, two titles of the same name cannot be told apart
            if exact and (row.get("Year") or len(exact) == 1):
                found = exact[0]
        return row, found, provider.details(*found) if found else None

    def wanted(row):
        info = state["titles"].get(row_key(row), {})
        return not info.get("poster") or not row.get("Local title") or not info.get("extras")

    mapping = read_collections(args.collections)
    jobs = [(kind, row) for kind, table in tables.items() for row in table.rows if wanted(row)]
    missing, local_added, genres_added, collections_added = [], 0, 0, 0
    with ThreadPoolExecutor(6) as pool:
        for row, found, d in pool.map(look_up, jobs):
            if not d:
                missing.append(row.get("Title", ""))
                continue
            if not row.get("Year") and d.get("year"):
                old = state["titles"].pop(row_key(row), None)
                row["Year"] = d["year"]
                if old is not None:
                    state["titles"][row_key(row)] = old
            info = state["titles"].setdefault(row_key(row), {})
            info.update(kind=found[0], id=found[1], poster=d["poster"], imdb=info.get("imdb") or d["imdb_id"],
                        extras=True, collection=cell(d.get("collection", "")))
            # only empty cells are filled: a genre from your IMDb export or a collection you typed stays
            if not row.get("Genre") and d.get("genres"):
                row["Genre"] = genre_text(d["genres"])
                genres_added += 1
            if not row.get("Collection") and d.get("collection"):
                row["Collection"] = cell(d["collection"])
                collections_added += 1
            local = d["local_title"]
            if not row.get("Local title") and local and normalise(local) != normalise(row.get("Title")):
                row["Local title"] = cell(local)
                local_added += 1
    from_file = apply_collections(tables, state, mapping)
    rated = fill_ratings(args.ratings, tables, state) if args.ratings else 0
    used(state, provider)
    save(args.journal, tables, state)
    print("checked: %d | local titles added: %d | genres added: %d | collections added: %d | not found: %d"
          % (len(jobs), local_added, genres_added, collections_added, len(missing)))
    if args.ratings:
        print("IMDb ratings added: %d" % rated)
    if mapping:
        print("collections file: %d row(s) set" % from_file)
    for title in sorted(missing):
        print("  " + title)
    return 0


def cmd_html(args, provider):
    state, tables = load_state(args.journal), load_tables(args.journal)
    path = os.path.join(args.journal, "journal.html")
    if args.title:   # remembered, so a weekly rebuild keeps the name
        state["title"] = args.title
        save_state(args.journal, state)
    write_file(path, page.render(tables, state, state.get("title") or "Watch Journal"))
    print("written: %s | %d film(s), %d series" % (path.replace(os.sep, "/"), len(tables["film"].rows),
                                                  len(tables["series"].rows)))
    return 0


COMMANDS = {"netflix": cmd_netflix, "approve": cmd_approve, "imdb": cmd_imdb, "add": cmd_add,
            "unfinished": cmd_unfinished, "enrich": cmd_enrich, "html": cmd_html}
NEEDS_PROVIDER = {"netflix", "enrich"}


def build_parser():
    parser = argparse.ArgumentParser(prog="watch_journal.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in COMMANDS:
        p = sub.add_parser(name)
        p.add_argument("--journal", required=True, help="folder for your tables (created if missing)")
        if name in ("netflix", "imdb"):
            p.add_argument("export", help="CSV export")
        if name == "add":
            p.add_argument("title_name", metavar="title", help="the title you watched")
            p.add_argument("--year", default="", help="release year, when two titles share a name")
            p.add_argument("--series", action="store_true", help="a series, not a film")
            p.add_argument("--rating", type=int, help="your rating, 1 to 10")
            p.add_argument("--date", help="watch date YYYY-MM-DD (default today)")
            p.add_argument("--platform", help="where you watched it, e.g. Cinema")
            p.add_argument("--note")
            p.add_argument("--no-date", action="store_true", help="watch date unknown, e.g. a \"Watch Again\" row")
        if name == "unfinished":
            p.add_argument("list", help="JSON list of titles you have not finished")
        if name == "netflix":
            p.add_argument("--hints", help="lines of: export name|original title|year|film or series")
            p.add_argument("--date-format", default="%m/%d/%y", help="date format of the export (default %%m/%%d/%%y)")
            p.add_argument("--season-word", action="append", default=[],
                           help="your language's word for season, part or episode (repeatable)")
        if name in NEEDS_PROVIDER:
            p.add_argument("--catalog", help="look titles up in this JSON file, not online")
            p.add_argument("--provider", default="tmdb", help="tmdb (default) or a .py file")
            p.add_argument("--language", default="en-US", help="TMDB language for local titles, e.g. tr-TR")
        if name == "enrich":
            p.add_argument("--collections", help="lines of: title or catalog collection|collection to write")
            p.add_argument("--ratings", help="IMDb's title.ratings.tsv.gz: fills empty IMDb cells")
        if name == "imdb":
            p.add_argument("--journal-start", help="ratings older than this mark a title as seen before")
            p.add_argument("--as-of", default=datetime.date.today().isoformat(), help="date of the export")
        if name == "html":
            p.add_argument("--title", help="whose journal it is; asked once and remembered")
    return parser


def main(argv):
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as stop:
        return 0 if stop.code == 0 else 2
    try:
        os.makedirs(args.journal, exist_ok=True)
        provider = None
        if args.command in NEEDS_PROVIDER:
            provider = providers.make(args.provider, args.catalog, args.language)
        return COMMANDS[args.command](args, provider)
    except (JournalError, OSError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
