"""Netflix viewing history: grouping, two-sided verification, review file, table rows."""
import collections
import csv
import datetime
import os
import re
from concurrent.futures import ThreadPoolExecutor

from journal import KINDS, JournalError, adopt, cell, normalise, row_key, split_row, write_file

SEASON_WORDS = ["Season", "Series", "Part", "Episode", "Chapter", "Volume", "Book"]
SEASON_PHRASES = ["Limited Series", "Miniseries", "Mini Series"]
REVIEW_FILE = "Review.md"
HINT_FILE = "hints_needed.txt"
HINT_PROMPT = """Below are titles as they appear in a Netflix viewing history.
For each one give the original title, the first release year and the type.
Answer with one line per title and nothing else:
name in the list|original title|year|film or series
Write ? for the original title or the year if you are not sure. Do not guess.

"""


def season_pattern(extra_words=()):
    words = "|".join(re.escape(w) for w in SEASON_WORDS + list(extra_words))
    phrases = "|".join(re.escape(p) for p in SEASON_PHRASES + list(extra_words))
    return re.compile(r":\s*((?:\d+\.\s*)?(?:%s)\s+\d+\b|\d+\.\s*(?:%s)\b|(?:%s)(?=:|$))" % (words, words, phrases),
                      re.I)


def read_export(path, date_format="%m/%d/%y"):
    """[(title, ISO date)]"""
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
    except (OSError, UnicodeError, csv.Error) as error:
        raise JournalError("cannot read %s: %s" % (path, error))
    if not rows or "Title" not in rows[0] or "Date" not in rows[0]:
        raise JournalError("%s needs the columns Title and Date" % path)
    out = []
    for row in rows:
        try:
            day = datetime.datetime.strptime((row["Date"] or "").strip(), date_format).date()
        except ValueError:
            raise JournalError("date %r does not match %r (see --date-format)" % (row["Date"], date_format))
        out.append((row["Title"].strip(), day.isoformat()))
    return out


def group(rows, known, pattern):
    """Turn episode rows into one entry per film or series: {name: {guess, first, last, count}}."""
    series, single = collections.defaultdict(list), collections.defaultdict(list)
    for title, day in rows:
        marker = pattern.search(title)
        parts = title.split(": ")
        if title in known:
            single[title].append(day)
        elif marker:
            series[title[:marker.start()].strip()].append(day)
        elif len(parts) >= 3 or (parts[0] in known and known[parts[0]]["guess"] == "series"):
            series[parts[0]].append(day)
        else:
            single[title].append(day)
    for name in list(single):
        if name in series:
            series[name] += single.pop(name)
    out = {}
    for guess, table in (("series", series), ("film", single)):
        for name, days in table.items():
            if not re.search(r"\w", name):
                continue
            guess_now = known[name]["guess"] if name in known else guess
            out[name] = {"guess": guess_now, "first": min(days), "last": max(days), "count": len(days)}
    return out


def read_hints(path):
    """{export name: {original, year, kind}} from 'name|original|year|film or series' lines."""
    hints = {}
    if not path:
        return hints
    try:
        with open(path, encoding="utf-8-sig") as handle:
            lines = handle.read().splitlines()
    except (OSError, UnicodeError) as error:
        raise JournalError("cannot read %s: %s" % (path, error))
    for line in lines:
        parts = [p.strip() for p in line.rsplit("|", 3)]
        if len(parts) == 4 and parts[0] and parts[3].lower() in ("film", "series", "?"):
            hints[parts[0]] = {"original": parts[1], "year": parts[2], "kind": parts[3].lower()}
    return hints


def verify(name, entry, hint, provider):
    """Best catalog match. Verified only when BOTH the export name and the hinted original
    title are among that entry's names and the year is close (1 for films, 2 for series)."""
    original = hint["original"] if hint and hint["original"] != "?" else ""
    first = "series" if (hint and hint["kind"] == "series") or (
        (not hint or hint["kind"] != "film") and entry["guess"] == "series") else "film"
    queries = [q for q in (original, re.sub(r"\(.*?\)", "", name).strip()) if q]
    seen, best = set(), None
    for kind in (first, "film" if first == "series" else "series"):
        for query in queries:
            for ident in provider.search(kind, query)[:4]:
                if (kind, ident) in seen:
                    continue
                seen.add((kind, ident))
                d = provider.details(kind, ident)
                if not d:
                    continue
                names = {normalise(t) for t in d["titles"]}
                local_ok = normalise(name) in names
                original_ok = bool(original) and normalise(original) in names
                tolerance = 2 if kind == "series" else 1
                year_ok = bool(hint) and d["year"].isdigit() and hint["year"].isdigit() \
                    and abs(int(d["year"]) - int(hint["year"])) <= tolerance
                score = 100 * (local_ok and original_ok and year_ok) + 3 * local_ok + 2 * original_ok + year_ok
                candidate = {"score": score, "kind": kind, "id": ident, "title": d["title"], "year": d["year"],
                             "poster": d["poster"], "imdb_id": d["imdb_id"], "popularity": d["popularity"]}
                if best is None or (score, d["popularity"]) > (best["score"], best["popularity"]):
                    best = candidate
            if best and best["score"] >= 100:
                return "verified", best
    return "review", best if best and best["score"] > 0 else None


