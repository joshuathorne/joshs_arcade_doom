"""Gate: the PB scaling corpus is well formed, complete and self-consistent.

csh_pbscale.txt is the single source of truth for what PB does to a damage
figure before this mod ever sees it. If it is malformed, every multiplier the
arcade layer displays is wrong by an unknown factor - so it gets a gate like
the attack table does.

Checks, each one guarding a mistake that actually happened while building it:

  schema      every section present; every row the right width
  references  every @class zoneset/posset/facset id exists
  ranges      multipliers and fractions inside sane bounds
  duplicates  no class named twice
  dryness     no set tuple declared twice (the point of normalising)
  coverage    the fallback consts exist, since most of the roster uses them
  names       every @name id is unique and cites a source
"""

import collections
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "..", "csh_pbscale.txt")

SECTIONS = ["meta", "name", "zoneset", "posset", "player", "class",
            "runtime", "stack", "const", "quirk"]

# row kind -> minimum field count, including the kind itself
WIDTH = {"meta": 3, "name": 6, "zoneset": 9, "posset": 7, "player": 4,
         "class": 6, "runtime": 4, "stack": 7, "const": 5, "quirk": 4}

ZONE_ORDER = ["head", "torso", "arm", "lowtorso", "dick", "leg"]


def main():
    path = os.path.normpath(CORPUS)
    if not os.path.exists(path):
        print("MISSING %s - run intent_sim/build_corpus.py" % path)
        return 1

    rows = collections.defaultdict(list)
    sec = None
    bad = []

    for n, line in enumerate(io.open(path, encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            sec = line[1:]
            if sec not in SECTIONS:
                bad.append("line %d: unknown section @%s" % (n, sec))
            continue
        f = line.split("|")
        kind = f[0]
        if kind not in WIDTH:
            bad.append("line %d: unknown row kind %r" % (n, kind))
            continue
        if len(f) < WIDTH[kind]:
            bad.append("line %d: %s row has %d fields, needs %d"
                       % (n, kind, len(f), WIDTH[kind]))
            continue
        rows[kind].append(f)

    for s in SECTIONS:
        if s not in [k for k in rows] and s != "meta":
            bad.append("section @%s has no rows" % s)

    print("corpus     %s" % path)
    for s in SECTIONS:
        print("  @%-9s %d rows" % (s, len(rows.get(s, []))))

    # ---- references ----
    zids = set()
    for f in rows["zoneset"]:
        zids.add(f[1])
    pids = {f[1] for f in rows["posset"]}

    for f in rows["class"]:
        name, z, p = f[1], f[2], f[3]
        if z != "*" and z not in zids:
            bad.append("class %s references missing zoneset %s" % (name, z))
        if p != "*" and p not in pids:
            bad.append("class %s references missing posset %s" % (name, p))

    # ---- ranges ----
    for f in rows["zoneset"]:
        for z, v in zip(ZONE_ORDER, f[2:8]):
            try:
                x = float(v)
            except ValueError:
                bad.append("zoneset %s %s not a number: %r" % (f[1], z, v))
                continue
            if not (0.0 <= x <= 50.0):
                bad.append("zoneset %s %s out of range: %s" % (f[1], z, v))

    for f in rows["posset"]:
        for z, v in zip(["head", "torso", "dick", "leg"], f[2:6]):
            try:
                x = float(v)
            except ValueError:
                bad.append("posset %s %s not a number: %r" % (f[1], z, v))
                continue
            if not (0.0 <= x <= 1.0):
                bad.append("posset %s %s not a fraction: %s" % (f[1], z, v))

    # ---- duplicates ----
    seen = set()
    for f in rows["class"]:
        low = f[1].lower()
        if low in seen:
            bad.append("duplicate class row: %s" % f[1])
        seen.add(low)

    # ---- dryness: the whole reason this is normalised ----
    for kind, lo, hi in (("zoneset", 2, 8), ("posset", 2, 6)):
        tuples = collections.Counter(tuple(f[lo:hi]) for f in rows[kind])
        for t, c in tuples.items():
            if c > 1:
                bad.append("%s tuple declared %d times (not DRY): %s"
                           % (kind, c, "|".join(t)))

    # ---- coverage ----
    consts = {f[1] for f in rows["const"]}
    for z in ZONE_ORDER:
        if "fallback." + z not in consts:
            bad.append("missing const fallback.%s - most of the roster is "
                       "not a PB_Monster and needs it" % z)

    # ---- names ----
    nids = collections.Counter(f[1] for f in rows["name"])
    for nid, c in nids.items():
        if c > 1:
            bad.append("duplicate @name id: %s" % nid)
    for f in rows["name"]:
        if not f[5].strip() or f[5].strip() == "-":
            bad.append("@name %s cites no source" % f[1])

    # @runtime must say how to read what is NOT tabled. Without it a reader
    # finds no DamageFactors and concludes PB declares none, when in fact
    # there are 5341 of them and the engine will hand them over on request.
    # make_table.py divides these out of measured damage; without them every
    # pfactor in the attack table silently reads 1.000, which was measured
    # when the section was briefly removed.
    pf = {f[1]: f[2] for f in rows["player"]}
    for need in ("ssg", "fire", "burn"):
        if need not in pf:
            bad.append("missing @player %s - make_table.py needs it to "
                       "recover nominal damage, and that type is on real rows"
                       % need)

    howto = " ".join(f[2] for f in rows["runtime"])
    if "ApplyDamageFactor" not in howto:
        bad.append("@runtime does not name ApplyDamageFactor - the corpus "
                   "omits 5341 DamageFactors and must say how to read them")

    nonpb = sum(1 for f in rows["class"] if f[2] == "*")
    print()
    print("class rows %d (%d PB_Monster, %d present only for factors/flags)"
          % (len(rows["class"]), len(rows["class"]) - nonpb, nonpb))
    print("dryness    %d zonesets and %d possets back %d classes"
          % (len(zids), len(pids), len(rows["class"])))

    if bad:
        print()
        print("FAIL - %d problem(s)" % len(bad))
        for b in bad[:25]:
            print("   %s" % b)
        return 1

    print()
    print("OK - schema, references, ranges, dryness and coverage all clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
