"""Shared parts of the vault linter: settings, file walk, note parsing, link resolving.

Standard library only. Nothing here writes to the vault.
"""
import collections
import fnmatch
import json
import os
import re
from urllib.parse import unquote

CONFIG_NAME = ".vaultlint.json"
MANIFEST_NAME = ".vaultlint-raw.json"

DEFAULTS = {
    "wiki_dir": "wiki",
    "raw_dir": "raw",
    "index": "wiki/index.md",
    "log": "wiki/log.md",
    "root_allowed": ["AGENTS.md", "CLAUDE.md", "GEMINI.md", "README.md", "Welcome.md"],
    "required_fields": {"wiki": ["type"], "wiki/decisions": ["date", "status"]},
    "work_dirs": ["outputs"],
    "dated_names_allowed": ["daily", "journal"],
    "unverified_marker": "[UNVERIFIED]",
    "short_note_chars": 80,
    "ignore": [],
    "disabled_rules": [],
    "context_files": ["AGENTS.md", "CLAUDE.md", "GEMINI.md", "MEMORY.md", "*/SKILL.md", "SKILL.md"],
    "context_chars": 12000,
    "repeat_chars": 180,
}

SKIP_DIRS = {"node_modules", "__pycache__"}
OBSIDIAN_EXT = {"md", "canvas", "png", "jpg", "jpeg", "gif", "webp", "svg", "bmp", "avif", "pdf",
                "mp3", "wav", "m4a", "ogg", "flac", "webm", "mp4", "mov", "mkv", "ogv", "3gp"}
CODE_EXT = {"py", "js", "ts", "json", "ps1", "sh", "bat", "yml", "yaml", "html", "css", "csv", "txt",
            "xlsx", "zip", "toml", "ini", "xml", "srt", "vtt", "docx", "pptx"}

WIKILINK = re.compile(r"!?\[\[([^\]\n]+?)\]\]")
MDLINK = re.compile(r"\[[^\]\n]*\]\(([^)\s]+?)\)")
TAG = re.compile(r"(?:^|(?<=\s))#([^\s#!@$%^&*()=+\[\]{};:'\",.<>/?\\|`~]+)", re.M)


class InputError(Exception):
    """Wrong folder, unreadable settings and the like. The CLI turns it into exit code 2."""


def load_config(root, path=None):
    config = json.loads(json.dumps(DEFAULTS))
    path = path or os.path.join(root, CONFIG_NAME)
    if not os.path.exists(path):
        return config
    try:
        with open(path, encoding="utf-8-sig") as handle:
            user = json.load(handle)
    except (OSError, ValueError) as error:
        raise InputError("cannot read settings %s: %s" % (path, error))
    if not isinstance(user, dict):
        raise InputError("settings must be a JSON object: %s" % path)
    unknown = sorted(set(user) - set(DEFAULTS))
    if unknown:
        raise InputError("unknown setting(s) in %s: %s" % (path, ", ".join(unknown)))
    for key, value in user.items():
        if not isinstance(value, type(DEFAULTS[key])):
            raise InputError("setting '%s' has the wrong type" % key)
    config.update(user)
    for key in ("context_chars", "repeat_chars"):
        if type(config[key]) is not int or config[key] < 1:
            raise InputError(key + " must be a positive integer")
    if not all(isinstance(p, str) and p for p in config["context_files"]):
        raise InputError("context_files must contain nonempty patterns")
    return config


