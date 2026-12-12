"""Fail when two mods declare the same csh_ cvar; the duplicate aborts the whole stack (d_main.cpp:1851-1854).
The prefix is split between joshs_arcade_doom, its developer module joshs_arcade_doom_dev, and parry.
Run from the mod directory or E:/M.Doom.   (exit 1 on a collision, 2 on a missing file)"""
import io
import os
import re
import sys

ROOT = r'E:\M.Doom\Addons\CUSTOM'
OWNERS = [
    ('joshs_arcade_doom', os.path.join(ROOT, 'joshs_arcade_doom',
                                       'cvarinfo.txt')),
    ('joshs_arcade_doom_dev', os.path.join(ROOT, 'joshs_arcade_doom_dev',
                                           'cvarinfo.txt')),
    ('parry', os.path.join(ROOT, 'parry', 'CVARINFO')),
]

DECL = re.compile(
    r'^\s*(?:server|user|nosave)(?:\s+(?:noarchive|cheat|latch))*\s+'
    r'(?:bool|int|float|color|string)\s+(csh_\w+)')

declared = {}
dupes = []
counts = {}
for mod, path in OWNERS:
    if not os.path.exists(path):
        print('MISSING  %s' % path)
        sys.exit(2)
    counts[mod] = 0
    for ln, line in enumerate(io.open(path, encoding='utf-8',
                                      errors='replace'), 1):
        if line.lstrip().startswith('//'):
            continue
        m = DECL.match(line)
        if not m:
            continue
        name = m.group(1).lower()
        counts[mod] += 1
        if name in declared:
            dupes.append((name, declared[name], (mod, ln)))
        else:
            declared[name] = (mod, ln)

print('csh_ cvars by owner')
print('=' * 60)
for mod, _ in OWNERS:
    print('  %-22s %d' % (mod, counts[mod]))
print('  %-22s %d' % ('total distinct', len(declared)))
print()

if dupes:
    for name, a, b in dupes:
        print('  FAIL  %s declared twice: %s:%d and %s:%d'
              % (name, a[0], a[1], b[0], b[1]))
    print('\n%d collision(s) - the stack will abort with '
          '"cvar \'...\' already exists"' % len(dupes))
    sys.exit(1)

print('OK - every csh_ cvar has exactly one owner.')
