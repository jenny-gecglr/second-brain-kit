#!/usr/bin/env python3
"""Self-test for vault-template/tools/recent_sessions.py, on invented session files in a temporary folder."""
import json, os, pathlib, shutil, subprocess, sys, tempfile, time

TOOL = pathlib.Path(__file__).resolve().parent.parent / 'vault-template' / 'tools' / 'recent_sessions.py'
fails = []


def check(name, ok):
    print(('ok    ' if ok else 'FAIL  ') + name)
    if not ok:
        fails.append(name)


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    vault, other = tmp / 'My Vault', tmp / 'My Vault 2'
    (vault / 'tools').mkdir(parents=True); (vault / 'wiki').mkdir(); other.mkdir()
    shutil.copy(TOOL, vault / 'tools')
    (vault / 'tools' / 'private_words.txt').write_text('# my words\nproject falcon\n', encoding='utf-8')
    cl, cx = tmp / 'claude', tmp / 'codex'
    now = time.time()

    def write(path, items, age=0):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\n'.join(i if isinstance(i, str) else json.dumps(i) for i in items), encoding='utf-8')
        os.utime(path, (now - age, now - age))

    def claude(name, cwd, ask, answer, age=0, **extra):
        write(cl / 'projects' / 'p' / (name + '.jsonl'), ['not json', '[1]',
              {'type': 'user', 'cwd': str(cwd), 'message': {'content': ask}, **extra},
              {'type': 'assistant', 'cwd': str(cwd), 'message': {'content': [{'type': 'text', 'text': answer}]}}], age)

    def codex(name, cwd, ask, answer, age=0, source='cli'):
        msg = lambda role, kind, t: {'type': 'response_item', 'payload': {
            'type': 'message', 'role': role, 'content': [{'type': kind, 'text': t}]}}
        write(cx / 'sessions' / '2026' / '01' / (name + '.jsonl'), [
              {'type': 'session_meta', 'payload': {'id': name, 'cwd': str(cwd), 'source': source}},
              msg('user', 'input_text', '# AGENTS.md instructions'), msg('user', 'input_text', ask),
              msg('assistant', 'output_text', answer)], age)

    def run(*args):
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cl), CODEX_HOME=str(cx))
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(vault / 'tools' / 'recent_sessions.py'), *args],
                           env=env, capture_output=True, encoding='utf-8')
        return r.returncode, r.stdout

    code, out = run()
    check('no session files: exit 0 and zero counts', code == 0 and 'Claude 0 | Codex 0' in out)

    claude('a', vault, 'Plan the soup notes', 'Soup plan is ready', 10)
    claude('sub', vault / 'wiki', 'Opened in a subfolder', 'yes', 20)
    claude('b', other, 'Other folder claude', 'no', 5)
    claude('side', vault, 'Side chain text', 'no', 5, isSidechain=True)
    claude('old', vault, 'Very old request', 'no', 30 * 86400)
    codex('c', vault, 'Check the bread page', 'Bread page checked', 15)
    codex('d', other, 'Other folder codex', 'no', 5)
    codex('e', vault, 'Sub agent text', 'no', 5, source={'subagent': 'x'})
    before = sorted((str(p), p.stat().st_mtime_ns) for p in tmp.rglob('*') if p.is_file())
    code, out = run()
    check('both agents are listed', 'Claude | Plan the soup notes' in out and 'Codex | Check the bread page' in out)
    check('subfolder of the vault counts', 'Opened in a subfolder' in out)
    check('other folders are left out, also with a similar name', 'Other folder' not in out)
    check('sub-agents are left out', 'Sub agent' not in out and 'Side chain' not in out)
    check('older sessions are left out', 'Very old' not in out)
    check('--days brings them back', 'Very old' in run('--days', '60')[1])
    check('short list has no answers', 'Soup plan is ready' not in out)
    out = run('--long')[1]
    check('--long shows request and answer', 'last answer : Soup plan is ready' in out and 'last request: Check the bread' in out)
    check('files are not changed', before == sorted((str(p), p.stat().st_mtime_ns) for p in tmp.rglob('*') if p.is_file()))

    claude('f', vault, 'What is my SALARY this year', 'secret number 1', 1)
    codex('g', vault, 'Hello there', 'Project Falcon secret 2', 1)
    out = run('--long')[1]
    check('built-in private word hides the text', 'SALARY' not in out and 'secret number' not in out)
    check('own private word hides the text, also in the answer', 'secret 2' not in out and 'Hello there' not in out)
    check('hidden sessions still show as a line', out.count('(private topic, text not shown)') == 2)

    p = cl / 'projects' / 'p' / 'h.jsonl'
    write(p, [{'type': 'user', 'cwd': str(vault), 'message': {'content': 'Plain question'}},
              {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Your debt is 5'}]}},
              {'type': 'user', 'message': {'content': 'Thanks a lot'}},
              {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Welcome'}]}}], 1)
    check('private word in an earlier answer hides the text', 'Plain question' not in run('--long', '--count', '9')[1])
    write(cl / 'projects' / 'p' / 'odd.jsonl', [{'type': 'user', 'cwd': str(vault), 'message': 'odd'}], 1)
    check('a file in an unknown layout does not stop the list', run()[0] == 0)
    words = vault / 'tools' / 'private_words.txt'
    for enc in ('utf-16', 'cp1252'):
        words.write_bytes('caf\u00e9 plan\nproject falcon\n'.encode(enc))
        code, out = run('--long')
        check('private words saved as ' + enc, code == 0 and 'secret 2' not in out)

    for i in range(5):
        claude('many%d' % i, vault, 'Many %d' % i, 'x', 0)
    out = run('--count', '2')[1]
    check('one agent cannot push the other out', out.count('| Claude |') == 2 and '| Codex |' in out)
    (cx / 'session_index.jsonl').write_text(json.dumps({'id': 'c', 'thread_name': 'Bread review'}), encoding='utf-8')
    check('Codex chat name is used when there is one', 'Codex | Bread review' in run()[1])

print('SELFTEST ' + ('OK' if not fails else 'FAILED: %d' % len(fails)))
sys.exit(1 if fails else 0)
