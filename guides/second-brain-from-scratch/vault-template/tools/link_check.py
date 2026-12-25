#!/usr/bin/env python3
"""link_check.py: which notes are not connected yet?

READ-ONLY. It prints a list and changes nothing. The agent turns the list into
proposals, the owner approves, then the links are written.

Usage (from the vault root or anywhere):
  python -I -X utf8 tools/link_check.py

It looks at the notes in wiki/ and conversations/ (not at log.md, INDEX.md and other pages
with `type: index`, because a line in an index does not connect a note to its topic) and reports:
  ALONE    no other note links to it and it links to no other note
  NO HUB   no hub page is linked with it in both directions
           (a hub is a page that is linked both ways with two or more notes)
  ONE WAY  the note has no hub yet: a hub links to it, but it does not link back
  ISLAND   a group of notes is linked inside, but has no path to the top page
           (wiki/syntheses/my-second-brain, or the largest group if there is no top page)
  MENTION  a note names another note in its text, but does not link to it
Code blocks and frontmatter do not count as text. Exit code 0: nothing found, 1: something found.
It compares names and links, not meaning, so it cannot tell a good hub page from a poor one. Standard library only (Python 3.8+).
"""
import collections, os, re, sys, unicodedata

VAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDERS = ('wiki', 'conversations')
NOT_NOTES = {'wiki/index.md', 'wiki/log.md'}
TOP = 'wiki/syntheses/my-second-brain'  # the top page that joins all main hubs
EXEMPT = {'wiki/tools/vault-doctor', TOP}  # these two come with the kit


def load():
    notes = {}
    for top in FOLDERS:
        for folder, subs, files in os.walk(os.path.join(VAULT, top)):
            subs[:] = [s for s in subs if not s.startswith('.')]
            for f in files:
                path = os.path.join(folder, f)
                rel = os.path.relpath(path, VAULT).replace(os.sep, '/')
                if f.lower().endswith('.md') and rel.lower() not in NOT_NOTES:
                    with open(path, 'rb') as fh:
                        body = fh.read().decode('utf-8-sig', errors='replace').replace('\r\n', '\n')
                    head = re.match(r'---\n(.*?)\n---', body, flags=re.S)
                    if head and re.search(r'(?m)^type:\s*["\']?index\b', head.group(1)):
                        continue
                    # an accent can be stored in two ways; use one, so names and links match
                    notes[unicodedata.normalize('NFC', rel[:-3])] = unicodedata.normalize('NFC', body)
    return notes


def words(name):
    return re.sub(r'[\s_-]+', ' ', name).strip().lower()


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass
    notes = load()
    by_name = collections.defaultdict(list)
    for n in notes:
        by_name[n.rsplit('/', 1)[-1].lower()].append(n)

    def resolve(target, source):
        t = re.split(r'[|#^]', target.replace('\\|', '|'), maxsplit=1)[0].strip().strip('/').lower()
        t = t[:-3] if t.endswith('.md') else t
        if not t:
            return None
        hits = [n for n in by_name.get(t.rsplit('/', 1)[-1], []) if ('/' + n.lower()).endswith('/' + t)]
        if len(hits) > 1:  # same name twice: prefer the note in the same folder
            near = [n for n in hits if n.rsplit('/', 1)[0] == source.rsplit('/', 1)[0]]
            hits = near or hits
        return hits[0] if hits else None

    out, text = {}, {}
    for n, raw in notes.items():
        t = re.sub(r'(```|~~~).*?\1', ' ', raw, flags=re.S)
        t = re.sub(r'`[^`\n]*`', ' ', t)
        out[n] = {r for r in (resolve(m, n) for m in re.findall(r'\[\[([^\[\]]+)\]\]', t)) if r and r != n}
        t = re.sub(r'\A---\n.*?\n---(\n|\Z)', ' ', t, flags=re.S)
        text[n] = re.findall(r'\w+', re.sub(r'\[\[[^\[\]]*\]\]', ' ', t).lower())
    into = collections.defaultdict(set)
    for n, targets in out.items():
        for t in targets:
            into[t].add(n)
    both = {n: out[n] & into[n] for n in notes}
    hubs = {n for n in notes if len(both[n]) >= 2}

    found = []
    for n in sorted(set(notes) - EXEMPT):
        if not out[n] and not into[n]:
            found.append(('ALONE', n, ''))
        elif n not in hubs and not both[n] & hubs:
            near = sorted((into[n] & hubs) - out[n], key=lambda h: (-len(both[h]), h))
            if near:
                found.append(('ONE WAY', n, 'add a link back to ' + near[0]))
            else:
                found.append(('NO HUB', n, ''))
    groups, left = [], set(notes)
    while left:
        group, todo = set(), [min(left)]
        while todo:
            n = todo.pop()
            if n not in group:
                group.add(n)
                todo += (out[n] | into[n]) - group
        groups.append(group)
        left -= group
    groups.sort(key=lambda g: (TOP not in g, -len(g), min(g)))
    for g in groups[1:]:
        if len(g) > 1 and not g <= EXEMPT:
            n = min(g, key=lambda m: (-len(both[m]), m))
            found.append(('ISLAND', n, '%d notes with no path to the top page' % len(g)))
    # one short word ("tools") would match everywhere, so a name needs two words
    names = collections.defaultdict(list)
    for m in sorted(notes):
        parts = tuple(re.findall(r'\w+', words(m.rsplit('/', 1)[-1])))
        if len(parts) > 1:
            names[parts].append(m)
    sizes = sorted({len(p) for p in names})
    for n in sorted(notes):
        t = text[n]
        seen = {m for size in sizes for i in range(len(t) - size + 1) for m in names.get(tuple(t[i:i + size]), ())}
        for m in sorted(seen - out[n] - {n}):
            found.append(('MENTION', n, 'names ' + m))
    for kind, n, why in sorted(found, key=lambda x: ('ALONE', 'ISLAND', 'NO HUB', 'ONE WAY', 'MENTION').index(x[0])):
        print('%-8s %s%s' % (kind, n, ' | ' + why if why else ''))
    c = collections.Counter(k for k, _, _ in found)
    print('LINK CHECK: %d notes | ALONE %d | ISLAND %d | NO HUB %d | ONE WAY %d | MENTION %d'
          % (len(notes), c['ALONE'], c['ISLAND'], c['NO HUB'], c['ONE WAY'], c['MENTION']))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
