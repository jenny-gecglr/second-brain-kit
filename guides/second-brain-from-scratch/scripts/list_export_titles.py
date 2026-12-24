#!/usr/bin/env python3
"""list_export_titles.py: list the conversations inside a chat export zip, and read only the ones you chose.

Step 1 lists titles only, so you SEE the categories before anything is imported.
Step 2 (--read) prints the conversations you decided to TAKE, by their number in that list.
It reads the zip in place. Nothing is written unless you pass --out.

Usage:
  python -I -X utf8 scripts/list_export_titles.py <export.zip> [--out titles.md]
  python -I -X utf8 scripts/list_export_titles.py <export.zip> --read 3,7-9 [--out chosen.md]

Layouts it knows (large exports may be split into conversations-000.json, -001.json ...):
  Claude export   list of {"name", "created_at", "chat_messages": [...]}
  ChatGPT export  list of {"title", "create_time", "mapping": {...}}
If the layout is different, the script says so and stops: it never guesses.
"""
import argparse, datetime, json, re, sys, zipfile


def day(v):
    if v is None:
        return '?'
    if isinstance(v, (int, float)):
        return datetime.datetime.fromtimestamp(v).strftime('%Y-%m-%d')
    return str(v)[:10]


def part_text(content):
    """Text of one message; pictures and files are only named."""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        if 'parts' in content:
            return '\n'.join(filter(None, (part_text(p) for p in content['parts'] or [])))
        return str(content.get('text') or '') or ('[attachment]' if 'asset_pointer' in content else '')
    if isinstance(content, list):
        return '\n'.join(filter(None, (part_text(p) for p in content)))
    return ''


def claude_messages(c):
    for m in c.get('chat_messages') or []:
        yield m.get('sender') or '?', m.get('text') or part_text(m.get('content'))


def chatgpt_messages(c):
    """The branch you last saw: from the current message back to the start."""
    nodes, path, seen = c.get('mapping') or {}, [], set()
    key = c.get('current_node')
    if key not in nodes:
        key = next((k for k in reversed(list(nodes)) if not (nodes[k] or {}).get('children')), None)
    while key in nodes and key not in seen:
        seen.add(key)
        path.append(nodes[key] or {})
        key = path[-1].get('parent')
    for n in reversed(path):
        m = n.get('message') or {}
        role = (m.get('author') or {}).get('role') or '?'
        if role in ('user', 'assistant'):
            yield role, part_text(m.get('content'))


def numbers(spec, last):
    out = []
    for p in spec.split(','):
        m = re.fullmatch(r'\s*(\d+)\s*(?:-\s*(\d+)\s*)?', p)
        if not m:
            raise ValueError('cannot read "' + p + '", use for example 3,7-9')
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if not 1 <= a <= b <= last:
            raise ValueError('"' + p.strip() + '" is outside 1-' + str(last))
        out += [i for i in range(a, b + 1) if i not in out]
    return out


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description='List the conversations in a chat export, or read the chosen ones.')
    ap.add_argument('zip')
    ap.add_argument('--out', help='write to this file instead of the screen')
    ap.add_argument('--read', metavar='NUMBERS', help='print these conversations, for example 3,7-9')
    a = ap.parse_args()
    data = []
    try:
        with zipfile.ZipFile(a.zip) as z:
            names = sorted(n for n in z.namelist() if re.search(r'(^|/)conversations(-\d+)?\.json$', n, re.I))
            if not names:
                print('No conversations.json found in the zip. If the export came as several zips, use the one with '
                      '"conversations" in its name. Files seen:', z.namelist()[:15])
                return 1
            for n in names:
                part = json.loads(z.read(n).decode('utf-8-sig'))
                if not isinstance(part, list):
                    print(n, 'is not a list. Layout unknown, stopping.')
                    return 1
                data += [c for c in part if isinstance(c, dict)]
    except (OSError, zipfile.BadZipFile, ValueError) as e:
        print('Cannot read', a.zip + ':', e)
        return 1
    if not data:
        print('The export holds no conversations.')
        return 1
    if any('chat_messages' in c for c in data):
        kind, title, created, messages = 'Claude', 'name', 'created_at', claude_messages
    elif any('mapping' in c for c in data):
        kind, title, created, messages = 'ChatGPT', 'title', 'create_time', chatgpt_messages
    else:
        print('Layout not recognised. Keys of the first item:', sorted(data[0])[:20])
        return 1

    def name(c):
        return ' '.join(str(c.get(title) or '').split()) or '(untitled)'

    data.sort(key=lambda c: (day(c.get(created)), name(c), str(c.get('uuid') or c.get('id') or '')))
    lines = []
    if a.read:
        try:
            chosen = numbers(a.read, len(data))
        except ValueError as e:
            print('--read:', e)
            return 2
        for i in chosen:
            c = data[i - 1]
            lines += ['# ' + str(i) + '. ' + name(c), day(c.get(created)) + ', ' + kind + ' export', '']
            for who, t in messages(c):
                if t.strip():
                    lines += ['**' + who + ':** ' + t.strip(), '']
        count = len(chosen)
    else:
        lines = ['# ' + kind + ' export: ' + str(len(data)) + ' conversations', '',
                 '| # | date | title | messages |', '|---|---|---|---|']
        for i, c in enumerate(data, 1):
            n = sum(1 for _, t in messages(c) if t.strip())
            lines.append('| ' + str(i) + ' | ' + day(c.get(created)) + ' | ' + name(c).replace('|', '/') + ' | ' + str(n) + ' |')
        count = len(data)
    text = '\n'.join(lines) + '\n'
    if a.out:
        with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
        print('wrote', a.out, '(' + str(count), 'conversations)')
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
