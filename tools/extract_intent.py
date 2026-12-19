"""Pre-seeds the monster intent chain: writes CLASS|SPRITE|FRAME|LEAD|LABEL rows
(LEAD = tics before damage) for every resolvable attack frame in the given packs.
Usage: python extract_intent.py <pk3-or-dir> [more...] -o <outfile>
"""
import collections
import io
import os
import re
import sys
import zipfile

EXT = (".dec", ".txt", ".zc", ".zs", ".zsc")
MAX_LEAD = 45          # tics; longest measured windup is 40
MAX_FOLLOW = 6         # how deep to chase Goto / named A_Jump

CLASS = re.compile(r"^\s*(?:actor|class)\s+([A-Za-z0-9_]+)"
                   r"\s*(?::\s*([A-Za-z0-9_]+))?", re.I)

# Rejects ZScript locals such as `Actor hitActor = ...;`, which CLASS matches
# case-insensitively. A class declaration never ends in `;` or `,` or has `=`.
VARDECL = re.compile(r"=|[;,]$")
LABEL = re.compile(r"^\s*([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)?)\s*:\s*(?://.*)?$")
FRAME = re.compile(r"^\s*([A-Z0-9_#]{4})\s+([A-Z\[\]#]+)\s+(-?\d+)\s*(.*)$", re.I)
GOTO = re.compile(r"^\s*goto\s+([A-Za-z0-9_.]+)", re.I)
STOPPER = re.compile(r"^\s*(stop|wait|loop)\b", re.I)
# COUNTKILL counts too: 443 countkill classes on this stack (363 with a sprite),
# some setting it without the MONSTER combo.
MONSTER = re.compile(r"^\s*(\+ISMONSTER|\+COUNTKILL|MONSTER\s*;?)\s*$", re.I)

# Three forms Hideous Destructor's sources take (2026-12-19), each read as the parser reads one item a line:
#   AFTER   a class declared after other text on its line, `}class VulcanetteZombie:HDHumanoid{` (mob_zomvulc.zs:11),
#           split before the class, so CLASS sees it and the states below stop landing in the class above
#   FLAGS   several flags on one line, `+ismonster +noblockmonst +shootable` (derp.zs:47, herp.zs:67), one flag a line,
#           so MONSTER sees +ismonster
#   METHOD  a method returning actor, `actor GetScanDot(){` (herp.zs:184, :303), which CLASS would take for a class
#           that swallows the states below it
AFTER = re.compile(r"^(\s*[^\s/][^/]*?)\b((?:class|actor)\s+[A-Za-z0-9_]+\s*:.*)$", re.I)
FLAGS = re.compile(r"^\s*((?:[+-][A-Za-z0-9_.]+\s+)+[+-][A-Za-z0-9_.]+)\s*;?\s*$")
METHOD = re.compile(r"^\s*actor\s+[A-Za-z0-9_]+\s*\(", re.I)


def items(line):
    """A source line, comment stripped, as the lines the parser reads: split at a class declared after other text, or
    one flag a line."""
    m = AFTER.match(line)
    if m and '"' not in m.group(1) and not m.group(1).lstrip().lower().startswith(("class", "actor")):
        return [m.group(1), m.group(2)]
    m = FLAGS.match(line)
    if m:
        return m.group(1).split()
    return [line]

HURTS = re.compile(
    r"A_(CustomMeleeAttack|MeleeAttack|SpawnProjectile|CustomMissile|"
    r"CustomComboAttack|Explode|RadiusDamage|FireBullets|CustomBulletAttack|"
    r"CustomPunch|FireCustomMissile|Saw|SkullAttack|BruisAttack|TroopAttack|HeadAttack|"
    r"PosAttack|SPosAttack|CPosAttack|SargAttack|FatAttack[0-9]*|"
    r"CyberAttack|BspiAttack|VileTarget|VileAttack)\b", re.I)
