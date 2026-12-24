#!/usr/bin/env python3
"""recent_sessions.py: what did the other agent do in this vault?

Lists the last Claude Code and Codex (ChatGPT) sessions that were opened in this
vault, side by side. Nobody has to remember to save a handoff: the next agent runs
this at the start and sees what was discussed, even if it never reached the log.

READ-ONLY. It writes nothing and sends nothing by itself. It reads the session files
that the two apps keep on this PC.

Usage (from the vault root or anywhere):
  python -I -X utf8 tools/recent_sessions.py              # short list
  python -I -X utf8 tools/recent_sessions.py --long       # plus last request, last answer, file path
  python -I -X utf8 tools/recent_sessions.py --days 14 --count 5

Limits: only this PC, only sessions started in this vault folder. Chats on claude.ai,
on chatgpt.com and in the phone apps are not visible here. Codex compresses older
sessions; those are not listed, so a large --days value may miss them.

Private topics: if a session contains one of the words below, or one from
tools/private_words.txt (one per line, # for comments), its text is not printed.
A word list is a help, not a lock. Standard library only (Python 3.8+).
"""
import argparse, datetime, glob, json, os, re, sys

VAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE_WORDS = ['password', 'passcode', 'recovery code', 'api key', 'salary', 'debt', 'loan',
                 'bank account', 'credit card', 'tax return', 'passport', 'diagnosis', 'medical']
SKIP = ('<', '# AGENTS.md', 'Caveat:', '[Request interrupted')


def rows(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            for line in fh:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if isinstance(o, dict):
                    yield o
    except OSError:
        return


def text_of(content):
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ''
    return '\n'.join(str(b.get('text') or '') for b in content if isinstance(b, dict)
                     and b.get('type') in ('text', 'input_text', 'output_text')).strip()


def norm(path):
    path = str(path)
    if path.startswith('\\\\?\\') and path[5:6] == ':':
        path = path[4:]
    return os.path.normcase(os.path.realpath(path)).rstrip('\\/')


def in_vault(cwd):
    if not cwd:
        return False
    a, v = norm(cwd), norm(VAULT)
    return a == v or a.startswith(v + os.sep)


def private_pattern():
    words = list(PRIVATE_WORDS)
    try:
        with open(os.path.join(VAULT, 'tools', 'private_words.txt'), 'rb') as fh:
            raw = fh.read()
    except OSError:
        raw = b''
    try:  # Notepad and PowerShell save in different encodings
        text = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('mbcs' if os.name == 'nt' else 'latin-1', errors='replace')
    words += [w.strip() for w in text.splitlines() if w.strip() and not w.lstrip().startswith('#')]
    # matches from the start of a word, so "loan" also hides "loans"
    return re.compile('|'.join(r'(?<!\w)' + re.escape(w) for w in words), re.I)


def claude_session(path):
    asked, answer, title, cwd, every = [], '', '', '', []
    for o in rows(path):
        cwd = cwd or o.get('cwd') or ''
        if cwd and not in_vault(cwd):
            return None
        title = o.get('customTitle') or o.get('aiTitle') or title
        if o.get('type') not in ('user', 'assistant') or o.get('isSidechain') or o.get('isMeta') \
                or o.get('isCompactSummary'):
            continue
        t = text_of((o.get('message') or {}).get('content'))
        every.append(t)
        if not t or t.startswith(SKIP):
            continue
        if o['type'] == 'user':
            asked.append(t)
        else:
            answer = t
    return (title, asked, answer, every) if asked and cwd else None


def codex_session(path, names):
    asked, answer, sid, seen, every = [], '', '', False, []
    for o in rows(path):
        p = o.get('payload')
        if not isinstance(p, dict):
            continue
        if o.get('type') == 'session_meta':
            if isinstance(p.get('source'), dict) or not in_vault(p.get('cwd')):
                return None  # a sub-agent, or another folder
            sid, seen = p.get('id') or '', True
        elif o.get('type') == 'response_item' and p.get('type') == 'message':
            t = text_of(p.get('content'))
            if not t or t.startswith(SKIP):
                continue
            every.append(t)
            if p.get('role') == 'user':
                asked.append(t)
            elif p.get('role') == 'assistant':
                answer = t
    return (names.get(sid) or '', asked, answer, every) if asked and seen else None


def short(t, n):
    t = ' '.join(t.split())
    return t if len(t) <= n else t[:n].rstrip() + '...'


def main():
    ap = argparse.ArgumentParser(description='Last Claude Code and Codex sessions in this vault (read-only).')
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--count', type=int, default=3, help='sessions per agent')
    ap.add_argument('--long', action='store_true', help='last request, last answer and file path')
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass
    home = os.path.expanduser('~')
    claude = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(home, '.claude')
    codex = os.environ.get('CODEX_HOME') or os.path.join(home, '.codex')
    names = {str(o.get('id')): o.get('thread_name') for o in rows(os.path.join(codex, 'session_index.jsonl'))}

    found = [('Claude', p) for p in glob.glob(os.path.join(glob.escape(claude), 'projects', '*', '*.jsonl'))]
    found += [('Codex', p) for p in
              glob.glob(os.path.join(glob.escape(codex), 'sessions', '**', '*.jsonl'), recursive=True)]
    oldest = datetime.datetime.now().timestamp() - a.days * 86400
    dated = []
    for who, p in found:
        try:
            dated.append((os.path.getmtime(p), who, p))
        except OSError:
            continue
    hide, shown = private_pattern(), {'Claude': 0, 'Codex': 0}
    for when, who, path in sorted(dated, reverse=True):
        if when < oldest:
            break
        if shown[who] >= a.count:  # each agent has its own places, one cannot push the other out
            continue
        try:
            s = claude_session(path) if who == 'Claude' else codex_session(path, names)
        except (AttributeError, TypeError, ValueError):
            continue  # a file in a layout this script does not know
        if not s:
            continue
        title, asked, answer, every = s
        title = str(title)
        shown[who] += 1
        if hide.search('\n'.join([title] + every)):
            line = '(private topic, text not shown)'
        else:
            line = short(title or asked[0], 60)
            if a.long:
                line += '\n   last request: ' + short(asked[-1], 160)
                line += '\n   last answer : ' + (short(answer, 300) or '(no written answer)')
                line += '\n   file        : ' + path
        print(datetime.datetime.fromtimestamp(when).strftime('%Y-%m-%d %H:%M') + ' | ' + who + ' | ' + line)
    print('SESSIONS: Claude %d | Codex %d | last %d days%s'
          % (shown['Claude'], shown['Codex'], a.days, '' if a.long else ' | details: --long'))


if __name__ == '__main__':
    main()
