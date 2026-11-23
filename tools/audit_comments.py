#!/usr/bin/env python3
"""Hold the comment budget down, across all four mods in this tree.

WHY THIS EXISTS
---------------
CLAUDE.md: "Comments are short, succinct and human. Explain *why* when the
reason is non-obvious - a source citation, a trap avoided - and nothing else.
Long essay comments become stale and turn the next audit into comment
cleanup." It then says the arcade violates this.

Measured 2026-11-16, it was not only the arcade:

    arcade   15,591 code  8,307 comment  0.53:1   112 blocks / 2,998 lines
    thermal   2,513 code  2,417 comment  0.96:1    53 blocks / 1,272 lines
    parry     5,392 code  2,311 comment  0.43:1    32 blocks /   724 lines
    pda       7,334 code  5,988 comment  0.82:1    64 blocks / 1,995 lines

A rule stated in a document the tree already violates is not a rule. This is a
RATCHET: the budget below is what each mod carried after the first trimming
pass, and the check fails when a mod goes back up. Trimming lowers the number;
nothing raises it without someone editing this file on purpose.

WHAT AN "ESSAY" IS
------------------
A run of 15 or more consecutive `//` lines. That threshold is not a style
opinion - it is about twice what fits on screen beside the code it explains,
which is the point at which a reader scrolls past instead of reading.

The count is LINES IN SUCH BLOCKS, not blocks: splitting one 80-line header
into four 20-line ones is not an improvement and this does not reward it.

WHAT IS NOT COUNTED
-------------------
tools/, generated art, vendored code (SBS), and the data lumps. A file nobody
reads to learn how the mod works is not where this rule bites.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

# mod -> (path, essay-line budget). Lower these when you trim; never raise one
# without saying why.
#
# arcade 2941 -> 2862 and pda 1839 -> 1894 on 2026-11-18: map identity MOVED
# from one to the other. The lines did not appear, they changed owner, so
# both numbers follow them and the tree's total is unchanged. pda 1894 ->
# 1903 the same day, for the device's own settings arriving with their
# reasoning; arcade is unchanged because what left it was menu rows.
#
# arcade 2862 -> 2678 and pda 1903 -> 2087 with the automap, same day and
# the same rule: 184 lines changed owner and the tree's total did not move.
#
# arcade 2678 -> 2597 and pda 2087 -> 2163 with NEW GAME and the board
# widget, same rule again.
#
# pda 2157 -> 2475 on 2026-11-18, and arcade is unchanged because its side
# was already taken: measured across the two commits that moved the device's
# screens out of the arcade, arcade fell 2938 -> 2595 (-343) and pda rose
# 2177 -> 2495 (+318). Same rule a fourth time - the lines changed owner, and
# the tree's total fell 25 because the move trimmed as it went. pda is left
# 20 over, which is its own debt from before the move and not part of it.
#
# temporal enters at 59 on 2026-11-18, its measured size on arrival. Three
# blocks cross the threshold and all three are the kind the rule asks for:
# which of two save routes is safe and the 2002 bug the other one
# reintroduces, what one actor sweep costs and why no registry is bought,
# and why distance alone is the wrong latent test. Its guide service adds
# none - every block there is under the run length. Lower it when it trims.
# temporal 59 -> 79 and pda 2475 -> 2490 on 2026-11-18, for the save-note
# channel. Two of the three new blocks are engine traps that cost real time to
# find and would cost it again: LastIndexOf is deprecated with its native
# named LastIndexOfBroken, and a save's slot does not read back out of
# `autosavenum` for about a dozen tics, which looks exactly like the engine
# refusing the save. The third says which of two scopes may write the index.
#
# pda is raised by 15 - what this change added - and NOT to its actual 2510,
# so the 20 lines it is still over stay visible as the debt they are.
# arcade 2595 -> 2638 on 2026-11-18, for pspguard.txt. A RAISE rather than a
# trim, deliberately: three other additions the same day were trimmed back to
# +0 instead, and this is the content the rule names as earning its lines.
#
# Two findings, both measured by scanning every psprite tic write and every
# Speed write in the stack. A SECOND arming path for the stateless-layer VM
# abort, inside PB itself - Gearbox's freezer restores saved tic counts
# POSITIONALLY across a list Glory Kills mutates. And the carried-over slow:
# PB's per-level slow handler scales the PAWN's Speed, the pawn travels
# between maps and the handler does not, so the restore is lost and
# compounds. That one is the bug the player actually had, and the symptom -
# direction keys steer a dash but do not walk - is in there because nothing
# else explains it.
#
# The figure went 2640 -> 2638 when the psprite late pass was removed: it was
# insurance against a thinker writing psprite tics, nothing in this stack
# does, and it was reaching for the wrong crash.
#
# arcade 2638 -> 1898 and pda 2490 -> 3282 on 2026-11-22, when the arcade's
# device half moved into the PDA. The seventh time the ownership rule applies,
# and by far the largest: 17 files and 740 essay lines changed archive.
#
# +52 OF THAT IS NEW, which the rule says to state rather than hide inside a
# transfer. Three headers for three new seams: the Service the arcade answers
# the species roster over, its reader in the device, and PDA_Table's second
# entry point for a table that arrives as a string instead of a cvar. The
# cross-archive route is the one thing a reader of either file cannot work out
# from the code in front of them.
# arcade 1898 -> 2168 and parry 723 -> 489 on 2026-11-22, when the CANCEL
# SYSTEM moved the other way - back out of parry_cancel into the arcade. The
# eighth time the ownership rule applies: 234 essay lines changed archive.
#
# +36 IS NEW, and it is one block: the args[2] channel in
# csh_classes/cancel/critcontroller.zs, where the parry mod asks for a window
# it may not open itself. Neither file can explain that alone - one writes an
# int, the other reads it - which is exactly the case the rule keeps lines for.
BUDGET = {
    "arcade":  ("joshs_arcade_doom", 2168),
    "thermal": ("thermal",           1252),
    "parry":   ("parry_cancel",       490),
    "pda":     ("pda",               3282),
    "temporal": ("temporal_teleportation", 79),
    "recall":  ("satans_recall",       110),
}

RUN = 15        # consecutive // lines before it is an essay

SKIP_DIRS = {"tools", "sbs", ".git", "graphics", "sounds", "filter",
             "__pycache__", "models", "maps", "patches"}

SKIP_FILES = {"cvarinfo.txt", "menudef.txt", "language.txt", "keyconf.txt",
              "mapinfo.txt", "sndinfo.txt", "textures.txt", "gldefs.txt",
              "zscript.txt", "animdefs.txt", "decaldef.txt", "terrain.txt",
              "rangemon.txt", "credits.txt", "fontdefs.txt"}


def essay_lines(root):
    """Lines sitting inside runs of RUN or more comment lines, and the worst."""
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
