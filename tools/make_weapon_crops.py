#!/usr/bin/env python3
"""Generate csh_weapon_crops.txt - the ARMORY card's framing box per weapon.

WHY A GENERATOR AND NOT A TABLE OF NUMBERS
------------------------------------------
PB's first-person weapon frames are SCREEN CANVASES, not object-centred art:
median 421x200, up to 640x426, with the weapon itself filling only 14-24% of
it. Measured 2026-11-15:

    SH0DA0 (pump shotgun)  320x200  alpha bbox (73,70)-(179,200)   21.5%
    R008D0 (railgun)       427x200  alpha bbox (134,109)-(271,200) 14.6%

So drawing a frame fitted to a panel wastes three quarters of the panel - and
a live capture of the finished card showed exactly that: the DMR rendered
correctly and occupied about a twentieth of the glass.

WHICH FRAMES THE BOX COMES FROM - MEASURED TWICE, WRONG THE FIRST TIME
----------------------------------------------------------------------
Not every frame. The first version unioned every chain and was measured
useless: PB_DMR came out 0,0,416x200 - the whole 427x200 canvas - because a
reload animation swings the gun across the entire frame. A box that contains
everything frames nothing.

And not per frame either: the railgun's own frames bbox to (68,136,389,200)
and (134,109,271,200), so a per-frame crop re-centres on every frame and the
weapon leaps about while the chain plays.

So there is ONE BOX PER PHASE. Stable within a chain, which is what the
jitter measurement was about; a change of framing when the phase changes reads
as a deliberate cut rather than as jitter, the way a camera cuts between
setups.

A READY-only box was tried first and is wrong for the same reason the merged
one was, in the other direction: it frames the rest pose correctly and the
FIRE, ALT-FIRE and RELOAD frames then fall outside it entirely. Captured live
- the card sat on ALT-FIRE with an empty glass.

Measured subject fill, over 19 PB weapons:

    per phase                      tight, and every phase visible
    READY-only, applied to all     other phases fall outside the box
    all phases merged              77.1% of the canvas - frames nothing

A SECOND reason, and it is correctness rather than taste: a chain's frames do
not all share a canvas size, and two bboxes measured on different canvases are
in different coordinate spaces, so unioning them is meaningless. Measured:

    READY chain with mixed canvas sizes    3 of 19
    all phases with mixed canvas sizes    13 of 19

So the union is taken over the MODAL canvas size only and frames on any other
are skipped - which for READY discards a handful of frames on three weapons
(the chainsaw, the chex rifle and the fists) and nothing at all on the other
sixteen.

WHY IT IS SPLIT IN TWO
----------------------
A crop has to come from pixels and ZScript cannot read a pixel. Python can -
but Python cannot resolve a ZScript state chain, which is what decides which
frames a weapon shows. So the seam is exactly there:

    1. E:/tmp/crop_dump.ps1   the ENGINE walks each weapon's PDA_WeaponView
                              and prints every frame it will draw
    2. this                   measures those frames and writes the table

Step 1's frames come from PDA_WeaponView itself rather than a parallel walk,
so the crop covers what the card draws and not an idea of what it ought to.

Usage:  python tools/make_weapon_crops.py [crop_dump.log]
"""

import collections
import io
import os
import struct
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, 'E:/tmp/pylibs')

try:
    from PIL import Image
except ImportError:
    sys.exit('Pillow is needed to read pixels. It lives at E:/tmp/pylibs.')

ROOT = Path(__file__).resolve().parent.parent          # the mod
TREE = ROOT.parent.parent.parent                       # E:\M.Doom
OUT = ROOT / 'csh_weapon_crops.txt'

# The archives the dump was taken against, IN LOAD ORDER - a later one
# overrides an earlier one's lump of the same name, so the search takes the
# LAST match rather than the first.
ARCHIVES = [
    'Mods/Project Brutality/project_brutality-PB_Staging-11-1-26.pk3',
    'Addons/MONSTERS/PB/Monster-Pack-LOAD-BEFORE-GK-06-Oct-26.pk3',
    'Addons/GAMEPLAY/PB/GK_PB_Staging-11-1-26.pk3',
    'Addons/MONSTERS/PB/Monster-Pack-GK-Patch-LOAD-AFTER-GK-06-Oct-26.pk3',
]

