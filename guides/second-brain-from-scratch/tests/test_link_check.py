#!/usr/bin/env python3
"""Self-test for vault-template/tools/link_check.py, on an invented vault in a temporary folder."""
import pathlib, shutil, subprocess, sys, tempfile

TOOL = pathlib.Path(__file__).resolve().parent.parent / 'vault-template' / 'tools' / 'link_check.py'
fails = []


def check(name, ok):
    print(('ok    ' if ok else 'FAIL  ') + name)
    if not ok:
        fails.append(name)


with tempfile.TemporaryDirectory() as tmp:
    v = pathlib.Path(tmp) / 'My Vault'
    (v / 'tools').mkdir(parents=True)
    shutil.copy(TOOL, v / 'tools')

    def note(path, body):
        p = v / (path + '.md')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\ntype: source\n---\n' + body, encoding='utf-8')

    def run():
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(v / 'tools' / 'link_check.py')],
                           capture_output=True, encoding='utf-8')
        return r.returncode, r.stdout

    code, out = run()
    check('empty vault: exit 0', code == 0 and '0 notes' in out)
    note('wiki/sources/baking/Baking', 'Hub: [[bread-basics]] and [[sources/baking/oven-heat|heat]]')
    note('wiki/sources/baking/bread-basics', 'See [[Baking]].')
    note('wiki/sources/baking/oven-heat', 'See [[Baking#top]] and [[bread-basics]].')
    code, out = run()
    check('connected topic: nothing found', code == 0 and '3 notes |' in out)
    note('wiki/INDEX', '[[lonely-page]]')
    note('wiki/lessons/lonely-page', 'No links here, only `[[Baking]]` in code.')
    code, out = run()
    check('a page that only the index links to is ALONE', code == 1 and 'ALONE    wiki/lessons/lonely-page' in out)
    note('wiki/lessons/half-page', 'Uses [[Baking]].')
    check('a link in one direction is not enough', 'NO HUB   wiki/lessons/half-page' in run()[1])
    note('wiki/sources/baking/Baking', 'Hub: [[bread-basics]], [[oven-heat]], [[flour-types]]')
    note('wiki/sources/baking/flour-types', 'Nothing yet.')
    check('missing link back to the hub', 'ONE WAY  wiki/sources/baking/flour-types | add a link back to wiki/sources/baking/Baking' in run()[1])
    note('conversations/kitchen/note', 'We talked about Bread Basics again. [[Baking]]')
    check('a named but unlinked note is a MENTION', 'MENTION  conversations/kitchen/note | names wiki/sources/baking/bread-basics' in run()[1])
    note('conversations/kitchen/note', 'We talked about [[bread-basics]] and Bread Basics. [[Baking]]')
    check('no MENTION when it is linked', 'MENTION 0' in run()[1])
    note('wiki/sources/baking/bread-basics', 'See [[Baking]] and [[oven-heat]].')
    note('wiki/sources/baking/oven-heat', 'See [[Baking]].')
    check('a note with a hub need not link back to every card', 'oven-heat' not in run()[1])
    note('wiki/sources/baking/cafe\u0301 menu', 'See [[Baking]].')
    note('wiki/sources/baking/Baking', 'Hub: [[bread-basics]], [[oven-heat]], [[flour-types]], [[caf\u00e9 menu]]')
    check('accents stored in two ways still match', 'menu' not in run()[1])
    for a, b in (('Rivers', 'long-river'), ('Rivers', 'short-river')):
        note('wiki/sources/water/' + b, '[[Rivers]]')
    note('wiki/sources/water/Rivers', '[[long-river]] [[short-river]]')
    check('a separate group is an ISLAND', 'ISLAND   wiki/sources/water/Rivers | 3 notes' in run()[1])
    note('wiki/syntheses/my-second-brain', '[[Rivers]] [[Baking]]')
    check('the top page joins the islands', 'ISLAND 0' in run()[1])
    before = sorted((str(p), p.stat().st_mtime_ns) for p in v.rglob('*') if p.is_file())
    run()
    check('files are not changed', before == sorted((str(p), p.stat().st_mtime_ns) for p in v.rglob('*') if p.is_file()))

print('SELFTEST ' + ('OK' if not fails else 'FAILED: %d' % len(fails)))
sys.exit(1 if fails else 0)
