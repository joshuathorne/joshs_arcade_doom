"""
Pre-seed the monster intent chain from the packs' own state tables.

The runtime chain learns by being hit, so it only ever knows the attacks that
have already landed on you. This reads the tables directly and emits every
attack it can resolve, so the chain starts the map knowing the roster.

What it has to get right, and why:

  - MONSTERS, not gore. A naive scan for damaging actions finds 2658 classes
    in this stack, because corpses spawn gib projectiles in their Death states
    (`death` alone carries 17949 of them). Monsterhood is resolved up the
    inheritance chain instead.
  - THE POST-JUMP CHAIN. 87% of A_Jump calls in these packs name a literal
    label (tools/survey_pb_coverage.py), so most dispatch can be followed. The
    attack the player actually faces is on the far side of that branch.
  - OBSERVABLE frames only. A zero-tic frame is passed through inside a single
    tic and can never be seen by anything watching state, so emitting one
    would be emitting a key that never matches.
  - PER ATTACK, not per class. A class's attacks differ: the measured spread
    was 4 tics at the 25th percentile against 15 at the 75th, so one number
    per class would be wrong for most of them.

Output is `CLASS|SPRITE|FRAME|LEAD|LABEL` - the key the runtime builds from
class name, sprite and frame, plus how many tics that frame sits before the
damage, plus PB's own label so the table speaks its vocabulary.

Usage:
    python extract_intent.py <pk3-or-dir> [more...] -o <outfile>
"""
import collections
import io
import os
import re
import sys
import zipfile

EXT = (".dec", ".txt", ".zc", ".zs", ".zsc")
MAX_LEAD = 45          # longest windup measured was 40 tics
MAX_FOLLOW = 6         # how deep to chase Goto / named A_Jump

CLASS = re.compile(r"^\s*(?:actor|class)\s+([A-Za-z0-9_]+)"
                   r"\s*(?::\s*([A-Za-z0-9_]+))?", re.I)

# A LOCAL VARIABLE, not a declaration.
#
# DECORATE's keyword is `ACTOR` and ZScript's TYPE is `Actor`; case-insensitively
# they are one string, so `Actor hitActor = traceData.HitActor;` matched CLASS
# and everything after it was filed under "hitActor". PB_Monster declares
# `Monster;` 1900 lines into its body with eight such lines above it, so the
# flag landed elsewhere and PB_Monster - the base of every PB monster - parsed
# as not a monster.
#
# A declaration never ends in `;` or `,` and never carries an `=`.
VARDECL = re.compile(r"=|[;,]$")
LABEL = re.compile(r"^\s*([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)?)\s*:\s*(?://.*)?$")
FRAME = re.compile(r"^\s*([A-Z0-9_#]{4})\s+([A-Z\[\]#]+)\s+(-?\d+)\s*(.*)$", re.I)
GOTO = re.compile(r"^\s*goto\s+([A-Za-z0-9_.]+)", re.I)
STOPPER = re.compile(r"^\s*(stop|wait|loop)\b", re.I)
# COUNTKILL, not just ISMONSTER. The arcade mod measured the real roster at
# 443 countkill classes on this stack (363 of them resolving to a sprite),
# and countkill is what "a monster the map counts" actually means - the
# MONSTER combo sets it, and a few things set it on their own.
MONSTER = re.compile(r"^\s*(\+ISMONSTER|\+COUNTKILL|MONSTER\s*;?)\s*$", re.I)

HURTS = re.compile(
    r"A_(CustomMeleeAttack|MeleeAttack|SpawnProjectile|CustomMissile|"
    r"CustomComboAttack|Explode|RadiusDamage|FireBullets|CustomBulletAttack|"
    r"CustomPunch|FireCustomMissile|Saw|SkullAttack|BruisAttack|TroopAttack|HeadAttack|"
    r"PosAttack|SPosAttack|CPosAttack|SargAttack|FatAttack[0-9]*|"
    r"CyberAttack|BspiAttack|VileTarget|VileAttack)\b", re.I)
JUMP_NAMED = re.compile(r'A_Jump[A-Za-z]*\s*\([^)]*?"([A-Za-z0-9_.]+)"', re.I)


def load_derived_hurts(path="E:/tmp/hurts_derived.txt"):
    """Replace the hand-written HURTS with the DERIVED set, if it exists.

    HURTS above is a list of ~25 function names typed by hand, which is the
    thing this project refuses to keep - a table of another mod's internals -
    and it fails for exactly that reason: PB names its own attacks, so the
    list resolves nothing for a third of the roster.

    intent_sim/derive_hurts.py derives the set instead: it seeds with GZDoom's
    own damaging primitives and closes over the call graph of every function
    the packs define, so `PB_SkullAttack` is found because its body reaches a
    primitive. Measured, 80 names against the hand list's 27.

    Sinks are refused rather than propagated - `DamageMobj`, `Tick`, and the
    gore spawners are all genuinely damaging and all reached by half the
    codebase, so a caller of one is not thereby an attack.

    Falls back to the hand list when the derived file is absent, so this tool
    still runs standalone.
    """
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
    # Longest first so a prefix cannot shadow a longer name.
    names.sort(key=len, reverse=True)
    # Word boundaries matter: without them A_Punch matches inside
    # A_PunchSomethingElse and the set stops meaning what it says.
    return re.compile(r"\b(" + "|".join(names) + r")\b", re.I)


# Prefer the DERIVED set; fall back to the hand-written HURTS above so
# this tool still runs when intent_sim/derive_hurts.py has not been run.
_DERIVED = load_derived_hurts()
if _DERIVED is not None:
    HURTS = _DERIVED

# Labels that begin an attack. PB does not confine itself to Melee and Missile.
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

        for line in text.splitlines():
            line = line.split("//")[0].rstrip()
            if not line.strip():
                continue

            m = CLASS.match(line)
            if m and not VARDECL.search(line.strip()):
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


def is_monster(classes, key, depth=0):
    c = classes.get(key)
    if not c or depth > 16:
        return False
    if c["monster"]:
        return True
    return is_monster(classes, c["parent"], depth + 1)


def find_label(classes, key, label, depth=0):
    """A subclass overrides one label; everything else comes from the parent."""
    c = classes.get(key)
    if not c or depth > 16:
        return None, None
    if label in c["states"]:
        return c["states"][label], key
    return find_label(classes, c["parent"], label, depth + 1)


def walk(classes, key, label, depth, seen):
    """Yield (sprite, framechar, lead) for observable frames before damage."""
    if depth > MAX_FOLLOW or (key, label) in seen:
        return []
    seen = seen | {(key, label)}

    frames, owner = find_label(classes, key, label, 0)
    if frames is None:
        return []

    out = []
    pending = []          # (sprite, framechar, tics-so-far-after-this-frame)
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

        # Only held frames can ever be observed.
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

    # One entry per (class, sprite, frame): keep the tightest lead, which is
    # the honest window when a frame is reachable by more than one route.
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
