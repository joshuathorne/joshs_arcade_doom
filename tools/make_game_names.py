"""Generate csh_classes/names_games.txt: monster display names and weapon words for the conversions whose
actors carry no usable Tag, one function per game. Edit the curated tables in tools/names/ and rerun. A row
also corrects a misleading Tag, since CSH_Species.NameOf reads the table first: D4D's D4Spectre inherits
"Pinky" from D4Demon (3-D4D.pk3 ZD4D/Monsters/Demon.txt:67,359).

    tools/names/<game>.tsv          ClassName<TAB>DISPLAY NAME, one row per monster class
    tools/names/<game>_weapons.tsv  ClassName<TAB>WORD[<TAB>SLOT], one row per weapon class (optional); a
                                    SLOT lists the weapon in WeaponList for a game whose scripts hand out
                                    weapons that sit in no slot (Total Chaos); slot 0 stays unlisted

ROSTER games use their monster table as the whole hostile roster: a class missing from it scores no kill,
which keeps props the game flags as monsters out of the tally. A ROSTER table therefore lists tagged monsters
too (Brutal Wolfenstein's Doom monsters). TESTED games pick their table by a test instead of an id.
Usage: python tools/make_game_names.py"""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
NAMES = os.path.join(TOOLS, "names")
OUT = os.path.join(os.path.dirname(TOOLS), "csh_classes", "names_games.txt")

# file stem, CSH_GameId constant, function name, whether the table is the whole roster
GAMES = [
    ("d64ue", "CSH_GAME_D64UE", "D64", False),
    ("bwolf", "CSH_GAME_BWOLF", "Wolf", True),
    ("ashes", "CSH_GAME_ASHES", "Ashes", False),
    ("chaos", "CSH_GAME_CHAOS", "Chaos", True),
    ("siren", "CSH_GAME_SIREN", "Siren", False),
    ("d64rtr", "CSH_GAME_D64RTR", "Retribution", False),
    ("gsouls", "CSH_GAME_GSOULS", "Souls", False),
    ("titan", "CSH_GAME_TITAN", "Titan", False),
    ("d4d", "CSH_GAME_D4D", "D4D", False),
    ("argent", "CSH_GAME_ARGENT", "Argent", False),
    # The weapon mods. Each stem is a word apart from their class names (ROWeapon, GuncasterWeapon, MetaDoomWeapon,
    # HDWeapon and PainMonster are theirs), so a reader takes it for the arcade's own; the compiler resolves a member
    # function before a cast either way (VkDoom codegen.cpp:8408, :8473).
    ("ro", "CSH_GAME_RO", "Overkill", False),
    ("guncaster", "CSH_GAME_GUNCASTER", "Dragon", False),
    ("trailblazer", "CSH_GAME_TRAILBLAZER", "Blazer", False),
    ("painslayer", "CSH_GAME_PAINSLAYER", "Painslayer", False),
    ("metadoom", "CSH_GAME_METADOOM", "Meta", False),
    ("hd", "CSH_GAME_HD", "Hideous", False),
]

# Monster tables for games told apart by a test rather than an id, asked before the id's table and passed over
# when they lack the class: Brutal Doom Platinum, Brutal Doom v21, LiTDoom and Black Edition run as Doom (CSH_Game.Id),
# and CSH_Game.BDP, CSH_Game.BD21, CSH_Game.LitDoom and CSH_Game.BDBE name them.
TESTED = [
    ("bdp", "CSH_Game.BDP()", "Bdp"),
    ("bd21", "CSH_Game.BD21()", "Bd21"),
    ("litdoom", "CSH_Game.LitDoom()", "LitDoom"),
    ("bdbe", "CSH_Game.BDBE()", "Bdbe"),
    # Project Malice loads over any game; its table is asked first wherever it is loaded.
    ("malice", "CSH_Game.Malice()", "Malice"),
    # Pandemonia's monsters, under any weapons; one class lacks a Tag of its own.
    ("pand", "CSH_Game.PandMonsters()", "Pand"),
    # After Doom's monsters, beside PB's or Doom's; a third of them lack a Tag (tools/names/afterdoom.tsv).
    ("afterdoom", "CSH_Game.AfterDoom()", "AfterDoom"),
]


SLOTS = {}         # weapon class -> slot, from a third column


def table(path):
    """{class: name} from a two-column tsv (a third, the slot, goes to SLOTS); exits on a duplicate class
    (ZScript names ignore case)."""
    rows = {}
    seen = {}
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) not in (2, 3) or not parts[0] or not parts[1]:
                sys.exit(f"{path}:{n}: expected ClassName<TAB>NAME[<TAB>SLOT]")
            if len(parts) == 3:
                SLOTS[parts[0].strip()] = int(parts[2])
            cls, name = parts[0].strip(), parts[1].strip().upper()
            if '"' in name or "\\" in name:
                sys.exit(f"{path}:{n}: quote or backslash in a name")
            key = cls.lower()
            if key in seen:
                sys.exit(f"{path}:{n}: {cls} repeats line {seen[key]}")
            seen[key] = n
            rows[cls] = name
    return rows


