"""Enforce the split between PLAYER SETTINGS and DESIGN CONSTANTS.

This audit used to check the opposite thing. It asserted that *every* archived
cvar was reachable from the menu, which quietly encoded a misreading: that
"harvest the hardcoded numbers into a config file" meant "expose every number
to the player". It did not. It meant the mod should be tunable from ONE file.
Following the old rule produced a menu of 218 sliders.

So the rule now runs both ways:

  * every cvar named in menudef.txt must be in PLAYER below, and
  * every cvar in PLAYER must actually appear in menudef.txt.

Adding a slider for a design constant therefore FAILS until somebody edits
PLAYER on purpose, which is the point - the menu cannot grow back by accident.

Everything not in PLAYER is a design constant and lives in cvarinfo.txt, which
is the single place to change it.

A third rule, because a setting that cannot be saved does not exist either:

  * every cvar in PLAYER must be ARCHIVED.

That one caught `csh_replay_enabled`, declared among its tuning numbers in the
DESIGN CONSTANTS half and so carrying their `noarchive`: a menu toggle that
reverted to its default at every launch.

WHAT `nosave` MEANS, because this script had it wrong. CVARINFO starts every
cvar at CVAR_MOD|CVAR_ARCHIVE (d_main.cpp:1761). `nosave` only ORs in
CVAR_CONFIG_ONLY, which keeps it out of savegames and off the wire
(d_main.cpp:1789, c_cvars.h:75) - it is still written to the ini, in the
ConfigOnlyVariables.Mod section (gameconfigfile.cpp:841, read back at :744).
ONLY `noarchive` clears CVAR_ARCHIVE (d_main.cpp:1777). Treating `nosave` as
unarchived hid all 18 of this mod's persistent tables and lifetime stats from
the count below, and made "design constants hidden" print a negative number.

Run from E:\\M.Doom:  python Addons/CUSTOM/joshs_arcade_doom/tools/audit_dials.py
"""
import io, os, re, sys

import os as _os

# Resolved from this file, not from the caller's directory. These used to be
# relative to E:\M.Doom while audit_strings wanted the mod directory, so
# running the suite from either place produced failures that were invocation
# errors rather than findings - which teaches the reader to ignore red.
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_MOD = _os.path.dirname(_HERE)
_TREE = _os.path.dirname(_os.path.dirname(_os.path.dirname(_MOD)))


ROOT = _MOD

# ---------------------------------------------------------------- the policy
# Whether a feature runs, where it sits, how loud it is, and which reward a
# chain tier gives. Nothing that defines balance or timing.
PLAYER = {
    # the cancel system, back from parry_cancel on 2026-11-22. Seven rows of
    # twenty-six cvars: whether cancels run, whether PERFECT runs, which hits
    # earn one, and the two presentation dials. Every window, factor and
    # threshold it has stays a design constant.
    "csh_critical_enabled", "csh_perfect_enabled", "csh_cancel_deliberate",
    "csh_cancel_on_melee", "csh_cancel_on_groin", "csh_mark_glow",
    "csh_cancel_vol",
    # features
    "csh_score_enabled", "csh_style_enabled", "csh_zone_enabled",
    "csh_elem_enabled", "csh_elem_combos", "csh_slowmo_enabled",
    "csh_powers_enabled", "csh_champ_enabled", "csh_gk_enabled",
    "csh_parry_enabled", "csh_results_enabled", "csh_range_enabled",
    "csh_replay_enabled",
    # which shots are recognised
    "csh_headshot_enabled", "csh_backstab_enabled", "csh_airshot_enabled",
    "csh_overkill_enabled", "csh_revenge_enabled", "csh_scoped_enabled",
    # the loadout: whether it runs, which conditions count, and whether the
    # gun and mode are named under a callout
    "csh_loadout_enabled", "csh_vision_enabled", "csh_altfire_enabled",
    "csh_loadout_label",
    # screen and sound
    "csh_score_callouts", "csh_style_callouts", "csh_equip_callouts",
    "csh_callout_max", "csh_score_floaters", "csh_hitmarker_enabled",
    "csh_mark_enabled", "csh_combo_ring", "csh_elem_pips",
    "csh_comic_enabled", "csh_comic_vol",
    # the map title card: whether it runs, where it sits, how big
    "csh_mapcard", "csh_mapcard_scale",
    "csh_threat_panel", "csh_threat_aimed", "csh_threat_scale",
    "csh_threat_x", "csh_threat_y", "csh_threat_mode", "csh_threat_cancel",
    "csh_callout_x", "csh_callout_y", "csh_callout_scale",
    # The crosshair cancel mark. A feature toggle and its size, which is why
    # these two are here and the cancel's thresholds, windows and payouts are
    # not - those live in the parry mod's CVARINFO and in the DESIGN half.
    "csh_cancel_reticle", "csh_cancel_reticle_scale",
    "csh_elem_pipscale", "csh_sting_vol",
    # the HUD
    "csh_score_hud", "csh_score_hudpos", "csh_score_hudpanel",
    "csh_score_hudscale",
    # results and records
    "csh_results_enabled", "csh_tally_page", "csh_sources_page",
    "csh_unlock_all",
    "csh_record_autosave",
    "csh_records_permapset",
    # chain rewards
    "csh_powers_autouse", "csh_pwr_tier2", "csh_pwr_tier3", "csh_pwr_tier4",
    "csh_pwr_tier6", "csh_pwr_tier8",
    # THE 14 DIAGNOSTICS ARE NOT PLAYER SETTINGS and were removed from this
    # list on 2026-11-18, along with their menu page. "Stateless weapon
    # layers" and "Duplicate damage passes" are instrumentation for whoever
    # is building the mod - a player cannot act on either, so a row offering
    # them is noise in the one screen a player goes to to make the mod behave.
    #
    # They are `noarchive` now as well, which they should always have been: a
    # debug toggle that persists in somebody's ini is a debug toggle left on.
    # Still reachable where a developer switch belongs - `csh_debug_psprites
    # 1` at the console works exactly as it did.
}


