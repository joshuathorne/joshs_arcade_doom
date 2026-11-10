"""
How long is a monster's windup, really?

A counter system needs a window: a span of tics between "this monster has
committed to an attack" and "the damage lands". Everything downstream - how
early to cue, how long the player has, what a counter is worth - is a function
of that number, and nobody has measured it.

This walks the state tables of whatever is loaded (directories or pk3s) and,
for every monster attack entry point, sums the tics from the label to the first
action that actually deals damage. It also counts how the entry points are
shaped, because the shape decides whether the window is DETECTABLE at runtime:
an entry that opens on a zero-tic A_Jump has no frame to observe before the
branch is taken.

Usage:
    python survey_pb_windup.py <pk3-or-dir> [more...]
"""
import io
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict

EXT = (".dec", ".txt", ".zc", ".zs", ".zsc")

CLASS = re.compile(r"^\s*(?:actor|class)\s+([A-Za-z0-9_]+)", re.I)
LABEL = re.compile(r"^\s*([A-Za-z0-9_.]+)\s*:\s*(?://.*)?$")
# SPRT ABC 6 BRIGHT A_Thing(...)   /   SPRT A 0 A_Jump(...)
FRAME = re.compile(
    r"^\s*([A-Z0-9_#\-]{4})\s+([A-Z\[\]\\\-#]+)\s+(-?\d+)\s*(.*)$", re.I)

# Anything that puts damage on the player.
HURTS = re.compile(
    r"A_(CustomMeleeAttack|MeleeAttack|SpawnProjectile|CustomMissile|"
    r"CustomComboAttack|Explode|RadiusDamage|FireBullets|CustomBulletAttack|"
    r"CustomPunch|BFGSpray|Saw|FireProjectile|MissileAttack|"
    r"SkullAttack|BruisAttack|TroopAttack|HeadAttack|PosAttack|SPosAttack|"
    r"CPosAttack|SargAttack|FatAttack[0-9]*|CyberAttack|BspiAttack|"
    r"SpidRefire|VileTarget|VileAttack)\b", re.I)

ATTACK_LABELS = ("melee", "missile")


def read_sources(path):
    """Yield (name, text) for every script lump under a dir or pk3."""
    if os.path.isdir(path):
        for root, _, files in os.walk(path):
            for f in files:
                if f.lower().endswith(EXT):
                    full = os.path.join(root, f)
                    try:
                        yield full, io.open(full, encoding="utf-8",
                                            errors="replace").read()
                    except OSError:
                        pass
        return

    try:
        z = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile):
        return
    for n in z.namelist():
        if n.lower().endswith(EXT):
            try:
                yield n, z.read(n).decode("utf-8", "replace")
            except Exception:
                pass


def survey(paths):
    windups = []                    # (class, label, tics, frames)
    shapes = Counter()
    zero_entry = Counter()
    per_class = defaultdict(list)

    for path in paths:
        for _, text in read_sources(path):
            cur = None
            label = None
            tics = 0
            frames = 0
            counting = False

            for line in text.splitlines():
                line = line.split("//")[0]

                m = CLASS.match(line)
                if m:
                    cur = m.group(1)
                    counting = False
                    continue

                m = LABEL.match(line)
                if m:
                    name = m.group(1).lower().split(".")[0]
                    # A new label ends whatever was being counted.
                    counting = name in ATTACK_LABELS and cur is not None
                    label = m.group(1)
                    tics = 0
                    frames = 0
                    first = True
                    continue

                if not counting:
                    continue

                m = FRAME.match(line)
                if not m:
                    continue

                dur = int(m.group(3))
                action = m.group(4)
                frames += 1

                if first:
                    first = False
                    if dur == 0 and re.search(r"A_Jump", action, re.I):
                        shapes["opens on a zero-tic A_Jump"] += 1
                        zero_entry[cur] += 1
                    elif dur == 0:
                        shapes["opens on a zero-tic frame"] += 1
                    else:
                        shapes["opens on a held frame"] += 1

                if HURTS.search(action):
                    windups.append((cur, label, tics, frames))
                    per_class[cur].append(tics)
                    counting = False
                    continue

                if dur > 0:
                    tics += dur

    return windups, shapes, per_class


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2

    windups, shapes, per_class = survey(sys.argv[1:])

    if not windups:
        print("no attack entry points found - check the paths")
        return 1

    print("Monster attack entry points: %d classes, %d attacks measured\n"
          % (len(per_class), len(windups)))

    print("How the entry point is shaped (decides if it can be SEEN at all):")
    total = sum(shapes.values())
    for k, v in shapes.most_common():
        print("  %-28s %5d  (%4.1f%%)" % (k, v, 100.0 * v / max(1, total)))

    tl = sorted(w[2] for w in windups)
    buckets = Counter()
    for t in tl:
        if t == 0:
            buckets["0 (instant)"] += 1
        elif t <= 4:
            buckets["1-4"] += 1
        elif t <= 8:
            buckets["5-8"] += 1
        elif t <= 12:
            buckets["9-12"] += 1
        elif t <= 20:
            buckets["13-20"] += 1
        else:
            buckets["21+"] += 1

    print("\nTics from the attack label to the first damaging action:")
    for k in ("0 (instant)", "1-4", "5-8", "9-12", "13-20", "21+"):
        n = buckets[k]
        print("  %-12s %5d  (%4.1f%%) %s"
              % (k, n, 100.0 * n / len(tl), "#" * int(60.0 * n / len(tl))))

    mid = tl[len(tl) // 2]
    print("\n  median %d tics (%.2fs)   25th %d   75th %d   longest %d"
          % (mid, mid / 35.0, tl[len(tl) // 4], tl[3 * len(tl) // 4], tl[-1]))

    usable = sum(1 for t in tl if t >= 6)
    print("\n  attacks with 6+ tics of windup: %d of %d (%.1f%%)"
          % (usable, len(tl), 100.0 * usable / len(tl)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
