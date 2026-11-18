"""
Gate csh_attacks.txt before it ships. Exits 1 on any violation.

The attack table is the most expensive artifact in this mod - it costs a full
in-engine sweep to produce - and it was the only invariant here without a
check. A bad regeneration is silent: the loader counts what it could not use,
but nobody reads a counter until something is already wrong in play.

Constants are read out of csh_classes/intent.txt rather than restated, so this
cannot drift from the code it is gating. That is the same rule the other audit
tools in this directory follow.

Checks:
  schema      every row has the same field count, 9 (pre-sprite) or 10
  bounds      1 <= lead <= MAX_LEAD, 0 <= index <= TABLE_MAXINDEX, damage >= 0
  duplicates  one row per (class, label, index)
  identity    (class, sprite, frame) is what the runtime key actually hashes,
              so rows sharing one are indistinguishable in play - reported
              when their leads disagree, because the loader silently keeps
              whichever Learn() saw as tightest
  coverage    how many of the manifest's classes have any row at all

Usage:
    python audit_attack_table.py [csh_attacks.txt] [--manifest simlabels.txt]
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
INTENT = os.path.join(MOD, "csh_classes", "intent.txt")
# The table lives with the CANCEL half, which is parry_cancel - it moved
# there in the split and this still pointed at this mod's own root, so
# running the audit bare reported "no table" instead of gating anything.
TABLE = os.path.join(MOD, "..", "parry_cancel", "csh_attacks.txt")
MANIFEST = os.path.join(MOD, "..", "intent_sim", "simlabels.txt")


def const(name, default):
    """Read a ZScript `const NAME = n;` out of intent.txt."""
    try:
        src = open(INTENT, encoding="utf-8", errors="replace").read()
    except OSError:
        return default
    m = re.search(r"\bconst\s+%s\s*=\s*(\d+)\s*;" % re.escape(name), src)
    return int(m.group(1)) if m else default


def main():
    args = list(sys.argv[1:])
    table = TABLE
    manifest = MANIFEST
    if args and not args[0].startswith("--"):
        table = args.pop(0)
    if "--manifest" in args:
        manifest = args[args.index("--manifest") + 1]

    max_lead = const("MAX_LEAD", 45)
    max_index = const("TABLE_MAXINDEX", 200)

    if not os.path.exists(table):
        print("FAIL: no table at %s" % table)
        return 1

    rows = []
    raw = []   # the untouched fields, for the player-factor join check
    widths = collections.Counter()
    bad = []

    for n, line in enumerate(open(table, encoding="utf-8", errors="replace"), 1):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        f = line.split("|")
        widths[len(f)] += 1
        if len(f) < 9:
            bad.append("line %d: %d fields, expected 9 or 10" % (n, len(f)))
            continue
        try:
            idx, lead = int(f[2]), int(f[3])
            dmed, dmax = int(f[4]), int(f[5])
            samples = int(f[8])
        except ValueError:
            bad.append("line %d: non-numeric field" % n)
            continue

        if not (1 <= lead <= max_lead):
            bad.append("line %d: lead %d outside 1..%d (%s|%s)"
                       % (n, lead, max_lead, f[0], f[1]))
        if not (0 <= idx <= max_index):
            bad.append("line %d: index %d outside 0..%d (%s|%s)"
                       % (n, idx, max_index, f[0], f[1]))
        if dmed < 0 or dmax < 0 or dmax < dmed:
            bad.append("line %d: damage %d/%d is not sane (%s|%s)"
                       % (n, dmed, dmax, f[0], f[1]))
        if samples < 1:
            bad.append("line %d: %d samples (%s|%s)" % (n, samples, f[0], f[1]))

        rows.append((f[0], f[1], idx, lead, f[9] if len(f) > 9 else "-"))
        raw.append(f)

    print("table      %s" % table)
    print("rows       %d" % len(rows))
    print("field width%s" % "".join("  %d fields x%d" % (w, c)
                                    for w, c in sorted(widths.items())))
    if len(widths) > 1:
        bad.append("mixed field widths: %s" % dict(widths))

    addr = collections.Counter((r[0], r[1], r[2]) for r in rows)
    dupes = [k for k, c in addr.items() if c > 1]
    if dupes:
        bad.append("%d duplicated (class,label,index) addresses, e.g. %s"
                   % (len(dupes), dupes[:3]))

    # What the runtime key really hashes is (class, sprite, frame) - index does
    # not enter it - so rows that share those three are one entry in play.
    ident = collections.defaultdict(set)
    for cls, lb, idx, lead, art in rows:
        if art != "-":
            ident[(cls, art)].add(lead)
    clash = {k: v for k, v in ident.items() if len(v) > 1}
    print("identity   %d rows carry a sprite; %d (class,sprite) pairs hold "
          "more than one lead" % (sum(1 for r in rows if r[4] != "-"), len(clash)))
    for k, v in list(clash.items())[:5]:
        print("    %-34s %s" % ("%s %s" % k, sorted(v)))

    classes = {r[0].lower() for r in rows}
    if os.path.exists(manifest):
        mclasses = {l.split("|")[0].lower()
                    for l in open(manifest, encoding="utf-8", errors="replace")
                    if l.strip() and not l.startswith("#")}
        have = len(classes & mclasses)
        print("coverage   %d of %d manifest classes have rows (%d%%)"
              % (have, len(mclasses), 100 * have // max(1, len(mclasses))))
        print("           %d classes in the table are not in the manifest"
              % len(classes - mclasses))
    else:
        print("coverage   no manifest at %s, skipped" % manifest)

    if bad:
        print()
        print("FAIL - %d problem%s:" % (len(bad), "" if len(bad) == 1 else "s"))
        for b in bad[:30]:
            print("   %s" % b)
        if len(bad) > 30:
            print("   ... and %d more" % (len(bad) - 30))
        return 1

    print()
    # The player-factor columns, which only exist once the corpus has been
    # built. A row whose pfactor is missing or zero-with-a-number is a join
    # that silently went wrong, and the nominal damage would be fiction.
    wide = [r for r in raw if len(r) >= 13]
    if wide:
        badjoin = []
        for r in wide:
            try:
                pf = float(r[11])
            except ValueError:
                badjoin.append("%s|%s pfactor %r is not a number"
                               % (r[0], r[1], r[11]))
                continue
            if pf < 0 or pf > 50:
                badjoin.append("%s|%s pfactor out of range: %s"
                               % (r[0], r[1], r[11]))
            if pf == 0 and r[12] != "-":
                badjoin.append("%s|%s pfactor 0 but dmg_nominal is %r - "
                               "nothing divided by zero is recoverable"
                               % (r[0], r[1], r[12]))
            if pf > 0 and r[12] == "-":
                badjoin.append("%s|%s has a usable pfactor but no nominal"
                               % (r[0], r[1]))
        scaled = sum(1 for r in wide if r[11] != "1.000")
        print("player join %d of %d rows carry a non-unit player DamageFactor"
              % (scaled, len(wide)))
        if badjoin:
            print()
            print("FAIL - %d bad player-factor join(s)" % len(badjoin))
            for b in badjoin[:10]:
                print("   %s" % b)
            return 1

    print("OK - schema, bounds and addressing all clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
