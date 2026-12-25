#!/usr/bin/env python3
r"""parts_check.py: is every part of the source also in the finished work?

READ-ONLY. It compares a parts list with the files it names and changes nothing.

Usage (from the vault root; from another folder give the full path of the list):
  python -I -X utf8 tools/parts_check.py outputs/parts-lists/my-guide.json

The list is written from the SOURCE, before anyone looks at the finished work. Otherwise a forgotten part is missing from both:
  {"product": "outputs/my-guide",
   "parts": [
     {"name": "Backup",     "source": "wiki/rules/backup.md", "file": "guide.md", "find": "restore test"},
     {"name": "My own PCs", "source": "wiki/rules/pcs.md",    "left_out": "private, only for me"}]}
"product" is a folder; "source" and "product" are paths from the vault root, or full paths. "file" is a path inside the product.
"find" is a word or a regular expression; upper and lower case do not matter, and a line break counts as a space.
Write paths with /. Put two backslashes before . + ( ) ? when you mean the character itself, for example "C\\+\\+".

It finds words, not quality: a part can be named and still be explained badly, and a part that is not on the list stays unseen.
Exit code 0: every part is there, 1: something is missing, 2: the list cannot be read. Standard library only (Python 3.8+).
"""
import json, os, re, sys

VAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def problem(part, product):
    """What is wrong with this part, or '' """
    source = str(part.get('source') or '').strip()
    if not source or not os.path.exists(os.path.join(VAULT, source)):
        return 'the source does not exist: ' + (source or '(empty)')
    if 'left_out' in part:
        return '' if str(part['left_out'] or '').strip() else 'left out without a reason'
    if not all(isinstance(part.get(k), str) and part[k].strip() for k in ('file', 'find')):
        return '"file" and "find" are needed and must be text, or "left_out" with a reason'
    path = os.path.join(product, part['file'])
    if not os.path.isfile(path):
        return 'no such file in the product: ' + part['file']
    with open(path, 'rb') as fh:
        body = re.sub(r'\s+', ' ', fh.read().decode('utf-8-sig', errors='replace'))
    try:
        return '' if re.search(part['find'], body, re.I) else 'not found in ' + part['file'] + ': ' + part['find']
    except re.error as e:
        return '"find" is not a valid expression: %s' % e


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        print(__doc__)
        return 2
    try:
        with open(sys.argv[1], encoding='utf-8-sig') as fh:
            data = json.load(fh)
        product, parts = os.path.join(VAULT, data['product']), data['parts']
        if not parts or not all(isinstance(p, dict) for p in parts):
            raise ValueError('"parts" is empty or not a list of parts')
    except (OSError, ValueError, KeyError, TypeError) as e:
        print('Cannot read the parts list: %s: %s' % (type(e).__name__, e))
        return 2
    missing = 0
    for p in parts:
        bad = problem(p, product)
        missing += bool(bad)
        note = bad or ('left out: ' + str(p['left_out']) if 'left_out' in p else p['file'])
        print('%-8s %s | %s' % ('MISSING' if bad else 'ok', p.get('name') or '(no name)', note))
    print('\n%d parts, %d missing' % (len(parts), missing))
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
