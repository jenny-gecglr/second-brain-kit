#!/usr/bin/env python3
"""Self-test for vault-template/tools/vault_doctor.py, on a copy of the template in a temporary folder."""
import datetime, json, pathlib, re, shutil, subprocess, sys, tempfile, time

TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / 'vault-template'
fails = []


def check(name, ok):
    print(('ok    ' if ok else 'FAIL  ') + name)
    if not ok:
        fails.append(name)


with tempfile.TemporaryDirectory() as tmp:
    v = pathlib.Path(tmp) / "Anna's Vault"
    shutil.copytree(TEMPLATE, v)
    DOCTOR = str(v / 'tools' / 'vault_doctor.py')

    def run(*args):
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-W', 'error', DOCTOR] + list(args),
                           capture_output=True, encoding='utf-8')
        rep = v / 'outputs' / 'vault-doctor' / 'vault-doctor-report.md'
        return r.returncode, r.stdout + r.stderr, rep.read_text(encoding='utf-8') if rep.exists() else ''

    def put(path, text, raw=None):
        p = v / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode('utf-8') if raw is None else raw)

    def finds(name, title, change, undo):
        """The finding must be absent before the change, there after it, and gone again after the undo."""
        before = '## ' + title in run()[2]
        change()
        out, rep = run()[1:]
        undo()
        check(name, not before and '## ' + title in rep and '## ' + title not in run()[2])

    def finds_file(name, title, path, text, raw=None):
        finds(name, title, lambda: put(path, text, raw), lambda: (v / path).unlink())

    PAGE = '---\ntype: source\n---\n'
    put('raw/notes/a.txt', 'one two')
    code, out, rep = run()
    check('fresh template: nothing found', code == 0 and 'ERROR 0 | WARNING 0 | INFO 0' in out)
    before = {p: p.read_bytes() for p in v.rglob('*') if p.is_file() and 'vault-doctor-report' not in p.name}
    run()
    after = {p: p.read_bytes() for p in v.rglob('*') if p.is_file() and 'vault-doctor-report' not in p.name}
    check('a check writes nothing but its report', before == after)
    check('--snapshot writes the manifest', run('--snapshot')[0] == 0 and (v / 'tools' / 'raw_manifest.json').exists())

    config = json.loads((v / '.vaultlint.json').read_text(encoding='utf-8'))
    for f in config['root_allowed']:
        if not (v / f).exists():
            put(f, 'text\n')
    check('every root file that .vaultlint.json allows is allowed here too', 'Unexpected file in the vault root (' not in run()[2])
    for f in ('GEMINI.md', 'README.md', 'Welcome.md'):
        (v / f).unlink()

    finds_file('broken link', 'Broken wikilink', 'wiki/sources/x-page.md', PAGE + '[[no-such-page]]')
    finds_file('empty file', 'Empty (0 byte) file', 'wiki/sources/x-page.md', '')
    finds_file('stray file in the root', 'Unexpected file in the vault root', 'stray.md', 'text')
    finds_file('BOM', 'File starts with a BOM', 'wiki/sources/x-page.md', '', b'\xef\xbb\xbf---\ntype: source\n---\n')
    finds_file('broken characters', 'Broken-character trace', 'wiki/sources/x-page.md', PAGE + 'caf\u00c3\u00a9')
    finds_file('page without frontmatter', 'Wiki page without frontmatter', 'wiki/sources/x-page.md', 'text')
    finds_file('page without type', 'Wiki page without type:', 'wiki/sources/x-page.md', '---\nupdated: 2026-01-01\n---\n')
    finds_file('chat note without privacy', 'Imported chat note without a privacy: field', 'conversations/c/c-note.md', PAGE)
    finds_file('decision without fields', 'Decision page missing a field', 'wiki/decisions/d-page.md', '---\ntype: decision\n---\n')
    finds_file('page missing from the index', 'Wiki page missing from INDEX.md', 'wiki/sources/x-page.md', PAGE)
    finds_file('orphan page', 'Orphan page', 'wiki/sources/x-page.md', PAGE)
    finds_file('canvas with a missing note', 'Canvas points to a missing note', 'board.canvas',
               '{"nodes": [{"type": "file", "file": "gone.md"}]}')
    tomorrow = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
    finds_file('future date', 'Future-dated entry', 'wiki/sources/x-page.md', '---\ntype: source\nupdated: ' + tomorrow + '\n---\n')
    log = (v / 'wiki' / 'log.md').read_text(encoding='utf-8')
    finds('bad log line', 'log.md format', lambda: put('wiki/log.md', log + 'no date here\n'), lambda: put('wiki/log.md', log))
    finds('raw file changed, same size', 'File CHANGED in raw/', lambda: put('raw/notes/a.txt', 'one 2wo'),
          lambda: put('raw/notes/a.txt', 'one two'))
    finds('raw file deleted', 'File DELETED in raw/', lambda: (v / 'raw/notes/a.txt').unlink(), lambda: put('raw/notes/a.txt', 'one two'))
    put('raw/transcripts/ch/video_links.txt', 'x')
    run('--snapshot')
    put('raw/transcripts/ch/video_links.txt', 'changed')
    check('the working files of the YouTube scripts are no evidence', run()[0] == 0)

    put('raw/transcripts/ch/incomplete.txt', '')
    check('an empty incomplete.txt, as after the first listing, is no error', run()[0] == 0)

    # links: every way to write one finds the page
    put('wiki/sources/bread/Bread Basics.md', PAGE)
    put('raw/notes/plan.pdf', 'x')
    put('wiki/sources/links.md', PAGE + '[[Bread Basics]] [[bread/bread basics|bread]] [[wiki/sources/bread/Bread Basics#Top]] '
        '[[sources/bread/Bread Basics.md]] [[plan.pdf]] [[notes/plan.pdf]] [[raw/notes/plan.pdf]] `[[in-code]]`')
    check('links by name, by part of the path and by full path', 'Broken wikilink (' not in run()[2])

    # an index that was split into parts
    index = (v / 'wiki' / 'INDEX.md').read_text(encoding='utf-8')
    put('wiki/INDEX.md', index + '\n[[Sources index]]\n')
    put('wiki/Sources index.md', '---\ntype: index\n---\n[[Bread Basics]] [[sources/links]]\n')
    rep = run()[2]
    check('pages listed in a part of the index count as listed', 'missing from INDEX.md (' not in rep)
    check('a link in a part of the index does not hide an orphan', '- wiki/sources/links.md' in rep.split('## Orphan page')[-1]
          and 'Sources index' not in rep)
    put('wiki/INDEX.md', index)
    check('a part that INDEX.md does not link to does not count', '- wiki/sources/links.md' in run()[2].split('missing from INDEX.md (')[-1])

    # speed: links are looked up in a table; comparing every link with every file was 6 times slower at 3,000 notes.
    # The first run is not timed: a virus scanner may read the new files too.
    for i in range(2000):
        put('wiki/sources/t%d/note-%d.md' % (i % 40, i), PAGE + ' '.join('[[note-%d]]' % ((i * 7 + k * 131) % 2000) for k in range(10)))
    run()
    t = time.time()
    code, out, rep = run()
    seconds = time.time() - t
    check('2,000 notes in under 30 seconds (%.1f)' % seconds, code == 0 and seconds < 30)

print('PASSED' if not fails else 'FAILED: ' + ', '.join(fails))
sys.exit(1 if fails else 0)
