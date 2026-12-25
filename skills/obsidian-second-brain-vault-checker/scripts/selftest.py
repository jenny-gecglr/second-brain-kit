#!/usr/bin/env python3
"""Selftest: builds vaults in a temporary folder and breaks each rule on purpose.

Run: python -I -X utf8 scripts/selftest.py      Exit 0 = all cases passed.
"""
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import make_demo_vault          # noqa: E402
import rules                    # noqa: E402
import vault_lint               # noqa: E402
import vaultlib                 # noqa: E402

CASES = []
TEXT = "This note has enough real text to count as a note with content, well over eighty characters long."
GOOD_PAGE = "---\ntype: page\n---\n# %s\n\n" + TEXT + " See [[%s]].\n"


def case(name, ok):
    CASES.append((name, bool(ok)))


def write(root, relative, content):
    path = os.path.join(root, relative)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = content if isinstance(content, bytes) else content.encode("utf-8")
    with open(path, "wb") as handle:
        handle.write(data)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = vault_lint.main(argv)
    return code, out.getvalue(), err.getvalue()


def clean_vault(root):
    write(root, "wiki/index.md", "# Index\n\n- [[Alpha]]\n- [[Beta]]\n")
    write(root, "wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Beta"))
    write(root, "wiki/Beta.md", GOOD_PAGE % ("Beta", "Alpha"))
    write(root, "wiki/log.md", "# Log\n\n- 2026-01-05 | start\n")
    write(root, "raw/source.txt", "source\n")
    write(root, ".obsidian/graph.json", json.dumps({"colorGroups": [{"query": 'path:"wiki"'}]}))


def findings(root):
    code, out, err = run(["check", root, "--json"])
    if err:
        raise AssertionError(err)
    return json.loads(out)["findings"]


def broken_case(rule_id, change, expect=None):
    """A clean vault plus one deliberate mistake: the rule must report it."""
    with tempfile.TemporaryDirectory() as root:
        clean_vault(root)
        run(["snapshot", root])
        change(root)
        found = findings(root).get(rule_id, [])
        ok = bool(found) and (expect is None or any(expect in f for f in found))
        case("%s reports its mistake" % rule_id, ok)


def add(relative, content):
    return lambda root: write(root, relative, content)


def page(name, body, front="type: page"):
    return "---\n%s\n---\n# %s\n\n%s\n" % (front, name, body)


# a clean vault has no findings at all
with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    run(["snapshot", root])
    case("clean vault has no findings", findings(root) == {})
    case("clean vault exits 0 with --strict", run(["check", root, "--strict"])[0] == 0)

broken_case("broken-link", add("wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Nowhere")), "Nowhere")
broken_case("broken-link", add("wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Beta") + "[x](gone.md)\n"), "gone.md")
broken_case("empty-file", add("wiki/blank.md", ""), "blank.md")
broken_case("raw-changed", add("raw/source.txt", "Source\n"), "raw/source.txt")
broken_case("raw-deleted", lambda r: os.remove(os.path.join(r, "raw", "source.txt")), "raw/source.txt")
broken_case("canvas-target", add("wiki/map.canvas", json.dumps({"nodes": [{"type": "file", "file": "gone.md"}]})), "gone.md")
broken_case("canvas-target", add("wiki/map.canvas", "{not json"), "not a readable")
broken_case("future-date", add("wiki/Alpha.md", page("Alpha", TEXT + " [[Beta]]", "type: page\ndate: 2099-12-31")), "2099")
broken_case("log-format", add("wiki/log.md", "# Log\n\nfixed some things\n"), "fixed")
broken_case("stray-root-file", add("dump.txt", "x\n"), "dump.txt")
broken_case("bom", add("wiki/Alpha.md", b"\xef\xbb\xbf" + (GOOD_PAGE % ("Alpha", "Beta")).encode("utf-8")), "Alpha")
broken_case("mojibake", add("wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Beta") + "cafÃ© and ÅŸ\n"), "2 place")
broken_case("missing-frontmatter", add("wiki/Alpha.md", "# Alpha\n\n" + TEXT + " [[Beta]]\n"), "Alpha")
broken_case("missing-field", add("wiki/decisions/pick.md", page("Pick", TEXT + " [[Beta]]", "type: decision")), "date, status")
broken_case("not-in-index", add("wiki/Gamma.md", GOOD_PAGE % ("Gamma", "Beta")), "Gamma")
broken_case("unverified", add("wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Beta") + "Price [UNVERIFIED]\n"), "Alpha")
broken_case("code-node", add("wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Beta") + "colour #00ff41\n"), "hex colour")
broken_case("code-node", add("wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Beta") + "see [[build.py]]\n"), "code file")
broken_case("near-empty", add("wiki/Alpha.md", page("Alpha", "")), "headings only")
broken_case("orphan", add("wiki/Loner.md", page("Loner", TEXT)), "Loner")
broken_case("dead-end", add("wiki/Beta.md", page("Beta", TEXT)), "Beta")
broken_case("bad-name", add("wiki/note 7.md", GOOD_PAGE % ("x", "Beta")), "generic")
broken_case("bad-name", add("wiki/my_page.md", GOOD_PAGE % ("x", "Beta")), "underscore")
broken_case("bad-name", add("wiki/call 2026-01-02.md", GOOD_PAGE % ("x", "Beta")), "date")
broken_case("bad-name", add("wiki/01 intro.md", GOOD_PAGE % ("x", "Beta")), "sequence")
broken_case("same-name", add("notes/Alpha.md", TEXT + " [[wiki/Beta]]\n"), "alpha")
broken_case("no-colour-group", add("projects/Plan.md", TEXT + " [[Beta]]\n"), "projects/")

