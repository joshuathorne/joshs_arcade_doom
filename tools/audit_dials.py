"""
Every setting must be reachable from the menu. Exits 1 when one is not.

`CLAUDE.md`: "Surface the dials. A setting nobody can find does not exist."
That rule was being kept by hand and it slipped - `csh_rank_d` shipped with no
slider while the other thirteen ladder rungs had one, and it is the rung the
most common complaint about the grade ladder is about. A rule worth stating is
worth checking.

What counts as a setting: a cvar declared in CVARINFO without `nosave` or
`noarchive`. Those two mark a cvar as runtime state rather than a knob - a
published value, a persisted record, a diagnostic result - and they are
excluded by that marking rather than by a name list here.

An ALLOW list is still needed for the handful of archived cvars that carry
DATA rather than a setting: the results screen persists its last page in
`csh_last_*` so the figures survive a restart. Those are archived on purpose
and have nothing to put in a menu.

Usage:
    python audit_dials.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)

# Archived, but data rather than a dial. Each needs a reason, not just an entry.
ALLOW = {
    "csh_last_summary":  "the results page, persisted so it survives a restart",
    "csh_last_tally":    "the kill grid for the same page",
    "csh_last_elements": "the element row for the same page",
    "csh_last_sources":  "the damage-source histogram for the same page",
    "csh_last_zones":    "the hit-zone breakdown for the same page",
}

DECL = re.compile(
    r"^\s*((?:server|user|nosave|noarchive|\s)+)\s+"
    r"(bool|int|float|color|string)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=", re.M)


def main():
    cv = open(os.path.join(MOD, "cvarinfo.txt"), encoding="utf-8",
              errors="replace").read()
    mn = open(os.path.join(MOD, "menudef.txt"), encoding="utf-8",
              errors="replace").read()

    settings, internal = {}, []
    for m in DECL.finditer(cv):
        mods, typ, name = m.group(1), m.group(2), m.group(3)
        if "nosave" in mods or "noarchive" in mods:
            internal.append(name)
        else:
            settings[name] = typ

    # Any quoted token in MENUDEF - option/slider targets, and also page names
    # and keyconf aliases, which is fine: this is only used for membership.
    referenced = set(re.findall(r'"([A-Za-z_][A-Za-z0-9_]*)"', mn))

    missing = sorted(n for n in settings
                     if n not in referenced and n not in ALLOW)
    stale_allow = sorted(n for n in ALLOW if n not in settings)

    print("settings (archived cvars)   %d" % len(settings))
    print("runtime state (nosave)      %d" % len(internal))
    print("allowed data cvars          %d" % len(ALLOW))

    bad = []
    if missing:
        bad.append("%d setting(s) with no menu entry" % len(missing))
        print()
        print("NO MENU ENTRY:")
        for n in missing:
            print("   %-28s %s" % (n, settings[n]))
    if stale_allow:
        bad.append("%d allow-list entries no longer exist" % len(stale_allow))
        print()
        print("ALLOW LIST IS STALE (cvar gone):")
        for n in stale_allow:
            print("   %s" % n)

    print()
    if bad:
        print("FAIL - " + "; ".join(bad))
        return 1

    print("OK - every setting is reachable from the menu.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
