"""Checks that a mod's menu names exactly its player-settings set (MODS) and that each is archived (only `noarchive` clears CVAR_ARCHIVE, d_main.cpp:1777).
Run: python tools/audit_dials.py [MOD_DIR]   (MOD_DIR defaults to this mod)
Exit 0 when clean, 1 on any failure.
"""
import io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".."))

# Player settings: feature toggles, placement, volume, chain-tier rewards. Balance and timing stay design constants.
ARCADE = {
    # cancel system toggles and presentation
    "csh_critical_enabled", "csh_perfect_enabled", "csh_cancel_deliberate",
    "csh_cancel_on_melee", "csh_cancel_on_punch", "csh_cancel_on_kick", "csh_cancel_on_airkick",
    "csh_cancel_on_dropkick", "csh_cancel_on_slide", "csh_cancel_on_groin", "csh_cancel_on_close", "csh_theme_choice",
    "csh_cancel_vol",
    # features
    "csh_score_enabled", "csh_style_enabled", "csh_zone_enabled",
    "csh_elem_enabled", "csh_elem_combos", "csh_slowmo_enabled",
    "csh_powers_enabled", "csh_champ_enabled", "csh_gk_enabled",
    "csh_parry_enabled", "csh_range_enabled",
    "csh_replay_enabled",
    # which shots are recognized
    "csh_headshots_enabled", "csh_backstab_enabled", "csh_airshot_enabled",
    "csh_overkill_enabled", "csh_revenge_enabled", "csh_scoped_enabled",
    # loadout
    "csh_loadout_enabled", "csh_vision_enabled", "csh_altfire_enabled",
    "csh_loadout_label",
    # screen and sound
    "csh_callouts", "csh_hud",
    "csh_score_callouts", "csh_style_callouts", "csh_equip_callouts",
    "csh_score_floaters",
    "csh_mark_enabled", "csh_mark_glow", "csh_combo_ring", "csh_elem_pips",
    "csh_comic_enabled",
    # map title card and threat panel
    "csh_mapcard", "csh_mapcard_scale",
    "csh_threat_panel", "csh_threat_aimed", "csh_threat_scale",
    "csh_threat_x", "csh_threat_y", "csh_threat_mode",
    "csh_callout_scale",
    "csh_elem_pipscale", "csh_sting_vol",
    # the HUD
    "csh_score_hud", "csh_score_x", "csh_score_y",
    "csh_score_hudpanel",
    "csh_score_hudscale",
    # results and records
    "csh_tally_page",
    # chain rewards
    "csh_powers_autouse", "csh_pwr_tier2", "csh_pwr_tier3", "csh_pwr_tier4",
    "csh_pwr_tier6", "csh_pwr_tier8",
    # Debug cvars (csh_debug_*) are console-only and `noarchive`.
}

PDA = {
    # device appearance and behavior
    "pda_skin", "pda_nav", "pda_nav_edge", "pda_rail_names", "pda_layout_tab", "pda_layout_side", "pda_chrome_on",
    "pda_mainmenu",
    "pda_backdrop_opening", "pda_backdrop_intermission",
    "pda_key_icons", "pda_pad_style",
    "pda_reveal",
    "pda_cc_bridge", "pda_title_quiet", "pda_unlock_all",
    # automap overlay
    "pda_map_overlay", "pda_map_overlay_view", "pda_map_style", "pda_map_markscale",
    # autosave: off or one of three presets
    "temporal_autosave",
    # pda_dev and temporal_dev are console-only readouts.
}

COOK_GRENADES = {
    "cookgren_cook", "cookgren_fuse",
    # the countdown
    "cookgren_countdown", "cookgren_location", "cookgren_color", "cookgren_x", "cookgren_y", "cookgren_size",
    # cookgren_debug is a console-only readout.
}

METEOR_SMASH = {
    "meteor_enabled", "meteor_parry",
    # controls
    "meteor_crouch", "meteor_punch", "meteor_ledge", "meteor_kick", "meteor_aim", "meteor_bullettime",
    # the look
    "meteor_fists", "meteor_dip", "meteor_lines", "meteor_gauge", "meteor_tile_x", "meteor_tile_y",
    "meteor_bar_x", "meteor_bar_y", "meteor_gauge_scale", "meteor_wave", "meteor_shake",
    # meteor_debug is a console-only readout.
}

ELEMENTS = {
    "elements_toxic", "elements_frost", "elements_nukage", "elements_caustic","elements_barrels", "elements_emp_jam", "elements_prop_voxels",
    # how hard an EMP scrambles the screen
    "elements_hud_static",
    # gamepad rumble on or off
    "elements_rumble",
    # the EMP readout: whether it shows, where, how big
    "elements_emp_readout", "elements_emp_readout_x", "elements_emp_readout_y", "elements_emp_readout_size",
    # the chemical fire, its smoke volume, the frozen barrels' fog, frost on floors and its vapor, each on or off; the
    # fire's art, new or classic
    "elements_chem_fire", "elements_smoke_volume", "elements_barrel_fog", "elements_frost_floor", "elements_frost_vapor",
    "elements_fire_art",
    # elements_debug is a console-only readout.
}

SCOPE = {
    "scope_enable",
    # scope_debug is a console-only readout; scope_mag_* are design constants.
}