covered = {name.split()[0] for name, _ in CASES}
case("every rule has a broken case", not [r[0] for r in rules.RULES if r[0] not in covered])

# things that must NOT be reported
with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    write(root, "wiki/Alpha.md", GOOD_PAGE % ("Alpha", "Beta")
          + "```\n[[in a code block]] #abc123\n```\nInline `[[in code]]` and %%[[in a comment]]%%.\n"
          + "Heading link [[#Alpha]], alias [[Beta|the other one]], [web](https://example.org/#frag).\n")
    write(root, "raw/clip.md", "A saved web page with [[a link that leads nowhere]].\n")
    write(root, "daily/2026-01-02.md", TEXT + " [[Alpha]]\n")
    write(root, ".obsidian/graph.json", json.dumps({"colorGroups": [{"query": "path:wiki"}, {"query": "path:daily"}]}))
    got = findings(root)
    case("code, comments, raw and web links are ignored", "broken-link" not in got and "code-node" not in got)
    case("dates are fine in a daily folder", "bad-name" not in got)

with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    write(root, "templates/blank.md", "{{title}} [[missing]]\n")
    write(root, ".vaultlint.json", json.dumps({"ignore": ["templates/*"], "disabled_rules": ["no-colour-group"]}))
    code, out, _ = run(["check", root])
    case("ignore and disabled_rules work", code == 0 and "templates" not in out and "turned off" in out)
    case("missing snapshot is reported, not passed", "no snapshot yet" in out)
    write(root, ".vaultlint.json", json.dumps({"ignroe": []}))
    case("unknown setting exits 2", run(["check", root])[0] == 2)
    write(root, ".vaultlint.json", "{")
    case("unreadable settings exit 2", run(["check", root])[0] == 2)

with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    write(root, "wiki/note 7.md", GOOD_PAGE % ("x", "Beta"))
    case("warnings exit 0 without --strict", run(["check", root])[0] == 0)
    case("warnings exit 1 with --strict", run(["check", root, "--strict"])[0] == 1)
    report = os.path.join(root, "outputs", "report.md")
    run(["check", root, "--report", report])
    with open(report, encoding="utf-8") as handle:
        written = handle.read()
    case("report file is written without graph links", "# Vault lint report" in written and "[[" not in written)
    case("--only runs one rule", "bad-name" in run(["check", root, "--only", "bad-name"])[1])
    case("unknown rule exits 2", run(["check", root, "--only", "nope"])[0] == 2)
    case("missing folder exits 2", run(["check", os.path.join(root, "nope")])[0] == 2)

