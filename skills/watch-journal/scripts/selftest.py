#!/usr/bin/env python3
"""Selftest. Uses invented titles and a stand-in for TMDB; no network access.

Run: python -I -X utf8 scripts/selftest.py      Exit 0 = all cases passed.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import urllib.parse

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import netflix          # noqa: E402
import page             # noqa: E402
import providers        # noqa: E402
import watch_journal    # noqa: E402
from journal import JournalError, Table, genre_text, load_state, load_tables, normalise   # noqa: E402

CASES = []


def case(name, ok):
    CASES.append((name, bool(ok)))


def fails(function):
    try:
        function()
    except JournalError:
        return True
    return False


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = watch_journal.main(argv)
    return code, out.getvalue() + err.getvalue()


def rows(journal, kind):
    return {r["Title"] + " " + r["Year"]: r for r in load_tables(journal)[kind].rows}


# title comparison
case("case, accents and punctuation are ignored", normalise("Am\u00e9lie: Part 2!") == normalise("amelie part 2"))
case("a leading 'The' is ignored", normalise("The Orchard") == normalise("Orchard"))
case("a word starting with 'The' is kept", normalise("Theory") == "theory")
case("Turkish capital I with dot matches i", normalise("\u0130ki") == normalise("iki"))
case("genres become one cell without duplicates", genre_text("Drama,  Comedy, drama") == "Drama, Comedy"
     and genre_text(["Sci-Fi", "Fantasy"]) == "Sci-Fi, Fantasy" and genre_text("") == "")

# grouping
pattern = netflix.season_pattern()
grouped = netflix.group([("Harbor Nine: Season 2: Tide", "2026-03-09"), ("Harbor Nine: Season 1: Arrival", "2026-02-20"),
                         ("Kite: Limited Series: One", "2026-01-01"), ("A Film: A Subtitle", "2026-01-02"),
                         ("Show: Book Two: Fire", "2026-01-03")], {}, pattern)
case("episodes become one series", grouped["Harbor Nine"] == {"guess": "series", "first": "2026-02-20",
                                                            "last": "2026-03-09", "count": 2})
case("limited series is recognised", grouped["Kite"]["guess"] == "series")
case("a film with one colon stays a film", grouped["A Film: A Subtitle"]["guess"] == "film")
case("three colon parts count as a series", grouped["Show"]["guess"] == "series")
case("season words are a parameter",
     "Dizi" in netflix.group([("Dizi: 2. Sezon: Deniz", "2026-01-01")], {}, netflix.season_pattern(["Sezon"]))
     and netflix.group([("Dizi: 2. Sezon", "2026-01-01")], {}, netflix.season_pattern(["Sezon"]))["Dizi"]["guess"] == "series"
     and netflix.group([("Dizi: 2. Sezon", "2026-01-01")], {}, pattern)["Dizi: 2. Sezon"]["guess"] == "film")

with tempfile.TemporaryDirectory() as tmp:
    catalog = os.path.join(tmp, "catalog.json")
    write(catalog, json.dumps({"titles": [
        {"id": 1, "kind": "film", "title": "Blue Kettle", "year": "2010", "popularity": 9},
        {"id": 2, "kind": "film", "title": "Blue Kettle", "year": "2020", "popularity": 1,
         "genres": ["Thriller"], "collection": "Kettle Collection"},
        {"id": 3, "kind": "series", "title": "Ferry", "titles": ["Vapur"], "year": "2015", "genres": ["Drama"],
         "poster": "https://example.org/ferry.jpg"}]}))
    lookup = providers.CatalogProvider(catalog)

    def judge(name, original, year, kind="film"):
        hint = {"original": original, "year": year, "kind": kind} if original else None
        status, match = netflix.verify(name, {"guess": "film"}, hint, lookup)
        return status, match["id"] if match else None

    case("name, original and year agree: verified", judge("Blue Kettle", "Blue Kettle", "2020") == ("verified", 2))
    case("year off by one is accepted for a film", judge("Blue Kettle", "Blue Kettle", "2021") == ("verified", 2))
    case("year off by two is not, for a film", judge("Blue Kettle", "Blue Kettle", "2022")[0] == "review")
    case("series allow two years", judge("Vapur", "Ferry", "2017", "series") == ("verified", 3))
    case("series do not allow three", judge("Vapur", "Ferry", "2018", "series")[0] == "review")
    case("no hint means review, never verified", judge("Blue Kettle", "", "") == ("review", 1))
    case("an original title the entry does not have means review",
         judge("Blue Kettle", "Red Kettle", "2020")[0] == "review")
    case("nothing found", judge("Unknown Thing", "Unknown Thing", "2001") == ("review", None))

    # the whole flow
    journal = os.path.join(tmp, "journal")
    export, hints = os.path.join(tmp, "n.csv"), os.path.join(tmp, "h.txt")
    write(export, '"Title","Date"\n"Blue Kettle","2/1/26"\n"Blue Kettle","1/1/26"\n"Vapur: Season 1: A","3/1/26"\n'
                  '"Unknown Thing","1/5/26"\n"Skip Me","1/6/26"\n')
    write(hints, "Blue Kettle|Blue Kettle|2020|film\nVapur|Ferry|2015|series\nbroken line\n")
    base = ["netflix", export, "--journal", journal, "--catalog", catalog, "--hints", hints]
    code, out = run(base)
    films, series = rows(journal, "film"), rows(journal, "series")
    case("verified titles reach the tables", "Blue Kettle 2020" in films and "Ferry 2015" in series)
    case("unconfirmed titles do not", len(films) == 1 and len(series) == 1 and code == 1)
    case("local title is kept", series["Ferry 2015"]["Local title"] == "Vapur")
    case("repeat views are recorded", films["Blue Kettle 2020"]["Rewatched"] == "Netflix: 2 record(s), 2026-01-01 / 2026-02-01")
    review = os.path.join(journal, "Review.md")
    case("review file lists the rest", "Unknown Thing" in read(review) and "Skip Me" in read(review))
    case("hint request lists names without a hint", "Unknown Thing" in read(os.path.join(journal, "hints_needed.txt")))
    before = read(os.path.join(journal, "Films.md")) + read(os.path.join(journal, "Series.md"))
    code, out = run(base)
    case("a second run changes nothing", before == read(os.path.join(journal, "Films.md")) + read(os.path.join(journal, "Series.md"))
         and "tables: 0 added, 0 updated" in out and "looked up: 0" in out)

    text = read(review).replace("|  | Unknown Thing |", "| x | Unknown Thing |").replace("|  | Skip Me |", "| - | Skip Me |")
    write(review, text)
    code, out = run(["approve", "--journal", journal])
    case("x adds the title, without inventing a year", "Unknown Thing " in rows(journal, "film") and code == 0)
    case("- leaves it out for good",
         "Skip Me" not in read(os.path.join(journal, "Films.md")) and load_state(journal)["netflix"]["Skip Me"]["status"] == "dropped")

    table = read(os.path.join(journal, "Films.md")).replace("| Note |\n", "| Note | Mood |\n", 1)
    lines = table.split("\n")
    lines = [l + " calm |" if l.startswith("| 2026") else l for l in lines]
    lines = [l + "---|" if l.startswith("|---") else l for l in lines]
    write(os.path.join(journal, "Films.md"), "\n".join(lines))
    write(export, '"Title","Date"\n"Blue Kettle","4/1/26"\n')
    run(base)
    films = rows(journal, "film")
    case("a later export moves the date, a partial one keeps the history",
         films["Blue Kettle 2020"]["Date"] == "2026-04-01"
         and "2026-01-01 / 2026-04-01" in films["Blue Kettle 2020"]["Rewatched"])
    case("a column you added stays", films["Blue Kettle 2020"]["Mood"] == "calm")
    case("the previous table is kept as .bak", os.path.exists(os.path.join(journal, "Films.md.bak")))

    # IMDb export
    imdb = os.path.join(tmp, "i.csv")
    write(imdb, "Const,Created,Title,Title Type,IMDb Rating,Year,Genres,Your Rating,Date Rated\n"
                'tt1,2026-03-20,Blue Kettle,Movie,7.0,2020,"Comedy, Drama",8,2020-05-05\n'
                "tt2,2026-02-02,Lantern,TV Series,8.0,2001,Crime,,\n"
                "tt3,2026-02-02,Pilot,TV Episode,8.0,2001,,,\n")
    command = ["imdb", imdb, "--journal", journal, "--journal-start", "2026-01-01", "--as-of", "2026-03-21"]
    code, out = run(command)
    films, series = rows(journal, "film"), rows(journal, "series")
    case("IMDb fills only what is empty", films["Blue Kettle 2020"]["My rating"] == "8"
         and films["Blue Kettle 2020"]["IMDb"] == "7.0 (export 2026-03-21)")
    case("an old rating marks it as seen before", "2020-05-05" in films["Blue Kettle 2020"]["Rewatched"]
         or films["Blue Kettle 2020"]["Rewatched"].startswith("Netflix:"))
    case("new IMDb rows get no watch date and no platform",
         series["Lantern 2001"].get("Date", "") == "" and series["Lantern 2001"].get("Platform", "") == "")
    case("episodes are skipped", "episodes skipped: 1" in out)
    case("IMDb genres fill the Genre column", films["Blue Kettle 2020"]["Genre"] == "Comedy, Drama"
         and series["Lantern 2001"]["Genre"] == "Crime")
    case("a second IMDb import adds nothing", "added: 0" in run(command)[1])

    # unfinished
    listing = os.path.join(tmp, "u.json")
    write(listing, json.dumps({"Netflix": [{"name": "Vapur", "info": "2 h left"}, {"name": "New One"}]}))
    run(["unfinished", listing, "--journal", journal])
    case("unfinished title is noted by its local name",
         "Unfinished (Netflix, 2 h left)" in rows(journal, "series")["Ferry 2015"]["Note"])
    case("unknown unfinished title gets a row", "New One " in rows(journal, "film"))
    write(listing, json.dumps({"Netflix": []}))
    run(["unfinished", listing, "--journal", journal])
    case("the note goes away when the title leaves the list", rows(journal, "series")["Ferry 2015"]["Note"] == "")

    # enrich and html
    code, out = run(["enrich", "--journal", journal, "--catalog", catalog])
    case("enrich reports what it cannot find", code == 0 and "Lantern" in out)
    films, series = rows(journal, "film"), rows(journal, "series")
    case("enrich fills an empty genre, an IMDb genre stays",
         series["Ferry 2015"]["Genre"] == "Drama" and films["Blue Kettle 2020"]["Genre"] == "Comedy, Drama")
    case("enrich fills the collection from the catalog", films["Blue Kettle 2020"]["Collection"] == "Kettle Collection")
    again = run(["enrich", "--journal", journal, "--catalog", catalog])[1]
    case("a title with poster, local title, genre and collection is not looked up again",
         load_state(journal)["titles"]["Ferry|2015"].get("extras") and "checked: 5 |" in out and "checked: 4 |" in again)
    groups = os.path.join(tmp, "collections.txt")
    write(groups, "# my series\nKettle Collection|Kitchen Saga\nVapur|Kitchen Saga\nno bar here\n")
    code, out = run(["enrich", "--journal", journal, "--catalog", catalog, "--collections", groups])
    films, series = rows(journal, "film"), rows(journal, "series")
    case("a collections file joins a catalog collection and a series under one name",
         films["Blue Kettle 2020"]["Collection"] == "Kitchen Saga" and series["Ferry 2015"]["Collection"] == "Kitchen Saga"
         and "collections file: 2 row(s) set" in out)
    case("the collections file is applied only once",
         "collections file: 0 row(s) set" in run(["enrich", "--journal", journal, "--catalog", catalog,
                                                  "--collections", groups])[1])
    shown = page.records(load_tables(journal), load_state(journal))
    built = page.render(load_tables(journal), load_state(journal))
    case("genres are buttons, with no separate genre box", 'id="chips"' in built and 'id="genre"' not in built)
    case("the main search also looks in collection names", "[r.title,r.local,r.collection," in built)
    case("the page gets genres and collections", any(r["genres"] == ["Comedy", "Drama"]
                                                     and r["collection"] == "Kitchen Saga" for r in shown))
    code, out = run(["html", "--journal", journal, "--title", "My <films>"])
    built = read(os.path.join(journal, "journal.html"))
    case("html is written with an escaped title", code == 0 and "My &lt;films&gt;" in built and "Blue Kettle" in built)
    case("no TMDB footer when TMDB was not used", page.ATTRIBUTION not in built)
    state = load_state(journal)
    state["sources"].append("tmdb")
    case("TMDB footer when TMDB was used", page.ATTRIBUTION in page.render(load_tables(journal), state))
    evil = load_tables(journal)
    evil["film"].rows[0]["Note"] = "</script><script>x()</script>"
    case("a note cannot close the script tag", page.render(evil, state).count("</script>") == 1)

    # errors
    write(export, "Name,Day\nA,1\n")
    case("wrong columns exit 2", run(base)[0] == 2)
    write(export, '"Title","Date"\n"A","2026-01-01"\n')
    case("wrong date format exits 2", run(base)[0] == 2)
    case("--date-format reads it", run(base + ["--date-format", "%Y-%m-%d"])[0] != 2)
    case("missing export exits 2", run(["netflix", os.path.join(tmp, "no.csv"), "--journal", journal,
                                        "--catalog", catalog])[0] == 2)
    write(os.path.join(journal, "Films.md"), "| Title | Year |\n|---|---|\n| only one |\n")
    case("a damaged table stops the run", fails(lambda: Table(journal, "film")))
    case("a missing API key is an error", fails(lambda: providers.TMDBProvider("")))
    case("a broken catalog is an error", fails(lambda: providers.CatalogProvider(export)))
    case("an unknown provider is an error", fails(lambda: providers.make("nope")))
    own = os.path.join(tmp, "own.py")
    write(own, "class P:\n    name = 'own'\ndef make_provider():\n    return P()\n")
    case("a provider of your own can be loaded", providers.make(own).name == "own")


# TMDB provider against a stand-in for the web service
def fake_fetch(url):
    parsed = urllib.parse.urlparse(url)
    params = dict(urllib.parse.parse_qsl(parsed.query))
    seen.append((parsed.path, params))
    if parsed.path.startswith("/3/search/"):
        return {"results": [{"id": 7}]}
    if parsed.path.startswith("/3/find/"):
        return {"movie_results": [], "tv_results": [{"id": 7}]}
    return {"id": 7, "name": "Vapur", "original_name": "Ferry", "original_language": "tr",
            "first_air_date": "2015-04-01", "poster_path": "/p.jpg", "popularity": 2,
            "translations": {"translations": [{"iso_639_1": "en", "iso_3166_1": "US", "data": {"name": "The Ferry"}}]},
            "alternative_titles": {"results": [{"title": "Ferryboat"}]}, "external_ids": {"imdb_id": "tt7"},
            "genres": [{"id": 10765, "name": "Bilim Kurgu & Fantazi"}, {"id": 1, "name": "Yeni"}],
            "belongs_to_collection": {"id": 9, "name": "Ferry Collection"}}


seen = []
tmdb = providers.TMDBProvider("test-key", "tr-TR", fetch=fake_fetch)
case("tmdb search uses the tv endpoint, the year and the language",
     tmdb.search("series", "Vapur", "2015") == [7] and seen[-1][0] == "/3/search/tv"
     and seen[-1][1]["first_air_date_year"] == "2015" and seen[-1][1]["language"] == "tr-TR")
d = tmdb.details("series", 7)
case("tmdb details give the English and the local title", d["title"] == "The Ferry" and d["local_title"] == "Vapur")
case("tmdb details collect every name", {"Vapur", "Ferry", "The Ferry", "Ferryboat"} <= set(d["titles"]))
case("tmdb year, poster and IMDb id", (d["year"], d["imdb_id"]) == ("2015", "tt7")
     and d["poster"] == "https://image.tmdb.org/t/p/w342/p.jpg")
case("tmdb genres get IMDb's English names, an unknown one keeps its own",
     d["genres"] == ["Sci-Fi", "Fantasy", "Yeni"] and d["collection"] == "Ferry Collection")
case("tmdb finds by IMDb id", tmdb.find_imdb("tt7") == ("series", 7))

tmp_ctx = tempfile.TemporaryDirectory
# the weekly flow: a sequel watched a week later joins the same collection with no manual step
with tmp_ctx() as tmp:
    catalog = os.path.join(tmp, "catalog.json")
    write(catalog, json.dumps({"titles": [
        {"id": 21, "kind": "film", "title": "Night Orchard", "year": "2001", "genres": ["Sci-Fi"],
         "collection": "Night Orchard Collection", "poster": "https://example.org/1.jpg"},
        {"id": 22, "kind": "film", "title": "Night Orchard Returns", "year": "2003", "genres": ["Sci-Fi", "Action"],
         "collection": "Night Orchard Collection", "poster": "https://example.org/2.jpg"},
        {"id": 23, "kind": "film", "title": "Lone Pier", "year": "2010", "genres": ["Drama"],
         "poster": "https://example.org/3.jpg"}]}))
    journal, export, hints = (os.path.join(tmp, n) for n in ("j", "n.csv", "h.txt"))
    write(hints, "Night Orchard|Night Orchard|2001|film\nNight Orchard Returns|Night Orchard Returns|2003|film\n"
                 "Lone Pier|Lone Pier|2010|film\n")
    week = ["netflix", export, "--journal", journal, "--catalog", catalog, "--hints", hints]
    write(export, '"Title","Date"\n"Night Orchard","3/1/26"\n"Lone Pier","3/2/26"\n')
    run(week)
    run(["enrich", "--journal", journal, "--catalog", catalog])
    write(export, '"Title","Date"\n"Night Orchard Returns","3/8/26"\n')
    run(week)
    code, out = run(["enrich", "--journal", journal, "--catalog", catalog])
    films = rows(journal, "film")
    case("weekly: the sequel gets its genre and joins the first film's collection",
         films["Night Orchard Returns 2003"]["Collection"] == films["Night Orchard 2001"]["Collection"]
         == "Night Orchard Collection" and films["Night Orchard Returns 2003"]["Genre"] == "Sci-Fi, Action")
    case("weekly: the titles already there stay as they were",
         films["Night Orchard 2001"]["Genre"] == "Sci-Fi" and films["Lone Pier 2010"]["Collection"] == ""
         and films["Lone Pier 2010"]["Genre"] == "Drama" and code == 0)
    groups = os.path.join(tmp, "c.txt")
    write(groups, "Night Orchard Collection|Night Orchard\n")
    run(["enrich", "--journal", journal, "--catalog", catalog, "--collections", groups])
    write(export, '"Title","Date"\n"Night Orchard Returns","3/15/26"\n"Lone Pier","3/16/26"\n')
    run(week)
    run(["enrich", "--journal", journal, "--catalog", catalog, "--collections", groups])
    films = rows(journal, "film")
    case("weekly: a renamed collection keeps its name on later runs",
         films["Night Orchard 2001"]["Collection"] == films["Night Orchard Returns 2003"]["Collection"] == "Night Orchard"
         and films["Night Orchard Returns 2003"]["Date"] == "2026-03-15")

    scores = os.path.join(tmp, "title.ratings.tsv")
    with open(os.path.join(journal, "state.json"), encoding="utf-8") as handle:
        saved = json.load(handle)
    for n, info in enumerate(saved["titles"].values()):   # this catalog has no IMDb ids: add some
        info["imdb"] = "tt999%04d" % n
    write(os.path.join(journal, "state.json"), json.dumps(saved))
    ids = saved["titles"]
    write(scores, "tconst\taverageRating\tnumVotes\n" + "".join("%s\t6.5\t10\n" % v["imdb"] for v in ids.values()))
    code, out = run(["enrich", "--journal", journal, "--catalog", catalog, "--ratings", scores])
    films = rows(journal, "film")
    case("ratings file fills empty IMDb cells by id", code == 0 and bool(ids)
         and "IMDb ratings added" in out and any(f["IMDb"] == "6.5" for f in films.values()))
    write(scores, "tconst\taverageRating\tnumVotes\n" + "".join("%s\t1.0\t10\n" % v["imdb"] for v in ids.values()))
    run(["enrich", "--journal", journal, "--catalog", catalog, "--ratings", scores])
    case("ratings file leaves filled cells alone", not any(f["IMDb"] == "1.0" for f in rows(journal, "film").values()))

    code, out = run(["add", "Cinema Night", "--journal", journal, "--year", "2024", "--rating", "8", "--platform", "Cinema"])
    films = rows(journal, "film")
    case("add: a title told by hand is written with its rating",
         code == 0 and films["Cinema Night 2024"]["My rating"] == "8" and films["Cinema Night 2024"]["Platform"] == "Cinema")
    code, out = run(["add", "cinema night", "--journal", journal, "--rating", "9", "--date", "2030-01-02"])
    films = rows(journal, "film")
    case("add: the same title again updates its row", code == 0 and "updated" in out
         and films["Cinema Night 2024"]["My rating"] == "9" and "2030-01-02" in films["Cinema Night 2024"]["Rewatched"])
    case("add: a rating outside 1 to 10 is refused",
         run(["add", "Other", "--journal", journal, "--rating", "11"])[0] == 2)
    rated = os.path.join(tmp, "ratings.csv")
    write(rated, "Const,Your Rating,Date Rated,Title,Title Type,IMDb Rating,Year\n"
                 "tt9999777,7,2026-01-05,Rated Only,Movie,6.1,2020\n")
    code, out = run(["imdb", rated, "--journal", journal])
    case("imdb: a ratings export is accepted", code == 0 and rows(journal, "film")["Rated Only 2020"]["My rating"] == "7")

    write(rated, "Const,Your Rating,Date Rated,Title,Title Type,IMDb Rating,Year\n"
                 "tt9999777,7,2026-01-05,Rated Only Renamed,Movie,6.1,2020\n")
    before = len(rows(journal, "film"))
    code, out = run(["imdb", rated, "--journal", journal])
    case("imdb: the same id under another name is not added twice", code == 0 and len(rows(journal, "film")) == before)

    case("imdb: a ratings export does not mark the watchlist",
         rows(journal, "film")["Rated Only 2020"]["Watchlist"] == "no" and not rows(journal, "film")["Rated Only 2020"]["Added"])
    run(["add", "Long Series", "--journal", journal, "--series", "--no-date"])
    code, out = run(["add", "Long Series", "--journal", journal, "--rating", "8"])
    case("add: a series named without --series updates the series", "updated: Long Series (series)" in out)

    def one(journal_dir, name):
        return [k for kind in ("film", "series") for k in rows(journal_dir, kind) if k.startswith(name + " ")]

    examples_dir = os.path.join(HERE, "..", "examples")
    for label, extra in (("film", []), ("series added as a film", [])):
        name = "The Copper Lighthouse" if label == "film" else "Salt and Ledger"
        loose = os.path.join(tmp, "loose " + label)
        run(["add", name, "--journal", loose] + extra)
        run(["imdb", os.path.join(examples_dir, "imdb.csv"), "--journal", loose])
        case("add without a year, then imdb: one row (%s)" % label, len(one(loose, name)) == 1)
    loose = os.path.join(tmp, "loose netflix")
    run(["add", "The Copper Lighthouse", "--journal", loose])
    run(["netflix", os.path.join(examples_dir, "netflix.csv"), "--journal", loose,
         "--catalog", os.path.join(examples_dir, "catalog.json"), "--hints", os.path.join(examples_dir, "hints.txt")])
    case("add without a year, then netflix: one row", len(one(loose, "The Copper Lighthouse")) == 1)
    run(["add", "The Copper Lighthouse", "--journal", loose, "--date", "2030-05-01"])
    case("add: a new date is kept beside an older rewatch note",
         "again on 2030-05-01" in rows(loose, "film")["The Copper Lighthouse 2019"]["Rewatched"])

    run(["html", "--journal", journal, "--title", "Ann and Ben"])
    run(["html", "--journal", journal])
    with open(os.path.join(journal, "journal.html"), encoding="utf-8") as handle:
        case("html: the journal name is remembered", "Ann and Ben" in handle.read())

    code, out = run(["add", "Seen Before", "--journal", journal, "--no-date", "--platform", "Disney+"])
    case("add --no-date leaves the watch date empty", code == 0 and rows(journal, "film")["Seen Before "]["Date"] == "")

# the shipped examples
with tempfile.TemporaryDirectory() as tmp:
    examples = os.path.join(HERE, "..", "examples")
    code, out = run(["netflix", os.path.join(examples, "netflix.csv"), "--journal", tmp,
                     "--catalog", os.path.join(examples, "catalog.json"), "--hints", os.path.join(examples, "hints.txt")])
    case("examples: 4 added, 2 waiting", code == 1 and "4 added" in out and "waiting for your check: 2" in out)
    case("examples: the right one of two films with one name", "Glass Meridian 2021" in rows(tmp, "film"))

passed = sum(ok for _, ok in CASES)
for name, ok in CASES:
    if not ok:
        print("FAIL: " + name)
print("SELFTEST %s %d/%d" % ("OK" if passed == len(CASES) else "FAIL", passed, len(CASES)))
sys.exit(0 if passed == len(CASES) else 1)
