#!/usr/bin/env python3
"""Self-test for vault-template/tools/rule_reminder.py and parts_check.py, on an invented vault in a temporary folder."""
import json, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
fails = []


def check(name, ok):
    print(('ok    ' if ok else 'FAIL  ') + name)
    if not ok:
        fails.append(name)


def run(vault, tool, *args, stdin=''):
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(vault / 'tools' / tool), *map(str, args)],
                       input=stdin.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode, r.stdout.decode('utf-8')


with tempfile.TemporaryDirectory() as tmp:
    v = pathlib.Path(tmp) / 'My Vault'
    for d in ('tools', 'skills', 'wiki/rules', 'outputs/guide'):
        (v / d).mkdir(parents=True)
    for t in ('rule_reminder.py', 'parts_check.py'):
        shutil.copy(ROOT / 'vault-template' / 'tools' / t, v / 'tools')
    template = (ROOT / 'vault-template' / 'skills' / 'Rule-map.md').read_text(encoding='utf-8')
    rmap = v / 'skills' / 'Rule-map.md'

    code, out = run(v, 'rule_reminder.py', '--check')
    check('no map: said, exit 1', code == 1 and 'No rule map' in out)
    code, out = run(v, 'rule_reminder.py', '--hook', stdin=json.dumps({'prompt': 'hello'}))
    check('hook without a map: exit 0', code == 0)
    rmap.write_text(template, encoding='utf-8')
    code, out = run(v, 'rule_reminder.py', '--check')
    check('the empty map of the template is OK', code == 0 and out.startswith('OK'))

    (v / 'wiki/rules/title-rules.md').write_text('---\ntype: rule\n---\nShort titles.\n', encoding='utf-8')
    (v / 'wiki/rules/old.md').write_text('---\ntype: rule\nstatus: superseded\n---\nOld.\n', encoding='utf-8')
    code, out = run(v, 'rule_reminder.py', '--check')
    check('a rule on no row is found, a superseded one is not', code == 1 and 'NOT ON THE MAP  wiki/rules/title-rules.md' in out and 'old.md' not in out)
    rmap.write_text(template + '| Write a title | title, título | `wiki/rules/title-rules.md` |\n', encoding='utf-8')
    check('mapped: OK', run(v, 'rule_reminder.py', '--check')[0] == 0)
    check('a word is found, also in the plural', 'wiki/rules/title-rules.md' in run(v, 'rule_reminder.py', 'Write three Titles')[1])
    check('a part inside another word is not a match', 'No row' in run(v, 'rule_reminder.py', 'read the subtitle')[1])
    code, out = run(v, 'rule_reminder.py', '--hook', stdin=json.dumps({'prompt': 'escreva um título'}, ensure_ascii=False))
    check('hook: names the page, exit 0', code == 0 and 'title-rules.md' in out)
    code, out = run(v, 'rule_reminder.py', '--hook', stdin=json.dumps({'prompt': 'good morning'}))
    check('hook: silent when nothing fits', code == 0 and out == '')
    check('hook: broken input does not block', run(v, 'rule_reminder.py', '--hook', stdin='{')[0] == 0)
    good_row = '| Write a title | title | `wiki/rules/title-rules.md` |\n'
    rmap.write_text(template + '| Write a title | "blog post", `film`, *ba\u015fl\u0131k* | `wiki/rules/title-rules.md` |\n', encoding='utf-8')
    check('words in quotes or backticks work', all('title-rules.md' in run(v, 'rule_reminder.py', m)[1] for m in ('a blog post', 'my film')))
    check('Turkish capital letters are found', 'title-rules.md' in run(v, 'rule_reminder.py', 'BA\u015eLIK YAZ')[1])
    rmap.write_text(template + good_row.replace('| title |', '|  |'), encoding='utf-8')
    check('a row without words is reported', 'NO WORDS' in run(v, 'rule_reminder.py', '--check')[1])
    rmap.write_text(template + good_row + good_row.replace('| title |', '| title | extra |'), encoding='utf-8')
    check('a row with four columns is reported', 'ROW NOT READ' in run(v, 'rule_reminder.py', '--check')[1])
    (v / 'wiki/rules/title-rules.md').unlink()
    code, out = run(v, 'rule_reminder.py', '--check')
    check('a row whose page is gone is found', code == 1 and 'MISSING PAGE' in out)

    (v / 'wiki/rules/backup.md').write_text('Backup.\n', encoding='utf-8')
    (v / 'outputs/guide/guide.md').write_text('# Guide\nRun the Restore Test.\n', encoding='utf-8')
    lst = v / 'outputs' / 'list.json'

    def parts(*items):
        lst.write_text(json.dumps({'product': 'outputs/guide', 'parts': list(items)}), encoding='utf-8')
        return run(v, 'parts_check.py', lst)

    good = {'name': 'Backup', 'source': 'wiki/rules/backup.md', 'file': 'guide.md', 'find': 'restore test'}
    out_ok = {'name': 'Mine', 'source': 'wiki/rules/backup.md', 'left_out': 'private'}
    code, out = parts(good, out_ok)
    check('all parts there', code == 0 and '2 parts, 0 missing' in out)
    check('a missing part is found', parts(good, dict(good, find='phone'))[0] == 1)
    (v / 'outputs/guide/wrapped.md').write_text('Run the restore\r\ntest.', encoding='utf-8')
    check('a phrase over a line break is found', parts(dict(good, file='wrapped.md'))[0] == 0)
    code, out = parts(dict(good, find=2026))
    check('"find" that is not text is reported', code == 1 and 'must be text' in out)
    check('left out without a reason', parts(dict(out_ok, left_out=' '))[0] == 1)
    check('a source that does not exist', parts(dict(good, source='wiki/rules/none.md'))[0] == 1)
    check('a file that does not exist', parts(dict(good, file='none.md'))[0] == 1)
    check('a broken expression is reported', parts(dict(good, find='('))[0] == 1)
    check('an empty list is not a pass', parts()[0] == 2)
    lst.write_text('{', encoding='utf-8')
    check('a broken list: exit 2', run(v, 'parts_check.py', lst)[0] == 2)

example = ROOT / 'examples' / 'filled-vault'
check('the rule map of the example is complete', run(example, 'rule_reminder.py', '--check')[0] == 0)
print('PASSED' if not fails else 'FAILED: ' + ', '.join(fails))
sys.exit(1 if fails else 0)