# an index that was split into parts
with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    part = "---\ntype: %s\n---\n# Part\n\n- [[%s]]\n"
    write(root, "wiki/index.md", "# Index\n\n- [[First part]]\n")
    write(root, "wiki/First part.md", part % ("index", "Alpha") + "- [[Second part]]\n")
    write(root, "wiki/Second part.md", part % ('"index"', "Beta") + "- [[First part]]\n")
    got = findings(root)
    case("split index: pages listed in a part count as listed", "not-in-index" not in got)
    case("split index: a short part is not near-empty", "near-empty" not in got)
    write(root, "wiki/Gamma.md", GOOD_PAGE % ("Gamma", "Beta"))
    case("split index: a page in no part is reported", findings(root).get("not-in-index") == ["`wiki/Gamma.md`"])
    write(root, "wiki/Second part.md", part % ("page", "Beta"))
    case("split index: a page of another type is not a part",
         "`wiki/Beta.md`" in findings(root).get("not-in-index", []))
    write(root, "wiki/index.md", "# Index\n\n- [[Beta]]\n- [[Gamma]]\n")
    got = findings(root).get("not-in-index", [])
    case("split index: a part the index does not link to is reported and does not count",
         "`wiki/First part.md`" in got and "`wiki/Alpha.md`" in got)

# links written with only the end of the path
with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    write(root, "wiki/one/plans/Roof.md", GOOD_PAGE % ("Roof", "Alpha"))
    write(root, "wiki/two/plans/Roof.md", GOOD_PAGE % ("Roof", "Alpha"))
    write(root, "wiki/one/plans/beds.canvas", "{}")
    write(root, "wiki/Links.md", GOOD_PAGE % ("Links", "plans/Roof")
          + "[[two/plans/roof.md]] [[plans/beds.canvas]] [[lans/Roof]] [[three/plans/Roof]]\n")
    vault = vaultlib.Vault(root, vaultlib.load_config(root))
    case("partial path: the first file wins, a longer path picks its own file",
         vault.links_out["wiki/Links.md"] == {"wiki/one/plans/Roof.md", "wiki/two/plans/Roof.md",
                                              "wiki/one/plans/beds.canvas"})
    case("partial path: half a folder name or a wrong folder is broken",
         set(vault.ghosts) == {"lans/Roof", "three/plans/Roof"})

# snapshot must not silently accept a changed source
with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    run(["snapshot", root])
    write(root, "raw/source.txt", "edited\n")
    code, out, _ = run(["snapshot", root])
    case("snapshot refuses to hide a change", code == 1 and "changed: raw/source.txt" in out)
    case("--accept-changes replaces it", run(["snapshot", root, "--accept-changes"])[0] == 0
         and "raw-changed" not in findings(root))

# unlogged work
with tempfile.TemporaryDirectory() as root:
    clean_vault(root)
    today = datetime.date.today().isoformat()
    write(root, "outputs/report-a/draft.md", "x\n")
    for name, line, expected in (("old line", "- 2000-01-01 | report-a |", 1),
                                 ("similar folder name", "- %s | report-a-2 |" % today, 1),
                                 ("path in today's line", "- %s | outputs/report-a/draft.md" % today, 0),
                                 ("line without dash", "%s | report-a" % today, 0)):
        write(root, "wiki/log.md", "# Log\n\n" + line + "\n")
        case("unlogged: %s" % name, run(["unlogged", root])[0] == expected)
    old = time.time() - 40 * 86400
    os.utime(os.path.join(root, "outputs", "report-a", "draft.md"), (old, old))
    write(root, "wiki/log.md", "# Log\n")
    case("unlogged: work older than --days is left out", run(["unlogged", root])[0] == 0)
    case("unlogged: --days widens the window", run(["unlogged", root, "--days", "60"])[0] == 1)
    os.remove(os.path.join(root, "wiki", "log.md"))
    case("unlogged: no log exits 2", run(["unlogged", root])[0] == 2)

# the demo vault
with tempfile.TemporaryDirectory() as root:
    target = os.path.join(root, "demo")
    make_demo_vault.build(target)
    got = findings(target)
    wanted = {"broken-link", "empty-file", "raw-changed", "future-date", "code-node", "near-empty", "bad-name"}
    case("demo vault shows its planted mistakes", wanted <= set(got))
    case("demo vault has unlogged work", run(["unlogged", target])[0] == 1)

passed = sum(ok for _, ok in CASES)
for name, ok in CASES:
    if not ok:
        print("FAIL: " + name)
print("SELFTEST %s %d/%d" % ("OK" if passed == len(CASES) else "FAIL", passed, len(CASES)))
sys.exit(0 if passed == len(CASES) else 1)