def update_state(state, grouped, hints, provider):
    """Merge a new export into the state. Returns the number of entries that were looked up."""
    known = state["netflix"]
    todo = []
    for name, seen in grouped.items():
        old = known.get(name)
        if old:   # an export may be partial, so dates only widen and the count never drops
            old.update(first=min(old["first"], seen["first"]), last=max(old["last"], seen["last"]),
                       count=max(old["count"], seen["count"]))
            if old["status"] == "review" and name in hints and hints[name] != old.get("hint"):
                todo.append(name)
        else:
            known[name] = dict(seen, status="review", hint=None, match=None)
            todo.append(name)

    def look_up(name):
        hint = hints.get(name)
        status, match = verify(name, known[name], hint, provider)
        return name, hint, status, match

    with ThreadPoolExecutor(6) as pool:
        for name, hint, status, match in pool.map(look_up, todo):
            known[name].update(hint=hint, status=status, match=match)
    return len(todo)


# ---- review file: the human gate ---------------------------------------

def apply_marks(folder, state):
    """Read Review.md: 'x' accepts a row, '-' drops it for good."""
    path = os.path.join(folder, REVIEW_FILE)
    approved = dropped = 0
    if not os.path.exists(path):
        return approved, dropped
    with open(path, encoding="utf-8-sig") as handle:
        lines = handle.read().splitlines()
    by_cell = {cell(name): name for name in state["netflix"]}
    for line in lines:
        if not line.startswith("|"):
            continue
        values = split_row(line)
        if len(values) < 2 or values[1] not in by_cell:
            continue
        entry = state["netflix"][by_cell[values[1]]]
        if entry["status"] != "review":
            continue
        if values[0].lower() == "x":
            entry["status"] = "approved"
            approved += 1
        elif values[0] == "-":
            entry["status"] = "dropped"
            dropped += 1
    return approved, dropped


def write_review(folder, state):
    waiting = sorted((n, e) for n, e in state["netflix"].items() if e["status"] == "review")
    lines = ["# Titles to check", "",
             "These could not be confirmed from two sides, so they are NOT in your tables.",
             "Put `x` in the first column to accept the closest entry (or, if there is none, the export name",
             "without a year). Put `-` to leave a title out for good. Then run `approve`.", "",
             "| OK | Export name | Last watched | Hint | Closest catalog entry |", "|---|---|---|---|---|"]
    for name, e in waiting:
        hint = "%s (%s)" % (e["hint"]["original"], e["hint"]["year"]) if e["hint"] else "none"
        match = e["match"]
        closest = "%s (%s, %s)" % (match["title"], match["year"], match["kind"]) if match else "not found"
        lines.append("|  | %s | %s | %s | %s |" % (cell(name), e["last"], cell(hint), cell(closest)))
    write_file(os.path.join(folder, REVIEW_FILE), "\n".join(lines) + "\n")
    need = [n for n, e in waiting if not e["hint"]]
    hint_path = os.path.join(folder, HINT_FILE)
    if need:
        write_file(hint_path, HINT_PROMPT + "\n".join(need) + "\n")
    elif os.path.exists(hint_path):
        os.remove(hint_path)
    return len(waiting)


# ---- table rows ---------------------------------------------------------

def fill_rows(state, tables):
    """Write verified and approved entries into the tables. Running it again changes nothing."""
    merged = {}
    for name, e in sorted(state["netflix"].items()):
        if e["status"] not in ("verified", "approved"):
            continue
        match = e["match"]
        kind = match["kind"] if match else e["guess"]
        key = (kind, match["id"] if match else "name:" + name)
        if key in merged:   # the same title under two names (for example two languages)
            m = merged[key]
            m.update(first=min(m["first"], e["first"]), last=max(m["last"], e["last"]),
                     count=m["count"] + e["count"])
        else:
            merged[key] = {"name": name, "kind": kind, "match": match,
                           "first": e["first"], "last": e["last"], "count": e["count"]}
    added = updated = 0
    for kind in KINDS:
        table = tables[kind]
        by_id, by_title, by_local = {}, {}, {}
        for row in table.rows:
            info = state["titles"].get(row_key(row), {})
            if info.get("id") is not None:
                by_id[info["id"]] = row
            by_title[(normalise(row.get("Title")), row.get("Year", ""))] = row
            if row.get("Local title"):
                by_local[normalise(row["Local title"])] = row
        new_rows = []
        for (k, ident), m in merged.items():
            if k != kind:
                continue
            match = m["match"]
            title = match["title"] if match else m["name"]
            year = match["year"] if match else ""
            row = by_id.get(ident) or by_title.get((normalise(title), year)) or by_local.get(normalise(m["name"]))
            adopted = row is None and adopt(tables, state, title, year)
            if adopted:
                row = adopted
                new_rows.append(row)
            is_new = row is None
            if is_new:
                row = {"Title": cell(title), "Year": year, "Watchlist": "no"}
                new_rows.append(row)
            before = dict(row)
            row["Date"] = max(row.get("Date", ""), m["last"])
            row["Platform"] = row.get("Platform") or "Netflix"
            if not row.get("Local title") and normalise(m["name"]) != normalise(title):
                row["Local title"] = cell(m["name"])
            note = "Netflix: %d record(s), %s / %s" % (m["count"], m["first"], m["last"])
            column = "Watched" if kind == "series" else "Rewatched"
            if (kind == "series" or m["count"] > 1) and (not row.get(column) or row[column].startswith("Netflix:")):
                row[column] = note
            if match:
                info = state["titles"].setdefault(row_key(row), {})
                info.update(id=match["id"], kind=kind, poster=match["poster"], imdb=match["imdb_id"])
            if is_new:
                added += 1
            elif row != before:
                updated += 1
        new_rows.sort(key=lambda r: (r["Date"], r["Title"]), reverse=True)
        table.rows = new_rows + table.rows
    return added, updated
