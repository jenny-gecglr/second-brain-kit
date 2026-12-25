"""All checks. Each rule is one function that returns a list of findings (strings).

Levels: error (something is broken), warn (should be fixed), info (worth a look).
"""
import collections
import datetime
import hashlib
import json
import os
import re

from vaultlib import CODE_EXT, MANIFEST_NAME, InputError, read_bytes

RULES = []          # (rule id, level, title, function)
NOT_CHECKED = {}    # rule id -> reason, filled while running


def rule(rule_id, level, title):
    def add(function):
        RULES.append((rule_id, level, title, function))
        return function
    return add


def skip(rule_id, reason):
    NOT_CHECKED[rule_id] = reason
    return []


def short_list(notes, limit=4):
    notes = sorted(notes)
    more = " (+%d)" % (len(notes) - limit) if len(notes) > limit else ""
    return ", ".join(notes[:limit]) + more


def looks_like_code(name):
    """Why a tag or a missing note name looks like a piece of code, or None."""
    n = name.lstrip("#")
    if re.fullmatch(r"[0-9A-Fa-f]{3,8}", n) and re.search(r"\d", n):
        return "hex colour"
    if re.fullmatch(r"[A-Za-z]{1,3}\d+(\.\d+)*", n):
        return "item or version number"
    ext = n.rsplit(".", 1)[-1].lower() if "." in n else ""
    if ext in CODE_EXT:
        return "code file (.%s)" % ext
    if re.search(r"[<>{}$=;()]|\\", n):
        return "template or code characters"
    if re.search(r"[a-z]+_[a-z]+", n) and " " not in n:
        return "code identifier (underscore)"
    return None


# ---- structure ---------------------------------------------------------

@rule("broken-link", "error", "Link to a note or file that does not exist")
def broken_link(vault):
    out = []
    for name, notes in sorted(vault.ghosts.items()):
        live = [n for n in notes if not vault.ignored(n)]
        if live:
            out.append("`%s` linked from %s" % (name, short_list(live)))
    return out


@rule("empty-file", "error", "Empty (0 byte) file")
def empty_file(vault):
    out = []
    for f in vault.files:
        try:
            size = os.path.getsize(os.path.join(vault.root, f))
        except OSError:
            continue
        if size == 0 and not f.endswith(".gitkeep") and not vault.ignored(f):
            out.append("`%s`" % f)
    return out


def hash_raw(vault):
    result = {}
    for f in vault.files:
        if vault.in_raw(f):
            data = read_bytes(vault.root, f)
            if data is not None:
                result[f] = [len(data), hashlib.sha256(data).hexdigest()]
    return result


def read_manifest(vault):
    path = os.path.join(vault.root, MANIFEST_NAME)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)["files"]
    except (OSError, ValueError, KeyError) as error:
        raise InputError("cannot read %s: %s" % (MANIFEST_NAME, error))


def raw_differences(vault):
    """(deleted, changed) compared with the snapshot, or None without a snapshot."""
    old = read_manifest(vault)
    if old is None:
        return None
    now = {}
    for f in old:
        data = read_bytes(vault.root, f)
        if data is not None:
            now[f] = [len(data), hashlib.sha256(data).hexdigest()]
    deleted = sorted(f for f in old if f not in now)
    changed = sorted(f for f in old if f in now and now[f] != old[f])
    return deleted, changed


@rule("raw-changed", "error", "Source file in the raw folder was changed")
def raw_changed(vault):
    difference = raw_differences(vault)
    if difference is None:
        return skip("raw-changed", "no snapshot yet (run the snapshot command)")
    return ["`%s`" % f for f in difference[1]]


@rule("raw-deleted", "error", "Source file in the raw folder was deleted")
def raw_deleted(vault):
    difference = raw_differences(vault)
    if difference is None:
        return skip("raw-deleted", "no snapshot yet (run the snapshot command)")
    return ["`%s`" % f for f in difference[0]]


@rule("canvas-target", "error", "Canvas card points to a missing file")
def canvas_target(vault):
    out = []
    everything = set(vault.files)
    for f in vault.files:
        if not f.lower().endswith(".canvas") or vault.ignored(f):
            continue
        data = read_bytes(vault.root, f) or b""
        try:
            nodes = json.loads(data.decode("utf-8-sig") or "{}").get("nodes", [])
        except (ValueError, AttributeError):
            out.append("`%s` is not a readable canvas file" % f)
            continue
        folder = os.path.dirname(f)
        for node in nodes:
            if node.get("type") == "file":
                target = node.get("file", "")
                if target not in everything and (folder + "/" + target) not in everything:
                    out.append("`%s` -> `%s`" % (f, target))
    return out


@rule("future-date", "error", "Date later than today in frontmatter or log")
def future_date(vault):
    today = datetime.date.today().isoformat()
    out = []
    for note in vault.content_notes():
        found = set(re.findall(r"(?m)^(?:updated|date|created):[ \t]*[\"']?(\d{4}-\d{2}-\d{2})",
                               vault.front[note]))
        if note == vault.config["log"]:
            found |= set(re.findall(r"(?m)^- (\d{4}-\d{2}-\d{2})\b", vault.body[note]))
        later = sorted(d for d in found if d > today)
        if later:
            out.append("`%s`: %s" % (note, ", ".join(later)))
    return out


