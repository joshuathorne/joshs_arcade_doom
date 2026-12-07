"""Fail when a menu names a $ID missing from LANGUAGE, or a LANGUAGE id is unreferenced.
Checks the lump's commonest prefix only; other prefixes belong to other mods (DAMNUM_TYPECOLOR_* is read by DamNums).
Run: python tools/audit_strings.py   (exit 1 on a failure, 2 on a missing or empty lump)"""
import collections
import io
import os
import re
import sys

SKIP_DIRS = {'.git', 'tools', '__pycache__'}

# Resolved from this file, so the audit runs from any directory.
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(MOD)

lang = None
for f in sorted(os.listdir('.')):
    if os.path.isfile(f) and os.path.splitext(f)[0].lower() == 'language':
        lang = f
        break
if lang is None:
    print('no LANGUAGE lump beside %s' % MOD)
    sys.exit(2)


def read(p):
    return io.open(p, encoding='utf-8', errors='replace').read()


ids = re.findall(r'(?m)^\s*([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\s*=', read(lang))
if not ids:
    print('%s defines no ids' % lang)
    sys.exit(2)
prefix = collections.Counter(i.split('_')[0] for i in ids).most_common(1)[0][0]
have = {i for i in ids if i.split('_')[0] == prefix}

text = ''
for dirpath, dirnames, filenames in os.walk('.'):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    for f in filenames:
        p = os.path.join(dirpath, f)
        if os.path.abspath(p) == os.path.abspath(lang):
            continue
        if f.lower().endswith(('.png', '.wav', '.ogg', '.pk3', '.wad',
                               '.lmp', '.pyc')):
            continue
        text += read(p)

used = set(re.findall(r'\$(' + prefix + r'_\w+)', text))

print('%s: %s_* ids used %d, defined %d'
      % (lang, prefix, len(used), len(have)))
fails = ['NAMES A MISSING STRING:    %s' % n for n in sorted(used - have)]
fails += ['STRING NOTHING REFERENCES: %s' % n for n in sorted(have - used)]

if fails:
    print()
    for f in fails:
        print('  FAIL  ' + f)
    print('\n%d failure(s)' % len(fails))
    sys.exit(1)
print('\nOK - every %s_ menu string resolves, and none is stranded.' % prefix)
