"""Review candidates only. Never copy note bodies into the report."""
import fnmatch
import os
import re
from collections import defaultdict

from vaultlib import InputError, split_frontmatter, strip_noise, walk


def read_lines(paths, skipped, hidden=True):
    """Markdown and text files behind the given files or folders: [(shown path, lines)].

    With `hidden`, hidden files and folders inside a folder are read too. Without it they are left
    out (unless named directly), so a copy in a trash folder cannot prove a line was kept.
    Other file types are added to `skipped`.
    """
    def failed(error):
        raise InputError("cannot read %s: %s" % (error.filename, error.strerror))

    found = []
    for given in paths:
        given = os.path.expanduser(given)
        if os.path.isdir(given):
            names = []
            for folder, dirs, files in os.walk(given, onerror=failed):
                dirs[:] = sorted(d for d in dirs if d != ".git" and (hidden or not d.startswith(".")))
                if not hidden:
                    files = [n for n in files if not n.startswith(".")]
                for name in sorted(files):
                    full = os.path.join(folder, name)
                    if name.lower().endswith((".md", ".txt")):
                        names.append(full)
                    else:
                        skipped.append(full.replace(os.sep, "/"))
        elif os.path.isfile(given):
            names = [given]
        else:
            raise InputError("no such file or folder: %s" % given)
        for name in names:
            try:
                with open(name, encoding="utf-8-sig") as handle:
                    found.append((name.replace(os.sep, "/"), handle.read().splitlines()))
            except (OSError, UnicodeError) as error:
                raise InputError("cannot read %s as UTF-8 text: %s" % (name, error))
    return found


def kept(old_paths, new_paths):
    """Which lines of the old files are nowhere in the new ones? Blank and rule-only lines are skipped."""
    skipped = []
    old = read_lines(old_paths, skipped)
    new = read_lines(new_paths, [], hidden=False)
    # a backup kept inside a --new folder would otherwise prove itself
    backups = {os.path.normcase(os.path.realpath(name)) for name, _ in old}
    new = [(name, lines) for name, lines in new if os.path.normcase(os.path.realpath(name)) not in backups]
    present = {line.strip() for _, lines in new for line in lines}
    total, missing = 0, []
    for name, lines in old:
        for number, line in enumerate(lines, 1):
            if not re.search(r"\w", line):
                continue
            total += 1
            if line.strip() not in present:
                missing.append("%s:%d" % (location(name), number))
    if not total:
        raise InputError("nothing to compare: no text lines in the --old files")
    sizes = [sum(len(line) + 1 for _, lines in group for line in lines) for group in (old, new)]
    return {"lines": total, "kept": total - len(missing), "missing": missing,
            "not_compared": [location(name) for name in skipped],
            "old_characters": sizes[0], "new_characters": sizes[1]}


def instructions(vault):
    patterns = vault.config["context_files"]
    for path in sorted(vault.content_notes()):
        if any(fnmatch.fnmatchcase(path.lower(), p.lower()) for p in patterns):
            yield path
    yield from sorted(extra(vault))


def extra(vault):
    """Instruction files outside the vault, added with --also: {path: text}."""
    return getattr(vault, "extra", {})


def text_of(vault, path):
    return extra(vault)[path] if path in extra(vault) else vault.text[path]


def load_also(vault, paths):
    """Read the --also files. A file that is also inside the vault is not counted twice."""
    vault.extra = {}
    inside = {os.path.normcase(os.path.realpath(os.path.join(vault.root, n))) for n in instructions(vault)}
    for given in paths:
        real = os.path.realpath(os.path.expanduser(given))
        if os.path.normcase(real) in inside:
            continue
        try:
            with open(real, encoding="utf-8-sig", errors="replace") as handle:
                # the prefix keeps a relative path from colliding with a note of the same name
                vault.extra["also: " + given.replace(os.sep, "/")] = handle.read().replace("\r\n", "\n")
        except OSError as error:
            raise InputError("cannot read --also file %s: %s" % (given, error))
        inside.add(os.path.normcase(real))


def context_summary(vault):
    paths = list(instructions(vault))
    sizes = sorted(((len(text_of(vault, p)), p) for p in paths), key=lambda item: (-item[0], item[1]))
    return {"files": len(paths), "characters": sum(size for size, _ in sizes),
            "largest": [[path, size] for size, path in sizes[:10]]}


def large(vault):
    limit = vault.config["context_chars"]
    return ["%s: %d characters (limit %d)" % (location(path), size, limit)
            for size, path in sorted(((len(text_of(vault, p)), p) for p in instructions(vault)), reverse=True)
            if size > limit]


def location(path):
    return "`%s`" % path.replace("[", "%5B").replace("]", "%5D").replace("`", "")


def repeated(vault):
    groups = defaultdict(set)
    texts = {path: vault.clean[path] for path in vault.content_notes()}
    # a note of this vault named with --also is already in the list above
    notes = {os.path.normcase(os.path.realpath(os.path.join(vault.root, n))) for n in texts}
    texts.update({path: strip_noise(split_frontmatter(text)[1]) for path, text in extra(vault).items()
                  if os.path.normcase(os.path.realpath(os.path.expanduser(path[len("also: "):]))) not in notes})
    for path in sorted(texts):
        for block in re.split(r"\r?\n[ \t]*\r?\n", texts[path]):
            key = " ".join(block.split())
            if len(key) >= vault.config["repeat_chars"]:
                groups[key].add(path)
    return ["%d characters in %d files: %s" %
            (len(key), len(paths), ", ".join(map(location, sorted(paths))))
            for key, paths in groups.items() if len(paths) > 1]


def opposing(vault):
    pairs = defaultdict(lambda: [[], []])
    for path in instructions(vault):
        whole = text_of(vault, path)
        body = split_frontmatter(whole)[1]
        offset = whole[:len(whole) - len(body)].count("\n")
        clean = re.sub(r"(?ms)^[ \t]*(`{3}|~~~).*?^[ \t]*\1[^\n]*|<!--.*?-->|%%.*?%%",
                       lambda m: "\n" * m[0].count("\n"), body)
        for line, text in enumerate(clean.splitlines(), offset + 1):
            match = re.fullmatch(r"(?:[-*+] |\d+[.)] )?(always|never)\s+(.+)", text.strip(), re.I)
            if match:
                key = " ".join(match[2].casefold().rstrip(".!").split())
                pairs[key][match[1].lower() == "never"].append("%s:%d" % (location(path), line))
    return ["Always at %s / Never at %s" % (", ".join(a), ", ".join(b))
            for a, b in pairs.values() if a and b]


def retired(vault):
    hits = []
    for path in sorted(vault.content_notes()):
        status = re.search(r"""(?im)^status:[ \t]*['"]?(superseded|reverted|deprecated)['"]?[ \t]*\r?$""",
                           vault.front[path])
        if status:
            for source in sorted(vault.links_in[path]):
                if source in vault.text and not vault.ignored(source) and not vault.in_raw(source):
                    hits.append("%s links to %s (%s)" % (location(source), location(path), status[1]))
    return hits


EXTRA = [
    ("large-context", "warn", "Review long instruction files", large),
    ("repeat-block", "info", "Review matching prose across notes", repeated),
    ("opposing-rules", "warn", "Review opposite English directives", opposing),
    ("retired-link", "info", "Review references to retired notes", retired),
]
