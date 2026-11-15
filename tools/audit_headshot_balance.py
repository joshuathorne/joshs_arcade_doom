"""
What a shot actually deals, before and after deferring to Project Brutality.

The question this answers: how far had the mod's own multipliers drifted from
what PB was already doing? PB applies a per-monster locational multiplier in
GetLimbDamage (MathNMixins.zsc:486-512) BEFORE DamageMobj is called, so
csh_Brain.ModifyDamage sees an already-scaled figure and scales it again.

Every number below is read out of the real files - PB's MonDMGMult defaults
from PBMonster.zsc, the arcade factors from cvarinfo.txt - so this cannot drift
from either side.

Run:  python tools/audit_headshot_balance.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))
PB = r"E:/M.Doom/Repos/Project_Brutality"

CVARS = os.path.join(MOD, "cvarinfo.txt")
PBMON = os.path.join(PB, "zscript", "Monsters", "PBMonster.zsc")


def arcade_cvars():
    out = {}
    text = open(CVARS, encoding="utf-8", errors="replace").read()
    # `noarchive` is optional in the pattern because the cvar file grew a
    # DESIGN CONSTANTS half after this was written, and every constant in it
    # carries that keyword. Without it this matched none of them and died on a
    # KeyError for csh_damage_maxmult - the audit has been dead since the
    # split, which is why nothing has been balance-checked in a while.
    for m in re.finditer(
            r"^server\s+(?:noarchive\s+)?(?:float|int|bool)\s+(csh_\w+)\s*=\s*([\w.]+);",
            text, re.M):
        v = m.group(2)
        out[m.group(1)] = (True if v == "true" else
                           False if v == "false" else float(v))
    return out


def pb_mults():
    """PB_Monster.MonDMGMult: head, torso, arm, lowTorso, dick, leg."""
    text = open(PBMON, encoding="utf-8", errors="replace").read()
    m = re.search(r"PB_Monster\.MonDMGMult\s+([\d.,\s]+);", text)
    if not m:
        raise SystemExit("MonDMGMult default not found in PBMonster.zsc")
    v = [float(x) for x in m.group(1).replace(" ", "").split(",") if x]
    if len(v) != 6:
        raise SystemExit("MonDMGMult has %d values, expected 6" % len(v))
    return dict(zip(("head", "torso", "arm", "lowtorso", "dick", "leg"), v))


def main():
    cv = arcade_cvars()
    pb = pb_mults()

    base = 20          # one rifle bullet's base damage, for scale
    cap = cv["csh_damage_maxmult"]

    # headScale from profiles.txt - the mod's own per-species trim, which is a
    # guess at the per-monster number PB already applied.
    species = [
        ("Zombieman  (headScale 1.00)", 1.00),
        ("Mancubus   (headScale 0.85)", 0.85),
        ("Cyberdemon (headScale 0.80)", 0.80),
    ]

    print("PB MonDMGMult defaults (PBMonster.zsc:1925):")
    for k in ("head", "torso", "arm", "lowtorso", "dick", "leg"):
        print("    %-9s x%.2f" % (k, pb[k]))
    print("\narcade factors (cvarinfo.txt):")
    # csh_critical_factor and csh_perfect_bonus are GONE from this mod: the
    # counter system owns those now, and what is left here are the two amps
    # that multiply ON TOP of its defaults (see the block above
    # csh_counter_amp in cvarinfo.txt). This audit still named the retired
    # pair and died on a KeyError for them.
    for k in ("csh_headshot_factor_p", "csh_headshot_factor_h",
              "csh_counter_amp", "csh_counter_amp_perfect",
              "csh_pointblank_factor", "csh_damage_maxmult"):
        print("    %-24s %s" % (k, cv[k]))
    print("    csh_zone_headbonus       %s" % cv["csh_zone_headbonus"])

    hs = cv["csh_headshot_factor_p"]     # PB bullets are projectiles, not puffs
    bonus = max(1.0, cv["csh_zone_headbonus"])

    print("\n%s" % ("=" * 74))
    print("ONE PB RIFLE BULLET, base damage %d" % base)
    print("=" * 74)
    print("  %-30s %8s %8s %8s" % ("", "stacked", "deferred", "change"))

    for name, hscale in species:
        torso = base * pb["torso"]
        stacked = base * pb["head"] * min(hs * hscale, cap)
        deferred = base * pb["head"] * bonus
        print("  %-30s %8.1f %8.1f %7.0f%%"
              % (name, stacked, deferred, (deferred / stacked - 1) * 100))
        print("  %-30s %8.1f %8s %8s"
              % ("    (its torso hit, for scale)", torso, "-", "-"))

    print("\n%s" % ("=" * 74))
    print("HEAD vs TORSO - what a headshot is actually WORTH")
    print("=" * 74)
    for name, hscale in species:
        torso = base * pb["torso"]
        stacked = base * pb["head"] * min(hs * hscale, cap)
        deferred = base * pb["head"] * bonus
        print("  %-30s stacked x%.2f   deferred x%.2f"
              % (name, stacked / torso, deferred / torso))

    print("\n%s" % ("=" * 74))
    print("WORST CASE - counter + perfect + point blank, on a headshot")
    print("=" * 74)
    extra = (cv["csh_counter_amp"] * cv["csh_counter_amp_perfect"]
             * cv["csh_pointblank_factor"])
    for label, hs_part in (("stacked", hs), ("deferred", bonus)):
        mult = min(hs_part * extra, cap)
        print("  %-10s arcade x%5.2f (cap %.0f)  x PB head %.1f  = x%.2f total"
              % (label, mult, cap, pb["head"], mult * pb["head"]))

    print("\n%s" % ("=" * 74))
    print("UNTOUCHED PATHS - these never reach the deference at all")
    print("=" * 74)
    for label in ("vanilla Doom (no PB loaded)",
                  "Brutal Doom Platinum ('Head' type, no PB_Projectile)",
                  "any non-PB weapon in a PB stack",
                  "a PB weapon with +NOCRITICALS (keeps its own type)"):
        print("  %-55s x%.2f" % (label, min(hs, cap)))
    print("\n  (csh_Brain.ModifyDamage gates on CSH_ScoreHandler.PBRuled, which")
    print("   requires the inflictor to descend from PB_Projectile AND the type")
    print("   to be one of PB's four zone names. Null class = false = unchanged.)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