def switch(fn, rows, indent="\t"):
    out = [f"{indent}private clearscope static String {fn}(Name cls)", f"{indent}{{"]
    if rows:
        out += [f"{indent}\tswitch(cls)", f"{indent}\t{{"]
        for cls in sorted(rows, key=lambda c: (rows[c], c.lower())):
            out.append(f"{indent}\t\tcase '{cls}': return \"{rows[cls]}\";")
        out.append(f"{indent}\t}}")
    out += [f"{indent}\treturn \"\";", f"{indent}}}"]
    return out


def main():
    monsters = {g: table(os.path.join(NAMES, g + ".tsv")) for g, _, _, _ in GAMES}
    weapons = {g: table(os.path.join(NAMES, g + "_weapons.tsv")) for g, _, _, _ in GAMES}
    tested = {g: table(os.path.join(NAMES, g + ".tsv")) for g, _, _ in TESTED}

    out = [
        "// Generated by tools/make_game_names.py from tools/names/*.tsv; edit those and rerun, never this file.",
        "// Monster names and weapon words for the conversions whose actors carry no usable Tag or a misleading one.",
        "class CSH_GameNames",
        "{",
        "\t// The running game's name for a monster class; \"\" when its table lacks the class.",
        "\tclearscope static String Of(Name cls)",
        "\t{",
    ]
    for g, test, fn in TESTED:
        if tested[g]:
            out += [f"\t\tif({test})", "\t\t{", f"\t\t\tString own = {fn}Monster(cls);",
                    "\t\t\tif(own.Length() > 0) return own;", "\t\t}", ""]
    out += [
        "\t\tswitch(CSH_Game.Id())",
        "\t\t{",
    ]
    for g, gid, fn, _ in GAMES:
        if monsters[g]:
            out.append(f"\t\t\tcase {gid}: return {fn}Monster(cls);")
    out += ["\t\t}", "\t\treturn \"\";", "\t}", ""]

    out += [
        "\t// The running game's word for a weapon class; \"\" when its table lacks the class.",
        "\tclearscope static String Weapon(Name cls)",
        "\t{",
        "\t\tswitch(CSH_Game.Id())",
        "\t\t{",
    ]
    for g, gid, fn, _ in GAMES:
        if weapons[g]:
            out.append(f"\t\t\tcase {gid}: return {fn}Weapon(cls);")
    out += ["\t\t}", "\t\treturn \"\";", "\t}", ""]

    out += [
        "\t// The running game's weapons as \"Class:slot:WORD|...\" for a game whose scripts hand them out, so the PDA's",
        "\t// ARMORY can list them; \"\" for every other game.",
        "\tclearscope static String WeaponList()",
        "\t{",
        "\t\tswitch(CSH_Game.Id())",
        "\t\t{",
    ]
    for g, gid, fn, _ in GAMES:
        listed = [(c, SLOTS[c]) for c in weapons[g] if SLOTS.get(c, 0) > 0]
        if listed:
            out.append(f"\t\t\tcase {gid}: return \"" + "|".join(f"{c}:{sl}:{weapons[g][c]}" for c, sl in listed)
                       + "\";")
    out += ["\t\t}", "\t\treturn \"\";", "\t}", ""]

    out += [
        "\t// True when the running game's monster table is its whole hostile roster.",
        "\tclearscope static bool Roster()",
        "\t{",
        "\t\tswitch(CSH_Game.Id())",
        "\t\t{",
    ]
    roster = [gid for g, gid, _, r in GAMES if r and monsters[g]]
    for gid in roster:
        out.append(f"\t\t\tcase {gid}:")
    if roster:
        out.append("\t\t\t\treturn true;")
    out += ["\t\t}", "\t\treturn false;", "\t}"]

    for g, _, fn, _ in GAMES:
        if monsters[g]:
            out.append("")
            out += switch(fn + "Monster", monsters[g])
        if weapons[g]:
            out.append("")
            out += switch(fn + "Weapon", weapons[g])
    for g, _, fn in TESTED:
        if tested[g]:
            out.append("")
            out += switch(fn + "Monster", tested[g])
    out += ["}", ""]

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    for g, _, _, _ in GAMES:
        print(f"{g:6} {len(monsters[g]):4} monsters  {len(set(monsters[g].values())):3} names  "
              f"{len(weapons[g]):3} weapons")
    for g, _, _ in TESTED:
        print(f"{g:6} {len(tested[g]):4} monsters  {len(set(tested[g].values())):3} names")
    print("wrote " + OUT)


if __name__ == "__main__":
    main()
