#!/usr/bin/env python3
"""A private watch journal in Markdown, built from your own exports.

  python watch_journal.py netflix EXPORT.csv --journal DIR [--hints FILE]
  python watch_journal.py approve --journal DIR
  python watch_journal.py imdb EXPORT.csv --journal DIR [--journal-start YYYY-MM-DD]
  python watch_journal.py unfinished LIST.json --journal DIR
  python watch_journal.py enrich --journal DIR
  python watch_journal.py html --journal DIR [--title TEXT]

Lookups use TMDB (TMDB_API_KEY), a local --catalog FILE, or your own --provider FILE.py.

Exit codes: 0 done, 1 done but titles are waiting for your check, 2 input error.
"""
import argparse
import csv
import datetime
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
from journal import (KINDS, JournalError, cell, load_state, load_tables, normalise,   # noqa: E402
                     row_key, save_state, write_file)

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
    needed = {"Const", "Title", "Title Type", "Year", "Your Rating", "IMDb Rating", "Created"}
    if not entries or needed - set(entries[0]):
        raise JournalError("%s needs the columns %s" % (args.export, ", ".join(sorted(needed))))
    state, tables = load_state(args.journal), load_tables(args.journal)
    existing = {}
    for table in tables.values():
        for row in table.rows:
            existing[(normalise(row.get("Title")), row.get("Year", ""))] = row
    fresh = {kind: [] for kind in KINDS}
    matched = added = skipped = 0
    for r in entries:
        type_name = r["Title Type"].strip().lower()
        if type_name in ("tv episode", "tvepisode"):
            skipped += 1
            continue
        kind = "series" if type_name in IMDB_SERIES else "film"
        rating = r["Your Rating"]
        score = "%s (export %s)" % (r["IMDb Rating"], args.as_of) if r["IMDb Rating"] else ""
        key = (normalise(r["Title"]), r["Year"])
        row = existing.get(key)
        if row is None:
            # watch date, local title and platform stay empty: the export does not know them
            row = {"Title": cell(r["Title"]), "Year": r["Year"], "My rating": rating, "IMDb": score,
                   "Watchlist": "yes", "Added": r["Created"]}
            fresh[kind].append(row)
            existing[key] = row
            added += 1
        else:
            matched += 1
            row["Added"] = r["Created"]
            row["My rating"] = row.get("My rating") or rating
            row["IMDb"] = row.get("IMDb") or score
            row["Watchlist"] = "yes"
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
            for ident in provider.search(kind, row.get("Title", ""), row.get("Year", ""))[:5]:
                d = provider.details(kind, ident)
                if d and normalise(row.get("Title")) in {normalise(t) for t in d["titles"]}:
                    found = (kind, ident)
                    break
        return row, found, provider.details(*found) if found else None

    jobs = [(kind, row) for kind, table in tables.items() for row in table.rows
            if not state["titles"].get(row_key(row), {}).get("poster") or not row.get("Local title")]
    missing, local_added = [], 0
    with ThreadPoolExecutor(6) as pool:
        for row, found, d in pool.map(look_up, jobs):
            if not d:
                missing.append(row.get("Title", ""))
                continue
            info = state["titles"].setdefault(row_key(row), {})
            info.update(kind=found[0], id=found[1], poster=d["poster"], imdb=info.get("imdb") or d["imdb_id"])
            local = d["local_title"]
            if not row.get("Local title") and local and normalise(local) != normalise(row.get("Title")):
                row["Local title"] = cell(local)
                local_added += 1
    used(state, provider)
    save(args.journal, tables, state)
    print("checked: %d | local titles added: %d | not found: %d" % (len(jobs), local_added, len(missing)))
    for title in sorted(missing):
        print("  " + title)
    return 0


def cmd_html(args, provider):
    state, tables = load_state(args.journal), load_tables(args.journal)
    path = os.path.join(args.journal, "journal.html")
    write_file(path, page.render(tables, state, args.title))
    print("written: %s | %d film(s), %d series" % (path.replace(os.sep, "/"), len(tables["film"].rows),
                                                  len(tables["series"].rows)))
    return 0


COMMANDS = {"netflix": cmd_netflix, "approve": cmd_approve, "imdb": cmd_imdb,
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
        if name == "imdb":
            p.add_argument("--journal-start", help="ratings older than this mark a title as seen before")
            p.add_argument("--as-of", default=datetime.date.today().isoformat(), help="date of the export")
        if name == "html":
            p.add_argument("--title", default="Watch Journal")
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