def walk(root, errors=None):
    """Relative paths (forward slashes) of all files. Hidden files and folders are left out."""
    found = []

    def failed(error):
        if errors is not None:
            errors.append("%s: %s" % (error.filename, error.strerror))

    for folder, dirs, names in os.walk(root, onerror=failed):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(names):
            if not name.startswith("."):
                found.append(os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/"))
    return found


def read_bytes(root, relative):
    try:
        with open(os.path.join(root, relative), "rb") as handle:
            return handle.read()
    except OSError:
        return None


def split_frontmatter(text):
    match = re.match(r"---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|$)", text, flags=re.S)
    if match:
        return match.group(1), text[match.end():]
    return "", text


def strip_noise(text):
    """Remove what Obsidian does not read as links or tags."""
    text = re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1", "", text)   # code blocks
    text = re.sub(r"(?s)(`+)(?:(?!\1).)+?\1", "", text)               # inline code
    text = re.sub(r"(?s)%%.*?%%", "", text)                           # Obsidian comments
    text = re.sub(r"(?s)<!--.*?-->", "", text)                        # HTML comments
    text = re.sub(r"(?s)\$\$.*?\$\$", "", text)                       # math
    return text


class Vault:
    """One scan of a vault: files, notes, links and tags."""

    def __init__(self, root, config):
        if not os.path.isdir(root):
            raise InputError("not a folder: %s" % root)
        self.root = os.path.abspath(root)
        self.config = config
        self.unreadable = []
        self.files = walk(self.root, self.unreadable)
        known = [f for f in self.files if "." in f and f.rsplit(".", 1)[-1].lower() in OBSIDIAN_EXT]
        self.notes = [f for f in known if f.lower().endswith(".md")]
        self.by_path = {f.lower(): f for f in known}
        self.by_base = collections.defaultdict(list)
        for f in known:
            base = f.split("/")[-1].lower()
            self.by_base[base].append(f)
            if base.endswith(".md"):
                self.by_base[base[:-3]].append(f)
        # Every partial path ("b/c.md" for "a/b/c.md"), so a link is one lookup, not a search
        # through all files. The first file wins, in the order the files were found.
        self.by_ending = {}
        for f in known:
            parts = f.lower().split("/")
            for i in range(1, len(parts) - 1):
                self.by_ending.setdefault("/".join(parts[i:]), f)
        self.raw_bytes, self.text, self.front, self.body, self.clean = {}, {}, {}, {}, {}
        self.links_out = collections.defaultdict(set)
        self.links_in = collections.defaultdict(set)
        self.ghosts = collections.defaultdict(set)   # link target that does not exist -> notes
        self.tags = collections.defaultdict(set)     # tag -> notes
        for note in self.notes:
            data = read_bytes(self.root, note)
            if data is None:
                self.unreadable.append(note)
                continue
            self.raw_bytes[note] = data
            text = data.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
            self.text[note] = text
            self.front[note], self.body[note] = split_frontmatter(text)
            self.clean[note] = strip_noise(self.body[note])
        for note in self.text:
            if not self.in_raw(note):
                self._collect(note)

    # ---- helpers -------------------------------------------------------
    def inside(self, relative, folder):
        folder = folder.strip("/")
        return bool(folder) and (relative == folder or relative.startswith(folder + "/"))

    def in_raw(self, relative):
        return self.inside(relative, self.config["raw_dir"])

    def ignored(self, relative):
        return any(fnmatch.fnmatch(relative.lower(), p.lower()) for p in self.config["ignore"])

    def content_notes(self):
        """Notes whose content is checked: not raw source files and not ignored."""
        return [n for n in self.text if not self.in_raw(n) and not self.ignored(n)]

    def resolve(self, target):
        target = target.strip().replace("\\", "/")
        while target.startswith(("./", "/")):
            target = target[2:] if target.startswith("./") else target[1:]
        low = target.lower()
        for candidate in (low, low + ".md"):
            if candidate in self.by_path:
                return self.by_path[candidate]
            if candidate in self.by_ending:
                return self.by_ending[candidate]
        base = low.split("/")[-1]
        if "/" not in low and base in self.by_base:
            return sorted(self.by_base[base], key=lambda f: (len(f), f))[0]
        return None

    def _link(self, source, target):
        if target != source:
            self.links_out[source].add(target)
            self.links_in[target].add(source)

    def _collect(self, note):
        front, clean = self.front[note], self.clean[note]
        for text in (front, clean):
            for match in WIKILINK.finditer(text):
                name = match.group(1).split("|")[0].split("#")[0].strip().rstrip("\\")
                if not name or "..." in name:
                    continue
                found = self.resolve(name)
                if found:
                    self._link(note, found)
                else:
                    self.ghosts[name].add(note)
        for match in MDLINK.finditer(clean):
            url = match.group(1)
            if re.match(r"[a-z][a-z0-9+.-]*:", url, re.I) or url.startswith("#"):
                continue
            url = unquote(url.split("#")[0])
            if not url:
                continue
            beside = os.path.normpath(os.path.join(os.path.dirname(note), url)).replace("\\", "/")
            found = (self.by_path.get(beside.lower()) or self.by_path.get(beside.lower() + ".md")
                     or self.resolve(url))
            if found:
                self._link(note, found)
                continue
            if os.path.exists(os.path.join(self.root, beside)):
                continue
            last = url.split("/")[-1]
            if "." not in last or last.rsplit(".", 1)[-1].lower() in OBSIDIAN_EXT | CODE_EXT:
                self.ghosts[url].add(note)
        tag_list = re.search(r"(?ms)^tags:\s*(.*?)(?=^\S|\Z)", front + "\n")
        if tag_list:
            for tag in re.findall(r"[^\s\[\],\-\"'][^\s\[\],\"']*", tag_list.group(1)):
                self.tags["#" + tag.lstrip("#")].add(note)
        for match in TAG.finditer(WIKILINK.sub(" ", MDLINK.sub(" ", clean))):
            if not re.fullmatch(r"[\d_/-]+", match.group(1)):   # digits only is not a tag
                self.tags["#" + match.group(1)].add(note)