@rule("log-format", "warn", "Log line does not start with '- YYYY-MM-DD'")
def log_format(vault):
    log = vault.config["log"]
    if log not in vault.text:
        return skip("log-format", "no log file at %s" % log)
    bad = []
    for line in vault.body[log].split("\n"):
        s = line.strip()
        if s and not s.startswith(("#", ">")) and not re.match(r"- \d{4}-\d{2}-\d{2}", s):
            bad.append("`%s`: %s" % (log, s[:60].replace("`", "'")))
    return bad


@rule("stray-root-file", "warn", "Unexpected file in the vault root")
def stray_root_file(vault):
    allowed = set(vault.config["root_allowed"])
    return ["`%s`" % f for f in vault.files if "/" not in f and f not in allowed and not vault.ignored(f)]


@rule("bom", "warn", "Note starts with a byte order mark")
def bom(vault):
    return ["`%s`" % n for n in vault.content_notes() if vault.raw_bytes[n].startswith(b"\xef\xbb\xbf")]


MOJIBAKE = re.compile(
    "Ã[\u0080-¿Œ-Ÿ–-™]|Â[ -¿]|â€|"
    "Ä[\u009f°±Ÿ]|Å[\u009e\u009fŸž]")


@rule("mojibake", "warn", "Broken character encoding (UTF-8 read with the wrong code page)")
def mojibake(vault):
    out = []
    for note in vault.content_notes():
        hits = MOJIBAKE.findall(vault.clean[note])
        if hits:
            out.append("`%s`: %d place(s)" % (note, len(hits)))
    return out


def index_pages(vault):
    """The index page, plus the pages with `type: index` that it links to, directly or through another part."""
    found, queue = set(), [vault.config["index"]]
    while queue:
        page = queue.pop()
        if page in found or page not in vault.text:
            continue
        found.add(page)
        queue += [n for n in vault.links_out[page]
                  if re.search(r"(?m)^type[:]\s*[\"']?index[\"']?\s*(#.*)?$", vault.front.get(n, ""))]
    return found


def wiki_pages(vault):
    special = {vault.config["index"], vault.config["log"]}
    return [n for n in vault.content_notes()
            if vault.inside(n, vault.config["wiki_dir"]) and n not in special]


@rule("missing-frontmatter", "warn", "Page has no frontmatter but its folder requires fields")
def missing_frontmatter(vault):
    folders = vault.config["required_fields"]
    special = {vault.config["index"], vault.config["log"]}
    return ["`%s`" % n for n in vault.content_notes()
            if n not in special and not vault.front[n] and any(vault.inside(n, f) for f in folders)]


@rule("missing-field", "warn", "Frontmatter field required for this folder is missing")
def missing_field(vault):
    special = {vault.config["index"], vault.config["log"]}
    out = []
    for note in vault.content_notes():
        if note in special or not vault.front[note]:
            continue
        needed = []
        for folder, fields in vault.config["required_fields"].items():
            if vault.inside(note, folder):
                needed += fields
        missing = [f for f in sorted(set(needed))
                   if not re.search(r"(?m)^%s:" % re.escape(f), vault.front[note])]
        if missing:
            out.append("`%s`: %s" % (note, ", ".join(missing)))
    return out


@rule("not-in-index", "info", "Wiki page is not linked from the index page or its parts")
def not_in_index(vault):
    index = vault.config["index"]
    if index not in vault.text:
        return skip("not-in-index", "no index page at %s" % index)
    listed = set().union(*(vault.links_out[page] for page in index_pages(vault)))
    return ["`%s`" % n for n in wiki_pages(vault) if n not in listed]


@rule("unverified", "info", "Page still carries the 'unverified' marker")
def unverified(vault):
    marker = vault.config["unverified_marker"]
    if not marker:
        return skip("unverified", "no marker set")
    counts = [(vault.clean[n].count(marker), n) for n in vault.content_notes()]
    return ["`%s`: %d" % (n, c) for c, n in sorted(counts, key=lambda x: (-x[0], x[1])) if c]


# ---- what the graph view shows -----------------------------------------

@rule("code-node", "warn", "Graph node that looks like code (tag or missing note)")
def code_node(vault):
    out = []
    for kind, table in (("tag", vault.tags), ("missing note", vault.ghosts)):
        for name, notes in sorted(table.items()):
            why = looks_like_code(name)
            live = [n for n in notes if not vault.ignored(n)]
            if why and live:
                out.append("`%s` (%s, %s) from %s" % (name, kind, why, short_list(live)))
    return out


