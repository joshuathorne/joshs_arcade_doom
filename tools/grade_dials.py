"""Grade the player's recorded full clears under candidate reference bonuses.

    Performance = score / (sum over kills of (KillValue + refbonus) x ParScale / SkillFactor)

Run from E:/M.Doom. Reads every csh_score_table in Game_Config/*.ini, keeps rows with at
least 75% of the map dead, and prints the grade spread for each csh_rank_refbonus_pb
candidate, then the completion cap ladder. Kill value and ParScale come from live reads
of `netevent csh_stats` under PB staging 11-1-26, UV, 2026-12-30 (E:/tmp/rankpar/run.ps1).
"""
import glob
import statistics

LADDER = [("OMEGA", 14.0), ("APOCALYPSE", 10.0), ("ANNIHILATOR", 7.0), ("DEMIGOD", 5.0),
          ("WARLORD", 3.6), ("SLAYER", 2.7), ("SSS", 2.1), ("SS", 1.7), ("S", 1.35),
          ("A", 1.10), ("B", 0.90), ("C", 0.70), ("D", 0.50)]
NAMES = [n for n, _ in LADDER] + ["F"]

# Measured kill value per spawn and ParScale, PB over Doom II; other maps take the mean of the four
# ordinary ones (MAP07's mancubi and arachnotrons are the outlier).
PB_MAPS = {"Entryway": (9.2, 2.15), "The Gantlet": (10.9, 2.21), "The Waste Tunnels": (11.4, 2.23),
           "Dead Simple": (64.8, 2.05), "Refueling Base": (14.5, 2.24)}
PB_MEAN = (11.5, 2.2)
PB_SKILL = 1.35          # SkillFactor on PB's UV
CANDIDATES = (0, 300, 400, 500, 600)
CURRENT = 500            # cvarinfo.txt csh_rank_refbonus_pb


def grade(r):
    for n, t in LADDER:
        if r >= t:
            return n
    return "F"


def records():
    seen = set()
    for path in glob.glob("Game_Config/*.ini"):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if not line.startswith("csh_score_table=1|"):
                    continue
                for row in line.strip().split("|")[2:]:
                    c = row.split(";")
                    if len(c) < 7 or not c[5].isdigit() or not c[6].isdigit():
                        continue
                    kills, total = int(c[5]), int(c[6])
                    key = (c[0], c[1])
                    # One kill of one is no evidence; skip it with the duplicates across configs.
                    if kills < 5 or kills < 0.75 * total or key in seen:
                        continue
                    seen.add(key)
                    yield c[3], int(c[1]), kills


def ratio(title, score, kills, bonus):
    kv, scale = PB_MAPS.get(title, PB_MEAN)
    return score / kills / ((kv + bonus) * scale / PB_SKILL)


rows = list(records())
print(f"{len(rows)} recorded clears (75%+ dead, 5+ kills). Every config is graded with PB's par, so")
print("clears made in other games read low.\n")
for b in CANDIDATES:
    rs = [ratio(t, s, k, b) for t, s, k in rows]
    spread = sorted((grade(r) for r in rs), key=NAMES.index)
    mark = "  <- current" if b == CURRENT else ""
    print(f"refbonus_pb {b:4d}: median x{statistics.median(rs):6.2f}  {' '.join(spread)}{mark}")

print("\nCompletion cap (csh_rank_minclear 0.10, csh_rank_clearreq 0.75, csh_rank_clearcap 5):")
lo, req, top = 0.10, 0.75, 5
for pct in (5, 10, 20, 30, 45, 60, 74, 75):
    c = pct / 100
    if c < lo:
        cap = "-"
    elif c < req:
        cap = NAMES[::-1][min(top, 2 + int((c - lo) / (req - lo) * (top - 1))) - 1]
    else:
        cap = "none"
    print(f"  {pct:3d}% cleared: cap {cap}")