FIRST_PERSON_ROLLING = {
    "fproll_enabled", "fproll_air", "fproll_turnaround", "fproll_ram", "fproll_strike", "fproll_buzzsaw", "fproll_bt_shoot",
    "fproll_dodge", "fproll_blur",
    # fproll_debug is a console-only readout; the roll's timing, speeds, sizes and blur length are design constants.
}

DASH = {
    "dash_slide", "dash_roll", "dash_strike",
    # dash_debug is a console-only readout; the tap window, speeds, damage and windows are design constants.
}

# pb_third_person_executions: the switch and its chance; cl_fatalityspeed, the reaches and the FOV are design constants.
THIRD_PERSON_EXECUTIONS = {"third_person_executions", "third_person_executions_chance"}

# Mod folder name -> (cvar prefixes it declares, player-settings set name, set).
# pda_themes: the demo switch; its themes follow the PDA's Navigation and Bar Position.
PDA_THEMES = {"pda_themes_demo"}
# haptics: none; the engine's haptics_* settings apply.
HAPTICS = set()
# intent_sim: none; a measuring harness driven from the console, shipped in no profile.
INTENT_SIM = set()

MODS = {
    "joshs_arcade_doom": (("csh_",), "ARCADE", ARCADE),
    "pda": (("pda_", "temporal_"), "PDA", PDA),
    "pda_themes": (("pda_themes_",), "PDA_THEMES", PDA_THEMES),
    "cook_grenades": (("cookgren_",), "COOK_GRENADES", COOK_GRENADES),
    "pb_meteor_smash": (("meteor_",), "METEOR_SMASH", METEOR_SMASH),
    "pb_elements": (("elements_",), "ELEMENTS", ELEMENTS),
    "haptics": (("haptics_hpt_",), "HAPTICS", HAPTICS),
    "pb_scope": (("scope_",), "SCOPE", SCOPE),
    "first_person_rolling": (("fproll_",), "FIRST_PERSON_ROLLING", FIRST_PERSON_ROLLING),
    "pb_dash": (("dash_",), "DASH", DASH),
    "pb_third_person_executions": (("third_person_executions",), "THIRD_PERSON_EXECUTIONS", THIRD_PERSON_EXECUTIONS),
    "intent_sim": (("sim_",), "INTENT_SIM", INTENT_SIM),
}

# Option menu items whose second argument is a command, a menu or a color (optionmenuitems.zs:111-627).
NOT_A_CVAR = {"command", "safecommand", "submenu", "statictext",
              "statictextswitchable", "control", "mapcontrol"}

ITEM = re.compile(r'^\s*(\w+)\s+"[^"]*"\s*,\s*"?([A-Za-z_]\w*)"?', re.M)


def read(name):
    """The file's text; "" for a mod without it (a mod with no MENUDEF has no menu)."""
    p = os.path.join(ROOT, name)
    if not os.path.exists(p):
        return ""
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return io.open(p, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    raise SystemExit("cannot read " + p)


def main():
    mod = os.path.basename(ROOT)
    if mod not in MODS:
        raise SystemExit("audit_dials: no player-settings set for %s in MODS" % mod)
    prefixes, setname, player = MODS[mod]

    cvarinfo = read("cvarinfo.txt")
    menu = re.sub(r"//[^\n]*", "", read("menudef.txt"))

    declared, archived = {}, set()
    for i, ln in enumerate(cvarinfo.split("\n"), 1):
        m = re.match(r"\s*((?:server|user|nosave|noarchive|cheat|latch|\s)+)\s*"
                     r"(?:bool|int|float|string|color)\s+(\w+)", ln)
        if not m:
            continue
        declared[m.group(2)] = i
        # CVARINFO starts at CVAR_ARCHIVE (d_main.cpp:1761); `nosave` adds CVAR_CONFIG_ONLY (d_main.cpp:1789) and still writes the ini (gameconfigfile.cpp:841, read at :744).
        if "noarchive" not in m.group(1):
            archived.add(m.group(2))

    named = set(m.group(2) for m in ITEM.finditer(menu)
                if m.group(1).lower() not in NOT_A_CVAR
                and m.group(2).startswith(prefixes))
    in_menu = named & set(declared)

    fails = []

    # A menu entry for an undeclared cvar does nothing.
    ghost = sorted(named - set(declared))
    if ghost:
        fails.append(("menu names a cvar that is not declared", ghost))

    exposed = sorted(in_menu - player)
    if exposed:
        fails.append(("DESIGN CONSTANT exposed in the menu "
                      "(add to %s only if it is really a preference)" % setname, exposed))

    # Undeclared set names are reported apart from missing menu rows.
    ghosts = sorted(player - set(declared))
    if ghosts:
        fails.append(("%s names a cvar that is not declared anywhere - "
                      "delete it from the set" % setname, ghosts))

    missing = sorted(player - in_menu - set(ghosts))
    if missing:
        fails.append(("%s setting missing from the menu" % setname, missing))

    # An unarchived menu cvar resets to its default every launch.
    unsaved = sorted(in_menu - archived)
    if unsaved:
        fails.append(("menu setting is `noarchive`, so it cannot be saved "
                      "(drop the flag)", unsaved))

    print("audit_dials %s - player settings vs design constants" % mod)
    print("=" * 60)
    print("  declared cvars           %4d" % len(declared))
    print("  archived (in the ini)    %4d" % len(archived))
    print("  player settings (menu)   %4d" % len(in_menu))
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