def read(name):
    p = os.path.join(ROOT, name)
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return io.open(p, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    raise SystemExit("cannot read " + p)


def main():
    cvarinfo = read("cvarinfo.txt")
    menu = read("menudef.txt")

    declared, archived = {}, set()
    for i, ln in enumerate(cvarinfo.split("\n"), 1):
        m = re.match(r"\s*((?:server|user|nosave|noarchive|cheat|latch|\s)+)\s*"
                     r"(?:bool|int|float|string|color)\s+(\w+)", ln)
        if not m:
            continue
        declared[m.group(2)] = i
        # Archived means "written to the ini". Only `noarchive` stops that -
        # see the header on why `nosave` does not.
        if "noarchive" not in m.group(1):
            archived.add(m.group(2))

    in_menu = set(re.findall(r'"(csh_[a-z0-9_]+)"', menu)) & set(declared)

    fails = []

    # A menu entry naming a cvar that does not exist silently does nothing.
    ghost = sorted(n for n in re.findall(r'"(csh_[a-z0-9_]+)"', menu)
                   if n not in declared and not n.startswith(
                       ("csh_show", "csh_use", "csh_reset")))
    if ghost:
        fails.append(("menu names a cvar that is not declared", ghost))

    exposed = sorted(in_menu - PLAYER)
    if exposed:
        fails.append(("DESIGN CONSTANT exposed in the menu "
                      "(add to PLAYER only if it is really a preference)", exposed))

    # A NAME IN PLAYER THAT NO LONGER EXISTS reads as "missing from the menu",
    # which sends the reader to menudef.txt to add a row for a cvar that is not
    # there. Separate the two: a cvar that was deleted is this list's problem.
    ghosts = sorted(PLAYER - set(declared))
    if ghosts:
        fails.append(("PLAYER names a cvar that is not declared anywhere - "
                      "delete it from this list", ghosts))

    missing = sorted(PLAYER - in_menu - set(ghosts))
    if missing:
        fails.append(("PLAYER setting missing from the menu", missing))

    # A menu entry for an unarchived cvar is a switch that forgets. The player
    # sets it, the engine never writes it, and it is back to its default next
    # launch with nothing to say so.
    unsaved = sorted(in_menu - archived)
    if unsaved:
        fails.append(("PLAYER setting is `noarchive`, so it cannot be saved "
                      "(drop the flag; it belongs in the PLAYER half)",
                      unsaved))

    print("audit_dials - player settings vs design constants")
    print("=" * 60)
    print("  declared cvars           %4d" % len(declared))
    print("  archived (in the ini)    %4d" % len(archived))
    print("  player settings (menu)   %4d" % len(in_menu))
    # Constants are what is NOT a player setting, so the hidden count comes off
    # `declared`. It used to come off `archived`, which is not a superset of
    # the menu, and so could go negative.
    print("  design constants hidden  %4d" % (len(declared) - len(in_menu)))

    if not fails:
        print("\nOK - the menu holds exactly the player settings, nothing else.")
        sys.exit(0)

    for title, names in fails:
        print("\nFAIL: %s (%d)" % (title, len(names)))
        for n in names:
            where = declared.get(n)
            print("   %s%s" % (n, "  cvarinfo.txt:%d" % where if where else ""))
    sys.exit(1)


if __name__ == "__main__":
    main()
