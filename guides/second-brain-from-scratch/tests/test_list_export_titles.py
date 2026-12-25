#!/usr/bin/env python3
"""Self-test for vault-template/scripts/list_export_titles.py, on invented exports in a temporary folder."""
import json, pathlib, subprocess, sys, tempfile, zipfile

TOOL = pathlib.Path(__file__).resolve().parent.parent / 'vault-template' / 'scripts' / 'list_export_titles.py'
fails = []


def check(name, ok):
    print(('ok    ' if ok else 'FAIL  ') + name)
    if not ok:
        fails.append(name)


def run(*args):
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(TOOL), *map(str, args)], capture_output=True, encoding='utf-8')
    return r.returncode, r.stdout


def gpt(title, when, *texts):
    nodes, parent = {}, None
    for i, t in enumerate(texts):
        k = 'n%d' % i
        nodes[k] = {'parent': parent, 'children': [], 'message': {'author': {'role': ('user', 'assistant')[i % 2]},
                    'content': {'content_type': 'text', 'parts': [t]}}}
        if parent:
            nodes[parent]['children'].append(k)
        parent = k
    nodes['other'] = {'parent': 'n0', 'children': [], 'message': {'author': {'role': 'assistant'}, 'content': {'parts': ['old branch']}}}
    return {'title': title, 'create_time': when, 'mapping': nodes, 'current_node': parent}


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)

    def pack(name, files):
        with zipfile.ZipFile(tmp / name, 'w') as z:
            for n, d in files.items():
                z.writestr(n, json.dumps(d))
        return tmp / name

    claude = pack('claude.zip', {'conversations.json': [
        {'name': 'Second | chat', 'created_at': '2026-02-02T10:00:00Z', 'chat_messages': [{'sender': 'human', 'text': 'secret two'}]},
        {'name': 'First chat', 'created_at': '2026-01-01T10:00:00Z', 'chat_messages': [
            {'sender': 'human', 'text': 'hello'}, {'sender': 'assistant', 'text': '', 'content': [{'type': 'text', 'text': 'from blocks'}]}]}]})
    code, out = run(claude)
    check('Claude: sorted by date, titles only', code == 0 and '| 1 | 2026-01-01 | First chat | 2 |' in out and 'secret' not in out)
    code, out = run(claude, '--read', '1')
    check('Claude: reads only the chosen chat', 'from blocks' in out and 'secret two' not in out)
    split = pack('gpt.zip', {'a/conversations-000.json': [gpt('Bread', 1767265200, 'q1', 'a1')],
                             'a/conversations-001.json': [gpt('Soup', 1769943600, 'q2', 'a2')], 'a/user.json': {}})
    code, out = run(split)
    check('ChatGPT: split files are joined', '2 conversations' in out and 'Bread' in out and 'Soup' in out)
    out = run(split, '--read', '1-2')[1]
    check('ChatGPT: reads the current branch in order', out.index('q1') < out.index('a1') < out.index('q2') and 'old branch' not in out)
    check('a wrong number is refused', run(split, '--read', '9')[0] == 2)
    check('--out writes the file', run(split, '--out', tmp / 't.md')[0] == 0 and 'Bread' in (tmp / 't.md').read_text(encoding='utf-8'))
    code, out = run(pack('x.zip', {'projects/a.json': {}}))
    check('a zip without conversations says so', code == 1 and 'No conversations.json' in out)
    code, out = run(pack('y.zip', {'conversations.json': [{'foo': 1}]}))
    check('an unknown layout stops', code == 1 and 'not recognised' in out)

print('SELFTEST ' + ('OK' if not fails else 'FAILED: %d' % len(fails)))
sys.exit(1 if fails else 0)
