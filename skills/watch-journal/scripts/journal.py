"""Markdown tables, the state file and title matching. Standard library only."""
import json
import os
import re
import shutil
import unicodedata

COLUMNS = {
    "film": ["Date", "Title", "Local title", "Year", "Platform", "Collection", "Genre", "My rating", "IMDb",
             "Watchlist", "Added", "Rewatched", "Note"],
    "series": ["Date", "Title", "Local title", "Year", "Platform", "Collection", "Genre", "Watched", "My rating",
               "IMDb", "Watchlist", "Added", "Rewatched", "Note"],
}
FILES = {"film": "Films.md", "series": "Series.md"}
KINDS = ("film", "series")


class JournalError(Exception):
    """Bad input. The CLI turns it into exit code 2."""


def normalise(title):
    """Comparison form of a title: case, accents, punctuation and a leading 'The' do not matter."""
    s = re.sub(r"\((?:dub|dubbed|original|dubla|orijinal)[^)]*\)", "", title or "", flags=re.I)
    s = s.replace("İ", "i").replace("ı", "i").casefold()   # Turkish capital I with dot, dotless i
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"^\s*the\s+", "", s.replace("&", " and "))
    return re.sub(r"[\W_]+", "", s)


def cell(value):
    return str(value or "").replace("|", "/").replace("\n", " ").strip()


def genre_text(genres):
    """One cell from a list or a comma-separated text: 'Action, Sci-Fi'. Duplicates go, order stays."""
    if isinstance(genres, str):
        genres = genres.split(",")
    out = []
    for g in genres or []:
        g = cell(g)
        if g and g.casefold() not in [o.casefold() for o in out]:
            out.append(g)
    return ", ".join(out)


def row_key(row):
    return "%s|%s" % (cell(row.get("Title")), cell(row.get("Year")))


def adopt(tables, state, title, year):
    """A row you added without a year is the same title when an export names it with one.
    Takes it out of whichever table holds it, sets the year and returns it; None unless exactly one fits."""
    found = [(t, r) for t in tables.values() for r in t.rows
             if year and not r.get("Year") and normalise(title) in (normalise(r.get("Title")), normalise(r.get("Local title")) or None)]
    if len(found) != 1:
        return None
    table, row = found[0]
    table.rows.remove(row)
    old = state["titles"].pop(row_key(row), None)
    row["Year"] = year
    if old is not None:
        state["titles"][row_key(row)] = old
    return row


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def write_file(path, text):
    """Replace a file in one step and keep the previous version as .bak."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            if handle.read() == text:
                return
        shutil.copyfile(path, path + ".bak")
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(path + ".tmp", path)


class Table:
    """One journal file: the text before the table, the rows, the text after it."""

    def __init__(self, folder, kind):
        self.kind = kind
        self.path = os.path.join(folder, FILES[kind])
        self.columns = list(COLUMNS[kind])
        self.rows = []
        self.before = ["# %s watched" % ("Films" if kind == "film" else "Series"), ""]
        self.after = [""]
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8-sig") as handle:
            lines = handle.read().replace("\r\n", "\n").split("\n")
        table = [i for i, line in enumerate(lines) if line.startswith("|")]
        if len(table) < 2:
            raise JournalError("no table in %s" % self.path)
        first, last = table[0], table[-1]
        header = split_row(lines[first])
        for line in lines[first + 2:last + 1]:
            values = split_row(line)
            if len(values) != len(header):
                raise JournalError("%s: row has %d cells, header has %d: %s"
                                   % (self.path, len(values), len(header), line[:70]))
            self.rows.append(dict(zip(header, values)))
        self.columns = header + [c for c in self.columns if c not in header]   # your own columns stay
        self.before, self.after = lines[:first], lines[last + 1:]

    def save(self):
        out = list(self.before)
        out.append("| " + " | ".join(self.columns) + " |")
        out.append("|" + "---|" * len(self.columns))
        out += ["| " + " | ".join(cell(r.get(c)) for c in self.columns) + " |" for r in self.rows]
        out += self.after
        write_file(self.path, "\n".join(out))


def load_tables(folder):
    return {kind: Table(folder, kind) for kind in KINDS}


def load_state(folder):
    state = {"netflix": {}, "titles": {}, "sources": []}
    path = os.path.join(folder, "state.json")
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as handle:
                state.update(json.load(handle))
        except (OSError, ValueError) as error:
            raise JournalError("cannot read %s: %s" % (path, error))
    return state


def save_state(folder, state):
    write_file(os.path.join(folder, "state.json"), json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True))