@rule("near-empty", "warn", "Note with no real content")
def near_empty(vault):
    limit = vault.config["short_note_chars"]
    short_ok = index_pages(vault) | {vault.config["index"], vault.config["log"]}
    out = []
    for note in vault.content_notes():
        if not vault.text[note] or note in short_ok:
            continue      # empty files are reported by empty-file; index pages and log may be short
        body = vault.body[note]
        text = re.sub(r"\s+", " ", re.sub(r"(?m)^#+\s.*$", "", body)).strip()
        if not body.strip():
            why = "frontmatter only" if vault.front[note] else "blank"
        elif not text:
            why = "headings only"
        elif len(text) < limit:
            why = "%d characters of text" % len(text)
        else:
            continue
        out.append("`%s`: %s" % (note, why))
    return out


@rule("orphan", "info", "Note with no link in or out")
def orphan(vault):
    return ["`%s`" % n for n in vault.content_notes()
            if not vault.links_out[n] and not vault.links_in[n] and n != vault.config["log"]]


@rule("dead-end", "info", "Note that is linked to but links nowhere")
def dead_end(vault):
    return ["`%s`" % n for n in vault.content_notes()
            if not vault.links_out[n] and vault.links_in[n] and n != vault.config["log"]]


@rule("bad-name", "warn", "File name that says nothing in the graph")
def bad_name(vault):
    out = []
    folders = collections.defaultdict(list)
    for note in vault.notes:
        folders[os.path.dirname(note)].append(note.split("/")[-1][:-3])
    dated_ok = {d.strip("/").lower() for d in vault.config["dated_names_allowed"]}
    for note in vault.content_notes():
        name = note.split("/")[-1][:-3]
        if name in ("SKILL", "README", "AGENTS", "CLAUDE", "GEMINI"):
            continue
        numbered = [s for s in folders[os.path.dirname(note)] if re.match(r"\d{1,3}[-_ .]", s)]
        dated = re.search(r"\d{4}-\d{2}-\d{2}|(?<!\d)\d{6,8}(?!\d)", name)
        dated_folder = any(part.lower() in dated_ok for part in note.split("/")[:-1])
        why = None
        if (re.fullmatch(r"[A-Za-z0-9_-]{11}", name) and re.search(r"\d", name)
                and re.search(r"[A-Z]", name) and re.search(r"[a-z]", name)):
            why = "looks like a video id"
        elif (re.fullmatch(r"(untitled|new note|note|notes?|file|page|doc)( \d+)?", name, re.I)
              or re.fullmatch(r"(summary|part|card|note|file|digest|chunk|doc|page)[ _-]?\d{1,3}", name, re.I)):
            why = "generic or only numbered"
        elif not dated and (re.match(r"0\d*[-_ .]", name)
                            or (re.match(r"\d{1,3}[-_ .]", name) and len(numbered) >= 3)):
            why = "starts with a sequence number"
        elif dated:
            why = None if dated_folder else "has a date in the name"
        elif re.fullmatch(r"[\w-]*_[\w-]*", name):
            why = "code style name (underscore)"
        if why:
            out.append("`%s`: %s" % (note, why))
    return out


@rule("same-name", "info", "Same note name in several folders")
def same_name(vault):
    names = collections.defaultdict(list)
    for note in vault.content_notes():
        names[note.split("/")[-1][:-3].lower()].append(note)
    return ["**%s**: %s" % (n, ", ".join(sorted(v))) for n, v in sorted(names.items())
            if len(v) > 1 and n not in ("index", "log", "readme", "skill")]


@rule("no-colour-group", "warn", "Folder without a colour group in the graph view")
def no_colour_group(vault):
    path = os.path.join(vault.root, ".obsidian", "graph.json")
    if not os.path.exists(path):
        return skip("no-colour-group", "no .obsidian/graph.json")
    try:
        with open(path, encoding="utf-8-sig") as handle:
            groups = json.load(handle).get("colorGroups", [])
        queries = [g["query"].replace("path:", "").replace('"', "").strip() for g in groups
                   if g.get("query", "").startswith("path:")]
    except (OSError, ValueError, KeyError, AttributeError):
        return ["`.obsidian/graph.json` could not be read"]
    if not queries:
        return skip("no-colour-group", "graph.json has no 'path:' colour groups")
    folders = sorted({os.path.dirname(n) + "/" for n in vault.content_notes() if "/" in n})
    return ["`%s`" % d for d in folders
            if not any(d.startswith(q.rstrip("/") + "/") for q in queries)]


def run_rules(vault, only=(), deep=False):
    """Return [(rule id, level, title, findings)] in the order above."""
    from maintenance import EXTRA
    NOT_CHECKED.clear()
    active = RULES + EXTRA if deep else RULES
    known = {r[0] for r in RULES + EXTRA}
    if not deep and set(only) & {r[0] for r in EXTRA}:
        raise InputError("use deep for maintenance rules")
    wrong = sorted((set(only) | set(vault.config["disabled_rules"])) - known)
    if wrong:
        raise InputError("unknown rule id: %s" % ", ".join(wrong))
    results = []
    for rule_id, level, title, function in active:
        if only and rule_id not in only:
            continue
        if rule_id in vault.config["disabled_rules"]:
            NOT_CHECKED[rule_id] = "turned off in settings"
            continue
        results.append((rule_id, level, title, function(vault)))
    return results
