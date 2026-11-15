"""One owner per csh_ cvar, across every mod that declares the prefix.

Two mods declaring one name is a hard load abort - d_main.cpp:1851-1854,
`sc.ScriptError("cvar '%s' already exists")` - so the whole stack fails to
start, not just the second mod. The counter system lives in parry_cancel and
keeps its csh_ names, which leaves the prefix split across two pk3s with
nothing checking the seam.

Run from the mod directory or from E:/M.Doom.
"""
import io
import os
import re
import sys

ROOT = r'E:\M.Doom\Addons\CUSTOM'
OWNERS = [
    ('joshs_arcade_doom', os.path.join(ROOT, 'joshs_arcade_doom',
                                       'cvarinfo.txt')),
    ('parry_cancel', os.path.join(ROOT, 'parry_cancel', 'CVARINFO')),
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
