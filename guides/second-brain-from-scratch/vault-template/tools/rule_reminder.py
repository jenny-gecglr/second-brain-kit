#!/usr/bin/env python3
"""rule_reminder.py: which rule pages belong to this job?

READ-ONLY. It reads the table in skills/Rule-map.md and changes nothing.

Usage:
  python -I -X utf8 tools/rule_reminder.py "write a title for my video"   names the rule pages to open for that job
  python -I -X utf8 tools/rule_reminder.py --check                        rule pages on no row, rows whose page is missing, rows that cannot work
  python -I -X utf8 tools/rule_reminder.py --hook                         for a Claude Code UserPromptSubmit hook (docs, chapter 11)

A row matches when the message contains one of its words at the start of a word: "title" also finds "titles".
It finds words, not meaning, and it cannot tell whether a rule was followed well.
--check looks at every page in wiki/rules/ except hubs, indexes and superseded or archived pages.
Exit code: --check gives 1 when something was found; everything else gives 0, so the script itself never stops your message.
Standard library only (Python 3.8+).
"""
import json, os, re, sys

VAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(VAULT, 'skills', 'Rule-map.md')


def text(path):
    with open(path, 'rb') as fh:
        return fh.read().decode('utf-8-sig', errors='replace').replace('\r\n', '\n')


def plain(s):
    """lower case, with one form for the Turkish letters whose capitals differ from English"""
    return s.replace('\u0130', 'i').replace('I', 'i').lower().replace('\u0131', 'i')


def rows(unread=None):
    """[(job, [words], [pages])] from the table; the header and the ruler are skipped, broken rows go to `unread`"""
    found = []
    for line in re.sub(r'```.*?```', '', text(MAP), flags=re.S).split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not line.strip().startswith('|'):
            continue
        if len(cells) != 3:
            if unread is not None and ('.md' in line or '[[' in line):
                unread.append(line.strip())
            continue
        pages = re.findall(r'`([^`]+\.md)`', cells[2])
        if pages:
            words = [plain(w.strip(' \t"\'`*')) for w in cells[1].split(',')]
            found.append((cells[0], [w for w in words if w], pages))
        elif unread is not None and ('.md' in cells[2] or '[[' in cells[2]):
            unread.append(line.strip())
    return found


def remind(message):
    low = plain(message)
    hits = [(job, pages) for job, words, pages in rows()
            if any(re.search(r'(?<!\w)' + re.escape(w), low) for w in words)]
    if not hits:
        return ''
    pages = list(dict.fromkeys(p for _, ps in hits for p in ps))
    return ('Rule map: this looks like: ' + ', '.join(job for job, _ in hits) + '.\n'
            'Open these rule pages before you start:\n' + '\n'.join('- ' + p for p in pages) + '\n'
            'When the job is done, write one line "Rules checked:" with each rule and whether it was followed.')


def check():
    unread = []
    table = rows(unread)
    listed = [(job, p.replace('\\', '/')) for job, _, pages in table for p in pages]
    bad = ['ROW NOT READ  %s (3 columns are needed, pages in backticks)' % r for r in unread]
    bad += ['NO WORDS  (job: %s)' % job for job, words, _ in table if not words]
    bad += ['MISSING PAGE  %s (job: %s)' % (p, job) for job, p in listed if not os.path.isfile(os.path.join(VAULT, p))]
    on_map = {p.lower() for _, p in listed}
    for folder, subs, files in os.walk(os.path.join(VAULT, 'wiki', 'rules')):
        for f in sorted(files):
            rel = os.path.relpath(os.path.join(folder, f), VAULT).replace(os.sep, '/')
            if f.lower().endswith('.md') and rel.lower() not in on_map:
                head = re.match(r'---\n(.*?)\n---', text(os.path.join(folder, f)), flags=re.S)
                head = head.group(1) if head else ''
                if not re.search(r'(?m)^(type:\s*["\']?(index|synthesis)|status:\s*["\']?(superseded|archived))\b', head):
                    bad.append('NOT ON THE MAP  ' + rel)
    return bad


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass
    args = sys.argv[1:]
    if args == ['--hook']:
        try:
            out = remind(json.loads(sys.stdin.buffer.read().decode('utf-8-sig')).get('prompt') or '')
            if out:
                print(out)
        except Exception as e:  # a reminder must never block the owner's message
            print('rule_reminder.py could not read the rule map: %s' % e)
        return 0
    if not os.path.isfile(MAP):
        print('No rule map yet: skills/Rule-map.md')
        return 1 if args == ['--check'] else 0
    if args == ['--check']:
        bad = check()
        print('\n'.join(bad) if bad else 'OK: every rule page is on the map and every page on the map exists')
        return 1 if bad else 0
    if not args or args[0].startswith('-'):
        print(__doc__)
        return 0
    print(remind(' '.join(args)) or 'No row of the rule map matches.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