# 87% of A_Jump calls in these packs name a literal label (tools/survey_pb_coverage.py).
JUMP_NAMED = re.compile(r'A_Jump[A-Za-z]*\s*\([^)]*?"([A-Za-z0-9_.]+)"', re.I)


def load_derived_hurts(path="E:/tmp/hurts_derived.txt"):
    """Compiles the damaging-function set written by intent_sim/derive_hurts.py (80 names); None if absent."""
    names = []
    try:
        lines = io.open(path, encoding="utf-8").readlines()
    except OSError:
        return None
    for line in lines:
        if line.startswith("#"):
            continue
        f = line.rstrip("\n").split("|")
        if len(f) > 1 and f[1] in ("engine", "derived") and f[0]:
            names.append(re.escape(f[0]))
    if not names:
        return None
    # Longest first so a prefix cannot shadow a longer name; \b keeps A_Punch
    # from matching inside A_PunchSomethingElse.
    names.sort(key=len, reverse=True)
    return re.compile(r"\b(" + "|".join(names) + r")\b", re.I)


# The hand-written HURTS (27 names) is the fallback when derive_hurts.py has not run.
_DERIVED = load_derived_hurts()
if _DERIVED is not None:
    HURTS = _DERIVED

# Labels that begin an attack; PB uses many beyond Melee and Missile.
ATTACKISH = re.compile(
    r"^(melee|missile|attack|shoot|fire|swipe|claw|bite|slash|punch|charge|"
    r"spit|cast|blast|stomp|grab|lunge|rush|volley|burst|special)", re.I)