# TNT1A0 is the engine's invisible placeholder - every weapon's chains pass
# through it and it has no pixels at all. Measuring it would be harmless but
# counting it as a "missing" frame would be noise.
SKIP = {'TNT1A0'}


def grab_offset(data):
    """A Doom sprite's offset, out of the PNG's grAb chunk.

    This is what the engine positions a frame by, and measuring bounds
    without it is measuring the wrong space: PB's DMR carries three
    different offsets across the five frames of one chain, so two bboxes
    taken from raw top-left corners are not comparable at all.
    """
    p = 8
    while p + 8 <= len(data):
        ln = struct.unpack('>I', data[p:p + 4])[0]
        typ = data[p + 4:p + 8]
        if typ == b'grAb':
            return struct.unpack('>ii', data[p + 8:p + 16])
        if typ == b'IDAT':
            break
        p += 12 + ln
    return (0, 0)


def index_sprites():
    """basename (upper, no extension) -> (zipfile, entry), last archive wins."""
    idx = {}
    for rel in ARCHIVES:
        p = TREE / rel
        if not p.exists():
            print(f'  MISSING archive {rel}')
            continue
        z = zipfile.ZipFile(p)
        for n in z.namelist():
            if not n.lower().endswith('.png'):
                continue
            base = os.path.splitext(os.path.basename(n))[0].upper()
            idx[base] = (z, n)
    return idx


def read_dump(path):
    """class -> {phase: [lump, ...]} from the engine's own dump.

    The dump is one line per CHAIN, not per weapon - `CROP <class> <PHASE>
    <lump> ...` - because the tool has to be able to choose which chain to
    frame on. See the header.
    """
    out = {}
    for line in Path(path).read_text(encoding='utf-8',
                                     errors='replace').splitlines():
        if not line.startswith('CROP '):
            continue
        parts = line.split()
        if len(parts) < 3 or parts[1] in ('begin', 'done'):
            continue
        cls, phase = parts[1], parts[2]
        if phase == 'NOCHAINS':
            out.setdefault(cls, {})
            continue
        out.setdefault(cls, {})[phase] = parts[3:]
    return out


