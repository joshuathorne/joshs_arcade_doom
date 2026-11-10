"""
Could a STATIC table cover the whole monster pack, and is per-class enough?

The intent chain currently learns by being hit, which covers only what has
actually attacked you. Pre-seeding it from the pack's own state tables would
cover everything up front - but only if the tables can be read, and only if
the resulting key is specific enough to tell one attack from another.

This measures the three things that decide it:

  1. how many classes contain a damaging action at all
  2. how many OBSERVABLE (held, tics > 0) frames those attacks have, because a
     zero-tic frame is passed through inside one tic and can never be seen
  3. what fraction of A_Jump calls name a literal label, since those are the
     branches a static pass can follow and the rest are opaque

It also lists the state labels PB actually uses, which are its own attack
abstractions - the vocabulary any table should mirror rather than invent.
"""
import collections
import re
import sys
import zipfile

EXT = (".dec", ".txt", ".zc", ".zs", ".zsc")

CLASS = re.compile(r"^\s*(?:actor|class)\s+([A-Za-z0-9_]+)"
                   r"\s*(?::\s*([A-Za-z0-9_]+))?", re.I)
LABEL = re.compile(r"^\s*([A-Za-z0-9_.]+)\s*:\s*(?://.*)?$")
FRAME = re.compile(r"^\s*([A-Z0-9_#]{4})\s+([A-Z\[\]#]+)\s+(-?\d+)\s*(.*)$", re.I)
HURTS = re.compile(
    r"A_(CustomMeleeAttack|MeleeAttack|SpawnProjectile|CustomMissile|"
    r"CustomComboAttack|Explode|RadiusDamage|FireBullets|CustomBulletAttack|"
    r"CustomPunch|Saw|SkullAttack|BruisAttack|TroopAttack|HeadAttack|"
    r"PosAttack|SPosAttack|CPosAttack|SargAttack|FatAttack[0-9]*|"
    r"CyberAttack|BspiAttack|VileTarget|VileAttack)\b", re.I)
JUMP_ANY = re.compile(r"A_Jump[A-Za-z]*\s*\(", re.I)
JUMP_NAMED = re.compile(r'A_Jump[A-Za-z]*\s*\([^)]*"([A-Za-z0-9_.]+)"', re.I)


def sources(paths):
    for p in paths:
        try:
            z = zipfile.ZipFile(p)
        except Exception:
            continue
        for n in z.namelist():
            if n.lower().endswith(EXT):
                yield z.read(n).decode("utf-8", "replace")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2

    with_attack = set()
    held_frames = collections.Counter()
    attack_frames = collections.Counter()
    labels = collections.Counter()
    jumps = jumps_named = 0

    for text in sources(sys.argv[1:]):
        cur = None
        label = None
        in_attack = False

        for line in text.splitlines():
            line = line.split("//")[0]

            m = CLASS.match(line)
            if m:
                cur = m.group(1)
                label = None
                in_attack = False
                continue

            m = LABEL.match(line)
            if m:
                label = m.group(1).split(".")[0].lower()
                in_attack = label not in ("spawn", "see", "death", "xdeath",
                                          "raise", "pain", "idle")
                continue

            m = FRAME.match(line)
            if not m or not cur:
                continue

            tics = int(m.group(3))
            action = m.group(4)

            if JUMP_ANY.search(action):
                jumps += 1
                if JUMP_NAMED.search(action):
                    jumps_named += 1

            if in_attack:
                attack_frames[cur] += 1
                if tics > 0:
                    held_frames[cur] += 1

            if HURTS.search(action):
                with_attack.add(cur)
                if label:
                    labels[label] += 1

    if not with_attack:
        print("nothing found - check the paths")
        return 1

    held = sorted(held_frames.get(c, 0) for c in with_attack)
    none_held = sum(1 for h in held if h == 0)

    print("classes containing a damaging action: %d" % len(with_attack))
    print("  observable (held) frames in their attack states:")
    print("    median %d   25th %d   75th %d"
          % (held[len(held) // 2], held[len(held) // 4], held[3 * len(held) // 4]))
    print("    classes with NO held attack frame at all: %d (%.1f%%)  <- "
          "unreachable by any state-watching detector"
          % (none_held, 100.0 * none_held / len(held)))

    print("\nA_Jump calls: %d, naming a literal label: %d (%.0f%%)"
          % (jumps, jumps_named, 100.0 * jumps_named / max(1, jumps)))
    print("  the rest branch on something a static pass cannot follow")

    print("\nState labels carrying the damage - PB's own attack vocabulary:")
    for k, v in labels.most_common(16):
        print("   %-22s %5d" % (k, v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
