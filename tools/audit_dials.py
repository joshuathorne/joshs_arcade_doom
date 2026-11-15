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

Run from E:\\M.Doom:  python Addons/CUSTOM/joshs_arcade_doom/tools/audit_dials.py
"""
import io, os, re, sys

ROOT = os.path.join("Addons", "CUSTOM", "joshs_arcade_doom")

# ---------------------------------------------------------------- the policy
# Whether a feature runs, where it sits, how loud it is, and which reward a
# chain tier gives. Nothing that defines balance or timing.
PLAYER = {
    # features
    "csh_score_enabled", "csh_style_enabled", "csh_zone_enabled",
    "csh_elem_enabled", "csh_elem_combos", "csh_slowmo_enabled",
    "csh_powers_enabled", "csh_champ_enabled", "csh_gk_enabled",
    "csh_parry_enabled", "csh_results_enabled", "csh_range_enabled",
    "csh_replay_enabled",
    # which shots are recognised
    "csh_headshot_enabled", "csh_backstab_enabled", "csh_airshot_enabled",
    "csh_overkill_enabled", "csh_revenge_enabled", "csh_scoped_enabled",
    # screen and sound
    "csh_score_callouts", "csh_style_callouts", "csh_equip_callouts",
    "csh_callout_max", "csh_score_floaters", "csh_hitmarker_enabled",
    "csh_mark_enabled", "csh_combo_ring", "csh_elem_pips",
    "csh_comic_enabled", "csh_comic_phrases", "csh_comic_vol",
    "csh_threat_panel", "csh_threat_aimed", "csh_threat_scale",
    "csh_threat_y",
    "csh_elem_pipscale", "csh_sting_vol",
    # the HUD
    "csh_score_hud", "csh_score_hudpos", "csh_score_hudpanel",
    "csh_score_hudscale", "csh_telegraph",
    # results and records
    "csh_tally_page", "csh_tally_dim", "csh_pda_chrome", "csh_sources_page",
    "csh_record_autosave",
    "csh_records_permapset",
    # chain rewards
    "csh_powers_autouse", "csh_pwr_tier2", "csh_pwr_tier3", "csh_pwr_tier4",
    "csh_pwr_tier6", "csh_pwr_tier8",
    # diagnostics
    "csh_selftest", "csh_commit_debug", "csh_debug_elements",
    "csh_debug_hitzones", "csh_debug_finishers", "csh_debug_style",
    "csh_debug_comic", "csh_debug_threat",
    "csh_debug_slowmo", "csh_debug_passes", "csh_debug_tallyart",
    "csh_debug_psprites",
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
        m = re.match(r"\s*((?:server|user|nosave|noarchive|\s)+)\s*"
                     r"(?:bool|int|float|string|color)\s+(\w+)", ln)
        if not m:
            continue
        declared[m.group(2)] = i
        if "nosave" not in m.group(1) and "noarchive" not in m.group(1):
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

    missing = sorted(PLAYER - in_menu)
    if missing:
        fails.append(("PLAYER setting missing from the menu", missing))

    print("audit_dials - player settings vs design constants")
    print("=" * 60)
    print("  declared cvars           %4d" % len(declared))
    print("  archived                 %4d" % len(archived))
    print("  player settings (menu)   %4d" % len(in_menu))
    print("  design constants hidden  %4d" % (len(archived) - len(in_menu)))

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