def sources(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in files:
                    if f.lower().endswith(EXT):
                        full = os.path.join(root, f)
                        try:
                            yield io.open(full, encoding="utf-8",
                                          errors="replace").read()
                        except OSError:
                            pass
            continue
        try:
            z = zipfile.ZipFile(p)
        except Exception:
            continue
        for n in z.namelist():
            if n.lower().endswith(EXT):
                yield z.read(n).decode("utf-8", "replace")


def parse(paths):
    """name -> {parent, monster, states: {label: [frame, ...]}}"""
    classes = {}

    for text in sources(paths):
        cur = None
        label = None

        for raw in text.splitlines():
            for line in items(raw.split("//")[0].rstrip()):
                if not line.strip():
                    continue

                m = CLASS.match(line)
                if m and not VARDECL.search(line.strip()) and not METHOD.match(line):
                    name = m.group(1)
                    cur = classes.setdefault(name.lower(), {
                        "name": name, "parent": (m.group(2) or "").lower(),
                        "monster": False, "states": collections.OrderedDict()})
                    label = None
                    continue

                if cur is None:
                    continue

                if MONSTER.match(line):
                    cur["monster"] = True
                    continue

                m = LABEL.match(line)
                if m:
                    label = m.group(1).lower()
                    cur["states"].setdefault(label, [])
                    continue

                if label is None:
                    continue

                m = FRAME.match(line)
                if m:
                    cur["states"][label].append(
                        (m.group(1).upper(), m.group(2).upper(),
                         int(m.group(3)), m.group(4)))
                    continue

                m = GOTO.match(line)
                if m:
                    cur["states"][label].append(("GOTO", m.group(1).lower(), 0, ""))
                    continue

                if STOPPER.match(line):
                    cur["states"][label].append(("STOP", "", 0, ""))

    return classes


# Monsterhood is resolved via parents; a damaging-action scan alone matches 2658 classes, mostly gore.
def is_monster(classes, key, depth=0):
    c = classes.get(key)
    if not c or depth > 16:
        return False
    if c["monster"]:
        return True
    return is_monster(classes, c["parent"], depth + 1)


def find_label(classes, key, label, depth=0):
    """Resolves a state label up the inheritance chain."""
    c = classes.get(key)
    if not c or depth > 16:
        return None, None
    if label in c["states"]:
        return c["states"][label], key
    return find_label(classes, c["parent"], label, depth + 1)


def walk(classes, key, label, depth, seen):
    """Returns (sprite, framechar, lead) for observable frames before damage."""
    if depth > MAX_FOLLOW or (key, label) in seen:
        return []
    seen = seen | {(key, label)}

    frames, owner = find_label(classes, key, label, 0)
    if frames is None:
        return []

    out = []
    pending = []          # (sprite, framechar, tics elapsed when this frame starts)
    total = 0

    for sprite, chars, tics, action in frames:
        if sprite == "STOP":
            break
        if sprite == "GOTO":
            for s, f, lead in walk(classes, key, chars, depth + 1, seen):
                if lead + total <= MAX_LEAD:
                    out.append((s, f, lead + total))
            break

        if HURTS.search(action):
            for s, f, at in pending:
                lead = total - at
                if 0 <= lead <= MAX_LEAD:
                    out.append((s, f, lead))
            return out

        for nxt in JUMP_NAMED.findall(action):
            for s, f, lead in walk(classes, key, nxt.lower(), depth + 1, seen):
                if lead + total <= MAX_LEAD:
                    out.append((s, f, lead + total))

        # Zero-tic frames pass within one tic and are never observable.
        if tics > 0:
            for ch in chars:
                pending.append((sprite, ch, total))
            total += tics * len(chars)

    return out


def main():
    args = list(sys.argv[1:])
    out = "intentdata.txt"
    if "-o" in args:
        i = args.index("-o")
        out = args[i + 1]
        del args[i:i + 2]
    if not args:
        print(__doc__)
        return 2

    classes = parse(args)
    monsters = [k for k in classes if is_monster(classes, k)]

    rows = []
    covered = set()

    for key in monsters:
        c = classes[key]
        labels = set()
        probe = key
        depth = 0
        while probe and depth < 16:
            p = classes.get(probe)
            if not p:
                break
            labels |= {l for l in p["states"] if ATTACKISH.match(l)}
            probe = p["parent"]
            depth += 1

        for label in sorted(labels):
            for sprite, ch, lead in walk(classes, key, label, 0, frozenset()):
                rows.append((c["name"], sprite, ch, lead, label))
                covered.add(key)

    # One entry per (class, sprite, frame), keeping the smallest lead when a
    # frame is reachable by several routes.
    best = {}
    for name, sprite, ch, lead, label in rows:
        k = (name, sprite, ch)
        if k not in best or lead < best[k][0]:
            best[k] = (lead, label)

    with io.open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# class|sprite|frame|lead|label - generated by "
                "extract_intent.py, do not edit\n")
        for (name, sprite, ch), (lead, label) in sorted(best.items()):
            f.write("%s|%s|%s|%d|%s\n" % (name, sprite, ch, lead, label))

    print("monster classes found:        %d" % len(monsters))
    print("  with at least one attack:   %d (%.1f%%)"
          % (len(covered), 100.0 * len(covered) / max(1, len(monsters))))
    print("observable attack frames:     %d" % len(best))
    print("wrote %s" % out)

    missed = collections.Counter()
    for key in monsters:
        if key in covered:
            continue
        probe, depth = key, 0
        got = set()
        while probe and depth < 16:
            pc = classes.get(probe)
            if not pc:
                break
            got |= set(pc["states"])
            probe = pc["parent"]
            depth += 1
        if not got:
            missed["<no states at all>"] += 1
        for l in got:
            if not ATTACKISH.match(l):
                missed[l] += 1

    print("")
    print("labels on monsters with NO attack resolved (top 12):")
    for k, v in missed.most_common(12):
        print("   %-24s %4d" % (k, v))

    leads = sorted(v[0] for v in best.values())
    if leads:
        print("  lead tics: median %d, 25th %d, 75th %d, max %d"
              % (leads[len(leads) // 2], leads[len(leads) // 4],
                 leads[3 * len(leads) // 4], leads[-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
