#!/usr/bin/env python3
"""The example vault uses the same tools, skills and templates as vault-template. This finds a copy that was forgotten."""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
A, B = ROOT / 'vault-template', ROOT / 'examples' / 'filled-vault'
SAME = ['tools', 'skills', 'templates', 'CLAUDE.md', '.vaultlint.json', '.obsidian/graph.json']
ONLY_IN_EXAMPLE = {'tools/raw_manifest.json'}  # the snapshot of the example's own raw/ folder
MAY_DIFFER = {'skills/Rule-map.md'}  # every owner fills in their own rows


def files(base):
    found = set()
    for s in SAME:
        p = base / s
        for f in ([p] if p.is_file() else p.rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                found.add(f.relative_to(base).as_posix())
    return found


def text(p):
    return p.read_bytes().replace(b'\r\n', b'\n')


bad = ['only in vault-template: ' + f for f in sorted(files(A) - files(B))]
bad += ['only in the example: ' + f for f in sorted(files(B) - files(A) - ONLY_IN_EXAMPLE)]
both = sorted(files(A) & files(B))
bad += ['different: ' + f for f in both if f not in MAY_DIFFER and text(A / f) != text(B / f)]
# AGENTS.md may differ only in section 0, which every owner fills in
a, b = (text(x / 'AGENTS.md').split(b'\n## 1. ')[-1] for x in (A, B))
if a != b:
    bad.append('different after section 0: AGENTS.md')
print('\n'.join(bad) if bad else 'PASSED: %d files are the same in both vaults' % (len([f for f in both if f not in MAY_DIFFER]) + 1))
sys.exit(1 if bad else 0)
