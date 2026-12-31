#!/usr/bin/env python3
"""Counts essay lines (runs of RUN+ consecutive // lines) per mod against BUDGET; tools/, vendored code and data lumps are skipped.
Run: python tools/audit_comments.py
Exit 0 when every mod is within budget, 1 when one is over.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

# mod -> (directory, essay-line budget). Lower a budget after trimming.
BUDGET = {
    "arcade":  ("joshs_arcade_doom", 17),
    "thermal": ("thermal",           16),
    "parry":   ("parry",             15),
    "pda":     ("pda",               15),
    "recall":  ("satans_recall",      0),
    "cook":    ("cook_grenades",      0),
    "meteor":  ("pb_meteor_smash",    0),
    "elements": ("pb_elements",       0),
    "haptics": ("haptics",            0),
    "scope":   ("pb_scope",           0),
    "fproll":  ("first_person_rolling", 0),
    "dash":    ("pb_dash", 0),
    "tpe":     ("pb_third_person_executions", 0),
}

RUN = 15        # consecutive // lines that count as an essay

SKIP_DIRS = {"tools", "sbs", ".git", "graphics", "sounds", "filter",
             "__pycache__", "models", "maps", "patches"}

SKIP_FILES = {"cvarinfo.txt", "menudef.txt", "language.txt", "keyconf.txt",
              "mapinfo.txt", "sndinfo.txt", "textures.txt", "gldefs.txt",
              "zscript.txt", "animdefs.txt", "decaldef.txt", "terrain.txt",
              "rangemon.txt", "credits.txt", "fontdefs.txt",
              "pda_weapon_crops.txt", "pda_weapon_models.txt", "pda_equipment.txt"}


def essay_lines(root):
    """Total lines in runs of RUN+ comment lines, and the runs sorted largest first."""
    total = 0
    worst = []

    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d.lower() not in SKIP_DIRS]
        for f in fn:
            if not f.endswith((".txt", ".zs", ".zsc")):
                continue
            if f.lower() in SKIP_FILES:
                continue

            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace("\\", "/")

            try:
                lines = open(p, encoding="utf-8",
                             errors="replace").read().split("\n")
            except Exception:
                continue

            run = start = 0
            for i, raw in enumerate(lines, 1):
                if raw.strip().startswith("//"):
                    if run == 0:
                        start = i
                    run += 1
                else:
                    if run >= RUN:
                        total += run
                        worst.append((run, rel, start))
                    run = 0
            if run >= RUN:
                total += run
                worst.append((run, rel, start))

    worst.sort(reverse=True)
    return total, worst


def main(argv):
    over = []
    print("audit_comments - essay lines against budget\n")

    for mod, (sub, budget) in BUDGET.items():
        root = os.path.join(ROOT, sub)
        if not os.path.isdir(root):
            print("  %-9s (not present)" % mod)
            continue

        total, worst = essay_lines(root)
        slack = budget - total
        mark = "OK " if total <= budget else "OVER"

        print("  %-9s %5d / %5d   %s  (%+d)" % (mod, total, budget, mark,
                                                -slack if slack < 0 else 0))
        if total > budget:
            over.append((mod, total, budget, worst[:5]))

    if not over:
        print("\nOK - no mod has grown its essay budget.")
        print("Trim a header and lower its number in BUDGET.")
        return 0

    print("\nFAIL: %d mod(s) above budget.\n" % len(over))
    for mod, total, budget, worst in over:
        print("   %s: %d lines, %d over" % (mod, total, total - budget))
        for n, rel, start in worst:
            print("      %4d lines  %s:%d" % (n, rel, start))
    print("\nCut the narration and keep the measurement. A source citation, a")
    print("number, or a trap that compiles clean earns its lines; a design")
    print("essay does not.\n")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