def main(argv):
    dump = argv[1] if len(argv) > 1 else 'E:/tmp/crop_dump.log'

    if not Path(dump).exists():
        sys.exit(f'no dump at {dump} - run E:/tmp/crop_dump.ps1 first')

    print('make_weapon_crops')
    print('=' * 62)

    idx = index_sprites()
    print(f'  sprite lumps indexed    {len(idx):6d}')

    weapons = read_dump(dump)
    print(f'  weapons in the dump     {len(weapons):6d}')

    rows = []
    missing = 0
    measured = 0
    canvases = {}
    skipped = {}

    for cls in sorted(weapons):
        for phase in sorted(weapons[cls]):
            lumps = weapons[cls][phase]
            if not lumps:
                continue

            # Open every frame once, then pick the modal canvas.
            frames = []
            for lump in lumps:
                if lump.upper() in SKIP:
                    continue
                hit = idx.get(lump.upper())
                if not hit:
                    missing += 1
                    continue
                z, entry = hit
                try:
                    raw = z.read(entry)
                    im = Image.open(io.BytesIO(raw)).convert('RGBA')
                except Exception:
                    missing += 1
                    continue
                measured += 1

                # In ANCHOR space: the top-left of a frame sits at -offset,
                # so a bbox taken in texture space shifts by the same amount.
                # PDA_Viewport draws in this space too - the two have to
                # agree or the crop frames the wrong part of the picture.
                ox, oy = grab_offset(raw)
                bb = im.getbbox()

                if bb:
                    bb = (bb[0] - ox, bb[1] - oy, bb[2] - ox, bb[3] - oy)

                frames.append((im.size, bb, (ox, oy)))

            if not frames:
                continue

            sizes = collections.Counter(sz for sz, _, _ in frames)
            canvas = sizes.most_common(1)[0][0]
            cw, ch = canvas

            if len(sizes) > 1:
                skipped[f'{cls} {phase}'] = sum(
                    n for sz, n in sizes.items() if sz != canvas)

            # EVERY frame counts now, whatever canvas it is on: aligning by
            # offset puts them all in one space, which is the whole point.
            # The modal canvas is still what `cw`/`ch` report, for the fill
            # figure below.
            box = None
            for sz, bb, off in frames:
                if not bb:
                    continue
                box = list(bb) if box is None else [
                    min(box[0], bb[0]), min(box[1], bb[1]),
                    max(box[2], bb[2]), max(box[3], bb[3])]

            if box is None:
                continue        # the whole chain is invisible - TNT1A0 only

            x, y = box[0], box[1]
            w, h = box[2] - box[0], box[3] - box[1]

            # HOW FAR THE SUBJECT ENDS FROM WHERE IT STARTED, as a percentage
            # of the framing box. A chain that comes home repeats seamlessly;
            # one that ends somewhere else has to be played BACK or its
            # repeat is a twitch - PB's scope raises take four tics and then
            # hold for forty-one, so the cut reads as a vibration rather than
            # as the scope coming down. See PDA_SpriteView.SetPingPong.
            #
            # Measured over 84 chains: 30 come home at 6% or less and the
            # rest run from 10% to 46%, so the two populations are separated
            # but not by a gap - csh_view_return picks where the line sits.
            ends = [bb for _sz, bb, _off in frames if bb]
            travel = 0

            if len(ends) >= 2:
                a, b = ends[0], ends[-1]
                dx = ((b[0] + b[2]) - (a[0] + a[2])) / 2.0
                dy = ((b[1] + b[3]) - (a[1] + a[3])) / 2.0
                travel = int(round(100.0 * (dx * dx + dy * dy) ** 0.5
                                   / max(1, max(w, h))))

            # A degenerate box frames nothing and would zoom a sliver to fill
            # the panel. Leave it out - a missing row means "whole texture".
            if w * h < 0.02 * cw * ch:
                continue

            canvases[f'{cls} {phase}'] = (cw, ch, w, h)
            rows.append(f'{cls}|{phase}|{x}|{y}|{w}|{h}|{travel}|{len(frames)}')

    # Build the whole string THEN open the file. io.open(path, 'w') truncates
    # AT OPEN, so a one-liner that opens and then raises destroys the previous
    # output - it ate a 660-line source in this tree once.
    body = [
        '// GENERATED by tools/make_weapon_crops.py - DO NOT EDIT.',
        '//',
        # Provenance in the form csh_classes/report.txt scans for - the first
        # line containing `src|`, compared against what is loaded. `//` rather
        # than `#` because csh_classes/weapons.txt:773 skips only `//`, so a
        # `#` line here would be read as a data row.
    ] + ['// src|%s' % a.rsplit('/', 1)[-1] for a in ARCHIVES] + [
        '//',
        '// One framing box per weapon: the UNION of the alpha bounds of every',
        '// frame the ARMORY card animates, in the texture\'s own pixels.',
        '//',
        '// Union, never per-frame: a weapon\'s own frames bbox to wildly',
        '// different rectangles and a per-frame crop makes it leap about while',
        '// the chain plays.',
        '//',
        '// TRAVEL is how far the subject ends from where it started, as a',
        '// percentage of the box; FRAMES is how many it took. Short and',
        '// travelling is a toggle and swings back - see csh_view_return.',
        '//',
        '// CLASS|PHASE|x|y|w|h|TRAVEL|FRAMES',
    ]
    body += rows

    OUT.write_text('\n'.join(body) + '\n', encoding='utf-8')

    print(f'  frames measured         {measured:6d}')
    print(f'  frames not found        {missing:6d}')
    print(f'  rows written            {len(rows):6d}'
          f'  ({len(set(r.split(chr(124))[0] for r in rows))} weapons)')
    print(f'  -> {OUT.relative_to(TREE)}')

    # What the crop actually buys, which is the number that justifies the tool.
    if canvases:
        gains = []
        for cls, (cw, ch, w, h) in canvases.items():
            before = (w * h) / float(cw * ch)
            gains.append((before, cls, cw, ch, w, h))
        gains.sort()
        print('\n  fill BEFORE the crop (subject area / canvas area):')
        for before, cls, cw, ch, w, h in gains[:6]:
            print(f'    {cls:24s} {cw}x{ch} -> {w}x{h}   {100*before:5.1f}%')
        avg = sum(g[0] for g in gains) / len(gains)
        print(f'  mean fill before the crop: {100*avg:.1f}%'
              '  (the crop makes it 100%)')

    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
