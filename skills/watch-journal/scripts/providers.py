"""Where titles are looked up. A provider is any object with these four members:

  name
  search(kind, query, year="")  -> list of ids, best first          (kind: "film" or "series")
  details(kind, id)             -> dict or None, with the keys
                                   title, local_title, titles (every known name), year,
                                   poster (URL or ""), imdb_id, popularity
                                   and, if the provider knows them (both optional):
                                   genres (list of English genre names),
                                   collection (name of the film series the title belongs to, or "")
  find_imdb(imdb_id)            -> (kind, id) or None

CatalogProvider reads a JSON file (used for the examples and tests).
TMDBProvider asks themoviedb.org. A provider of your own is a .py file with make_provider().
"""
import importlib.util
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from journal import JournalError, normalise


class CatalogProvider:
    name = "catalog"

    def __init__(self, path):
        try:
            with open(path, encoding="utf-8-sig") as handle:
                entries = json.load(handle)["titles"]
            self.entries = {(e["kind"], e["id"]): e for e in entries}
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise JournalError("cannot read catalog %s: %s" % (path, error))

    def _names(self, entry):
        return [entry.get("title", ""), entry.get("local_title", "")] + entry.get("titles", [])

    def search(self, kind, query, year=""):
        wanted = normalise(query)
        hits = [e for (k, _), e in self.entries.items()
                if k == kind and wanted and any(wanted in normalise(n) for n in self._names(e))
                and (not year or str(e.get("year", "")) == year)]
        return [e["id"] for e in sorted(hits, key=lambda e: -e.get("popularity", 0))]

    def details(self, kind, ident):
        e = self.entries.get((kind, ident))
        if not e:
            return None
        return {"title": e.get("title", ""), "local_title": e.get("local_title", ""),
                "titles": [n for n in self._names(e) if n], "year": str(e.get("year", "")),
                "poster": e.get("poster", ""), "imdb_id": e.get("imdb_id", ""),
                "popularity": e.get("popularity", 0), "genres": list(e.get("genres", [])),
                "collection": e.get("collection", "")}

    def find_imdb(self, imdb_id):
        return next((key for key, e in self.entries.items() if e.get("imdb_id") == imdb_id), None)


def http_json(url):
    """GET a JSON document. The URL holds the API key, so it never appears in an error."""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=20) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise JournalError("TMDB answered with HTTP %d" % error.code)
            time.sleep(2 * (attempt + 1))
        except (urllib.error.URLError, OSError, ValueError):
            time.sleep(1 + attempt)
    raise JournalError("TMDB could not be reached")


# TMDB genre ids are fixed. They are written with IMDb's names, so both sources give the same words
# whatever --language is.
TMDB_GENRES = {
    28: ["Action"], 12: ["Adventure"], 16: ["Animation"], 35: ["Comedy"], 80: ["Crime"], 99: ["Documentary"],
    18: ["Drama"], 10751: ["Family"], 14: ["Fantasy"], 36: ["History"], 27: ["Horror"], 10402: ["Music"],
    9648: ["Mystery"], 10749: ["Romance"], 878: ["Sci-Fi"], 10770: ["TV Movie"], 53: ["Thriller"],
    10752: ["War"], 37: ["Western"], 10759: ["Action", "Adventure"], 10762: ["Kids"], 10763: ["News"],
    10764: ["Reality-TV"], 10765: ["Sci-Fi", "Fantasy"], 10766: ["Soap"], 10767: ["Talk-Show"],
    10768: ["War", "Politics"],
}


def tmdb_genres(items):
    out = []
    for g in items or []:
        for name in TMDB_GENRES.get(g.get("id"), [g.get("name")]):
            if name and name not in out:
                out.append(name)
    return out


class TMDBProvider:
    name = "tmdb"
    BASE = "https://api.themoviedb.org/3"
    IMAGE = "https://image.tmdb.org/t/p/w342"
    ENDPOINT = {"film": "movie", "series": "tv"}

    def __init__(self, key, language="en-US", fetch=http_json):
        if not key:
            raise JournalError("set the TMDB_API_KEY environment variable, or use --catalog")
        self.key, self.language, self.fetch = key.strip(), language, fetch

    def _get(self, path, **params):
        params["api_key"] = self.key
        return self.fetch(self.BASE + path + "?" + urllib.parse.urlencode(params)) or {}

    def search(self, kind, query, year=""):
        params = {"query": query, "language": self.language}
        if year:
            params["year" if kind == "film" else "first_air_date_year"] = year
        data = self._get("/search/" + self.ENDPOINT[kind], **params)
        return [item["id"] for item in data.get("results", [])]

    def details(self, kind, ident):
        d = self._get("/%s/%s" % (self.ENDPOINT[kind], ident), language=self.language,
                      append_to_response="translations,alternative_titles,external_ids")
        if not d.get("id"):
            return None
        titles = [d.get(k) for k in ("title", "name", "original_title", "original_name")]
        english = ""
        for t in d.get("translations", {}).get("translations", []):
            name = t.get("data", {}).get("title") or t.get("data", {}).get("name")
            if name:
                titles.append(name)
                if t.get("iso_639_1") == "en" and (t.get("iso_3166_1") == "US" or not english):
                    english = name
        other = d.get("alternative_titles", {})
        titles += [t.get("title") for t in other.get("titles", []) + other.get("results", [])]
        local = d.get("title") or d.get("name") or ""
        if not english:
            original = d.get("original_title") or d.get("original_name")
            english = original if d.get("original_language") == "en" else local
        poster = d.get("poster_path")
        return {"title": english, "local_title": local, "titles": [t for t in titles if t],
                "year": (d.get("release_date") or d.get("first_air_date") or "")[:4],
                "poster": self.IMAGE + poster if poster else "",
                "imdb_id": d.get("external_ids", {}).get("imdb_id") or d.get("imdb_id") or "",
                "popularity": d.get("popularity", 0), "genres": tmdb_genres(d.get("genres")),
                "collection": (d.get("belongs_to_collection") or {}).get("name") or ""}

    def find_imdb(self, imdb_id):
        data = self._get("/find/" + urllib.parse.quote(imdb_id), external_source="imdb_id")
        for field, kind in (("movie_results", "film"), ("tv_results", "series")):
            if data.get(field):
                return kind, data[field][0]["id"]
        return None


def make(name, catalog=None, language="en-US"):
    if catalog:
        return CatalogProvider(catalog)
    if name == "tmdb":
        return TMDBProvider(os.environ.get("TMDB_API_KEY"), language)
    if name.endswith(".py") and os.path.isfile(name):
        spec = importlib.util.spec_from_file_location("custom_provider", name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.make_provider()
    raise JournalError("unknown provider: %s (use tmdb, a .py file, or --catalog FILE)" % name)
