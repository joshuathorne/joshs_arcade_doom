"""The two dials that make the grade harder, under the fixed formula.

    Performance = score / (parEarned * ParScale(refchain) / SkillFactor)

With the composition bug gone, a player's grade depends only on their mean
chain multiplier against the reference chain's. So the calibration dial is
csh_rank_refchain: a longer reference chain = a higher bar everywhere.
"""
LADDER = [("OMEGA", 14.0), ("APOCALYPSE", 10.0), ("ANNIHILATOR", 7.0),
          ("DEMIGOD", 5.0), ("WARLORD", 3.6), ("SLAYER", 2.7), ("SSS", 2.1),
          ("SS", 1.7), ("S", 1.35), ("A", 1.10), ("B", 0.90), ("C", 0.70),
          ("D", 0.50)]
RANK_INDEX = {n: 14 - i for i, (n, _) in enumerate(LADDER)}   # OMEGA 14 .. D 2


def combo_mult(c):
    if c >= 40:
        return 8 + (c - 40) // 4
    if c >= 25:
        return 6
    if c >= 15:
        return 4
    if c >= 8:
        return 3
    if c >= 3:
        return 2
    return 1


def grade(r):
    for n, t in LADDER:
        if r >= t:
            return n
    return "F"


def par_scale(ref):
    return max(1.0, sum(combo_mult(1 + (i % ref)) for i in range(ref)) / ref)


def player_mean(reset_every):
    """Mean multiplier for a player whose chain breaks every N kills."""
    return sum(combo_mult(1 + (i % reset_every))
               for i in range(reset_every)) / reset_every


REFS = [8, 10, 12, 15, 20]
RESETS = [2, 3, 4, 6, 8, 12, 20, 30, 50]

print("=" * 74)
print("DIAL 1 -- csh_rank_refchain, the calibration")
print("=" * 74)
print("ParScale (the bar):  " + "   ".join(
    f"ref {r}: x{par_scale(r):.2f}" for r in REFS))
print()
print(f"{'player breaks chain every':>26}" + "".join(f"{f'ref {r}':>9}" for r in REFS))
print("-" * 74)
for n in RESETS:
    pm = player_mean(n)
    row = f"{f'{n} kills  (mean x{pm:.2f})':>26}"
    for r in REFS:
        row += f"{grade(pm / par_scale(r)):>9}"
    print(row)
print()
print("  current is ref 10. Moving right makes every grade harder.")

print()
print("=" * 74)
print("DIAL 2 -- the completion gate: csh_rank_clearreq / csh_rank_clearcap")
print("=" * 74)
print("Below clearreq of the map dead, the grade is capped at clearcap.")
print(f"  clearreq = 0.75, clearcap = 7\n")
print(f"{'clearcap':>9} {'caps you at':>14}   {'meaning':<40}")
for i in sorted({2, 3, 4, 5, 6, 7, 8}):
    name = [n for n, _ in LADDER if RANK_INDEX[n] == i]
    nm = name[0] if name else "?"
    note = ""
    if i == 7:
        note = "<- current: SS on a 74%-cleared map"
    print(f"{i:>9} {nm:>14}   {note:<40}")
print()
print("  With the composition fix a single kill is already F, so the gate no")
print("  longer has to catch that case. What it still allows: clear 20% of a")
print("  map with a strong chain and the cap is the only thing between you")
print("  and SS.")
