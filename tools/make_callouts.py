"""Generates the callout PNGs: 200x200 RGBA, the word fitted into a ~186x46 band centered at y=100.

Run (cwd anywhere but E:/tmp; Pillow, plus numpy for the theme sets):
  python tools/make_callouts.py                  default set only, into graphics/
  python tools/make_callouts.py --set ghost      default set, and graphics/callouts/ghost/ (also facet, praetor)
  python tools/make_callouts.py --set all        default set, and every set of the arcade's own
  python tools/make_callouts.py --set <set> --root ../arcade_themes
                                                 a theme module's set, into that tree
  python tools/make_callouts.py --set all --only csh_smash,csh_cooked
                                                 the named entries alone, every other file left as it is
  python tools/make_callouts.py --set all --sheet E:/tmp
                                                 also writes callouts_sheet_<set>.png there: each callout
                                                 at 1x over mid-gray and over a dark noisy ground, and at
                                                 0.65x over the dark ground

Every set writes the same filenames, one per entry of CALLOUTS, so the runtime swaps the folder. The default set is
Impact (C:/Windows/Fonts/impact.ttf) capitals, sheared for lean, black outline, flat fill; it matches the original
Critical.png/Headshot.png layout (fills (34,255,4) and (255,4,4)); originals are in the 1.2 folder. Every other set
is drawn by its renderer (theme_plugin.py): the arcade's own in tools/themes/, a theme module's under --root. A theme
set keeps each state's fill color, so a callout reads as the same state in every theme; the renderer's WORDS rename
a word and its BANGS set the "!" count.
"""
import argparse
import theme_plugin as TP
import os
import sys
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/impact.ttf"
CANVAS = 200
BAND_W = 186          # max content width
MAX_PT = 76
SHEAR = 0.22          # forward lean, ~12 degrees
SS = 4                # supersample factor for clean edges

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "graphics")


def fit_font(text, stroke, max_pt=MAX_PT):
    """Largest point size whose stroked width still fits the band."""
    lo, hi, best = 8, max_pt, 8
    while lo <= hi:
        mid = (lo + hi) // 2
        f = ImageFont.truetype(FONT, mid * SS)
        l, t, r, b = f.getbbox(text, stroke_width=stroke * SS)
        w = (r - l) / SS
        # Budget for the width the shear adds.
        if w + (b - t) / SS * SHEAR <= BAND_W:
            best, lo = mid, mid + 1
        else:
            hi = mid - 1
    return best


def render(text, fill, outline=(0, 0, 0), stroke=5, band_h=46, max_pt=MAX_PT):
    pt = fit_font(text, stroke, max_pt)
    font = ImageFont.truetype(FONT, pt * SS)

    big = Image.new("RGBA", (CANVAS * SS * 2, CANVAS * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.text((big.width // 2, big.height // 2), text, font=font,
           fill=fill + (255,), anchor="mm",
           stroke_width=stroke * SS, stroke_fill=outline + (255,))

    # Shear about the vertical center.
    cy = big.height / 2
    big = big.transform(big.size, Image.AFFINE,
                        (1, SHEAR, -SHEAR * cy, 0, 1, 0),
                        resample=Image.BICUBIC)

    bb = big.getbbox()
    if not bb:
        raise SystemExit("empty render for %r" % text)
    crop = big.crop(bb)

    w, h = crop.size
    scale = min(BAND_W * SS / w, band_h * SS / h)
    crop = crop.resize((max(1, int(w * scale / SS)), max(1, int(h * scale / SS))),
                       Image.LANCZOS)

    out = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    out.paste(crop, ((CANVAS - crop.width) // 2, 100 - crop.height // 2), crop)
    return out


# lump name -> (text, fill color)
CALLOUTS = {
    # Cancel art; the lump keeps the name Critical because GetGraphic names it and audit_art_names checks it.
    "Critical":       ("CANCEL!!!",     (34, 255, 4)),
    "Headshot":       ("HEADSHOT!!!",   (255, 4, 4)),
    "csh_perfect":    ("PERFECT CANCEL", (255, 226, 0)),
    "csh_backstab":   ("BACKSTAB!!!",   (196, 72, 255)),
    "csh_overkill":   ("OVERKILL!!!",   (255, 94, 0)),
    "csh_airshot":    ("AIRSHOT!!!",    (0, 222, 255)),
    "csh_pointblank": ("POINT BLANK!!", (0, 255, 142)),
    "csh_longshot":   ("LONG SHOT!!!",  (74, 146, 255)),

    # Magnified shots, two tiers. HUD colors: CR_GREEN, CR_TEAL.
    "csh_scoped":     ("SCOPED!!!",     (60, 255, 120)),
    "csh_sighted":    ("SIGHTED!!!",    (90, 230, 190)),

    "csh_revenge":    ("REVENGE!!!",    (255, 0, 122)),

    # The "Execution" damage type: the GloryKills add-on's and the Doom 2016 games' glory kill, and PB's own
    # execution under its own word (CSH_Finishers.Word).
    "csh_glorykill":  ("GLORY KILL!!",  (255, 120, 0)),
    "csh_execution":  ("EXECUTION!!",   (255, 120, 0)),
    "csh_ripandtear": ("RIP AND TEAR!", (255, 40, 40)),
    # The Doom 2016 games' chainsaw kill, scored as a glory kill (CSH_FIN_SAW).
    "csh_sawglorykill": ("SAW GLORY KILL!", (255, 120, 0)),
    # PB's wall kick fatality, and an execution of a monster the player's kick floored (CSH_Finishers.Refine).
    "csh_wallstomp":  ("WALL STOMP!!",  (255, 150, 40)),
    "csh_kickdown":   ("KICKDOWN EXECUTION!", (255, 200, 0)),

    # GloryKills execution-class kills; see its AGENTS.md damage-type table.
    "csh_crucible":   ("CRUCIBLE!!!",   (90, 220, 255)),
    "csh_bloodpunch": ("BLOOD PUNCH!",  (255, 60, 90)),
    "csh_brutality":  ("BRUTALITY!!!",  (255, 30, 30)),
    "csh_newrecord":  ("NEW RECORD!!",  (255, 215, 0)),

    # GloryKills equipment launcher.
    "csh_flamebelch": ("FLAME BELCH!",  (255, 140, 0)),
    "csh_icebomb":    ("ICE BOMB!!!",   (120, 225, 255)),

    # Elemental status procs and combos, keyed on PB damage types.
    "csh_ignited":    ("IGNITED!!!",    (255, 118, 10)),
    "csh_frozen":     ("FROZEN!!!",     (90, 215, 255)),
    "csh_shocked":    ("SHOCKED!!!",    (255, 232, 40)),
    "csh_corroded":   ("CORRODED!!!",   (140, 255, 40)),

    # Blast element (PB explosives). Color matches the pip and the DamBrick damage number.
    "csh_concussed":  ("CONCUSSED!!",   (255, 120, 95)),

    # Stylish moves. Kick is a damage type (MELEE.dec:1477); KnifeSwing and PB_Thrown* match by class name;
    # a slide is CSH_Game.SlideHit.
    "csh_kick":       ("KICK!!!",       (255, 214, 0)),
    "csh_slide":      ("SLIDE!!!",      (255, 150, 50)),
    "csh_knife":      ("KNIFE!!!",      (215, 235, 255)),
    # The KNIFE state where the game's swing is a chainsaw or a hammer, and the weapon mods' own swings
    # (CSH_ShotStates.SwingWord; user's words, 2026-12-19).
    "csh_saw":        ("SAW!!!",        (215, 235, 255)),
    "csh_hammer":     ("HAMMER!!!",     (215, 235, 255)),
    "csh_mace":       ("MACE!!!",       (215, 235, 255)),
    "csh_caber":      ("CABER!!!",      (215, 235, 255)),
    "csh_bat":        ("BAT!!!",        (215, 235, 255)),
    "csh_blade":      ("BLADE!!!",      (215, 235, 255)),
    "csh_machete":    ("MACHETE!!!",    (215, 235, 255)),
    "csh_cleave":     ("CLEAVE!!!",     (215, 235, 255)),
    # Project Brutality's chainsaw slashes (CSH_Game.SawPart; user, 2026-12-21).
    "csh_slash":      ("SLASH!!!",      (215, 235, 255)),
    "csh_thrown":     ("THROWN!!!",     (0, 220, 190)),
    # A shot into a monster the player's kick knocked into the air: the head, and PB's groin zone.
    "csh_jugglehead":  ("JUGGLE HEADSHOT!", (255, 70, 40)),
    "csh_jugglegroin": ("JUGGLE NUTSHOT!",  (255, 110, 170)),

    # Moves from other mods: Meteor Smash's blast, and a grenade Cook Grenades reports cooked.
    # Meteor Smash's callouts read METEOR, and its Electrical element ELECTRO (user, 2026-12-17).
    "csh_smash":      ("METEOR!!!",     (255, 130, 30)),
    "csh_slidesmash": ("SLIDE METEOR!", (255, 130, 30)),
    # Meteor Smash by level and element (CSH_Feedback.SmashArt), each element in its fill here (IGNITED, FROZEN,
    # SHOCKED, CORRODED) so the word matches its hit count's tag.
    "csh_smash_fire":       ("INFERNO METEOR!",       (255, 118, 10)),
    "csh_smash_ice":        ("CRYO METEOR!!",         (90, 215, 255)),
    "csh_smash_shock":      ("ELECTRO METEOR!",       (255, 232, 40)),
    "csh_smash_toxic":      ("TOXIC METEOR!!",        (140, 255, 40)),
    "csh_supersmash":       ("SUPER METEOR!!",        (255, 130, 30)),
    "csh_supersmash_fire":  ("SUPER INFERNO METEOR!", (255, 118, 10)),
    "csh_supersmash_ice":   ("SUPER CRYO METEOR!",    (90, 215, 255)),
    "csh_supersmash_shock": ("SUPER ELECTRO METEOR!", (255, 232, 40)),
    "csh_supersmash_toxic": ("SUPER TOXIC METEOR!",   (140, 255, 40)),
    "csh_cooked":     ("COOKED!!!",     (255, 70, 30)),

    # Parries, from the optional Parry mod. Matches CSH_ShotStates.GetColor
    # (Font.CR_SAPPHIRE) and the starburst tint Color(85, 150, 215, 255).
    "csh_parry":      ("PARRY!!!",      (150, 215, 255)),

    # Returned-shot outcomes, from Parry_Impact.
    "csh_returned":   ("RETURNED!!!",   (105, 180, 255)),
    "csh_parrykill":  ("PARRY KILL!",   (170, 225, 255)),
    "csh_soulpunt":   ("SOUL PUNT!!",   (140, 235, 205)),

    # Boss outcomes of a returned shot. Matches CSH_ShotStates.GetTint.
    "csh_stagger":    ("STAGGER!!",     (255, 216, 160)),
    "csh_jammed":     ("JAMMED!!!",     (255, 90, 40)),
    "csh_meteor":     ("METEOR!!!",     (255, 150, 40)),

    # Mikk-'s Champions: one graphic for all 17 affixes x 5 mutations; the affix is drawn above it as text.
    "csh_champion":   ("CHAMPION!!",    (255, 190, 40)),

    # A damage source this chain has not used yet.
    "csh_style":      ("STYLE!!!",      (255, 120, 255)),

    "csh_tauntkill":  ("TAUNT KILL!",   (255, 80, 200)),
    "csh_dashkill":   ("DASH KILL!!",   (140, 255, 90)),
    "csh_slidekill":  ("SLIDE KILL!",   (255, 150, 50)),
    # A kill soon after the Dash module's crouch-tap dash in a slide (CSH_DashListener), and after a slide's second.
    "csh_dashslide":       ("DASH SLIDE!",        (255, 150, 50)),
    "csh_doubledashslide": ("DOUBLE DASH SLIDE!", (255, 150, 50)),
    "csh_slidedodge": ("SLIDE DODGE!",  (110, 200, 255)),
    # A shot passing under a jump (CSH_ScoreHandler.Dodge), in SLIDE DODGE's blue.
    "csh_jumpdodge":  ("JUMP DODGE!",   (110, 200, 255)),
    # Gun Bonsai's weapon level-up (CSH_ScoreHandler.BonsaiLevel).
    "csh_levelup":    ("LEVEL UP!!",    (255, 205, 40)),

    # Elemental kills (CSH_ElemKill), each in its element's fill: Blast, Electric, Fire, Acid; LI-ION in the
    # lithium-ion bank's white-hot thermite; CHEMICAL FIRE in the yellow-green of Elements' burning crates, TOXIC SMOKE
    # in its smoke's gray-green (each also its first-hit callout, CSH_Feedback.ChemFireHit).
    "csh_liion":         ("LI-ION PUNCTURE!", (255, 200, 90)),
    "csh_chemfire":      ("CHEMICAL FIRE!",  (200, 235, 60)),
    "csh_toxicsmoke":    ("TOXIC SMOKE!",    (185, 205, 150)),
    "csh_chainreaction": ("CHAIN REACTION!", (255, 120, 95)),
    "csh_shortcircuit":  ("SHORT CIRCUIT!",  (255, 232, 40)),
    "csh_spreadfire":    ("SPREAD FIRE!",    (255, 118, 10)),
    "csh_melted":        ("MELTED!!!",       (140, 255, 40)),
    "csh_scenery":       ("SCENERY!!!",      (255, 120, 95)),

    # The weapon mods' own kills (CSH_ModKill; user's words, 2026-12-19): Painslayer's stake in its wood, Guncaster's
    # Goomba stomp in CR_GREEN, Russian Overkill's blast jump in the Blast element's fill. Painslayer's frozen kill shows
    # csh_shatter.
    "csh_pinned":        ("PINNED!!!",       (235, 175, 95)),
    "csh_goombastomp":   ("GOOMBA STOMP!",   (120, 230, 90)),
    "csh_blastjump":     ("BLAST JUMP!!",    (255, 120, 95)),
    # Round two (user's words, 2026-12-19): MetaDoom's meathook in raw red, Trailblazer's returning Macheterang in gold,
    # Painslayer's Demon Morph in deep red, the named combos of Russian Overkill and Painslayer in purple, the combo's
    # own name drawn above it as text.
    "csh_meathook":      ("MEATHOOK!!",      (230, 70, 70)),
    "csh_boomerang":     ("BOOMERANG!!",     (255, 200, 60)),
    "csh_demon":         ("DEMON!!!",        (200, 20, 20)),
    "csh_combo":         ("COMBO!!!",        (200, 110, 255)),
    # Brutal Doom's own kills and moves (CSH_ModKill, CSH_FIN_STEALTH, CSH_ScoreHandler.ShieldBlocked and Curbstomped):
    # v21's held body and what it does in blood red, Platinum's backsmack in BACKSTAB's purple, its uppercut in gold, a
    # vehicle's kill in orange.
    "csh_stealthkill":   ("STEALTH KILL!",   (196, 72, 255)),
    "csh_curbstomp":     ("CURBSTOMP!!",     (230, 70, 70)),
    "csh_humanshield":   ("HUMAN SHIELD!",   (230, 70, 70)),
    "csh_shieldkill":    ("SHIELD KILL!",    (230, 70, 70)),
    "csh_meatmissile":   ("MEAT MISSILE!",   (230, 70, 70)),
    "csh_backsmack":     ("BACKSMACK!!",     (196, 72, 255)),
    "csh_uppercut":      ("UPPERCUT!!",      (255, 200, 60)),
    "csh_roadkill":      ("ROADKILL!!",      (255, 150, 50)),
    # A punch or kick on a monster clinging to a wall or ceiling (CSH_ScoreHandler.SpiderSquashed), in a bile green.
    "csh_spidersquash":  ("SPIDER SQUASH!!", (170, 220, 60)),
    # First Person Rolling's moves (CSH_FPRollListener) and the Dash module's rolls and punch (CSH_DashListener): roll
    # kills in DASH KILL's green, the strikes in gold, the tackle
    # in orange, the dodge in SLIDE DODGE's blue, the bullet-time shots in cyan, the Buzzsaw in orange-red.
    "csh_rollkill":      ("ROLL KILL!",      (140, 255, 90)),
    "csh_dashroll":       ("DASH ROLL!",        (140, 255, 90)),
    "csh_doubledashroll": ("DOUBLE DASH ROLL!", (140, 255, 90)),
    "csh_rolldodge":     ("ROLL DODGE!",     (110, 200, 255)),
    "csh_tackle":        ("TACKLE!!!",       (255, 150, 50)),
    "csh_tacklekill":    ("TACKLE KILL!",    (255, 150, 50)),
    "csh_rollkick":      ("ROLL KICK!!",     (255, 200, 60)),
    "csh_rollpunch":     ("ROLL PUNCH!",     (255, 200, 60)),
    "csh_dashpunch":     ("DASH PUNCH!",     (255, 200, 60)),
    "csh_rollshot":      ("ROLL SHOT!!",     (90, 230, 255)),
    "csh_flipshot":      ("FLIP SHOT!!",     (90, 230, 255)),
    # The Buzzsaw's kills in the sparks' orange-red.
    "csh_buzzsaw":       ("BUZZSAW!!!",      (255, 90, 30)),
    "csh_dashbuzzsaw":   ("DASH BUZZSAW!!",  (255, 90, 30)),

    "csh_shatter":    ("SHATTER!!!",    (190, 245, 255)),
    "csh_inferno":    ("INFERNO!!!",    (255, 70, 0)),
    "csh_overload":   ("OVERLOAD!!!",   (255, 255, 120)),
    "csh_meltdown":   ("MELTDOWN!!!",   (190, 255, 0)),
    "csh_firestorm":  ("FIRESTORM!!",   (255, 170, 60)),
    "csh_prism":      ("PRISM!!!",      (235, 120, 255)),
}

# The chain multiplier is unbounded and drawn as text in the CSHARCADE font.


# Theme sets

BAND_H = 46

ROOT = None           # --root: the tree a run writes into, and where a theme module's renderers live


def set_text(P, name, text):
    """The word as renderer P draws it: its WORDS rename, its BANGS set the "!" count."""
    text = getattr(P, "WORDS", {}).get(name, text)
    word = text.rstrip("!")
    return word + "!" * getattr(P, "BANGS", 2) if text.endswith("!") else word


def write_game(game):
    P = TP.load(ROOT, game)
    TP.check_words(ROOT, game, P)
    out = os.path.join(OUT, "callouts", game)
    os.makedirs(out, exist_ok=True)
    made = []
    for name, (text, col) in CALLOUTS.items():
        img = P.callout(sys.modules[__name__], name, set_text(P, name, text), col)
        img.save(os.path.join(out, name + ".png"), optimize=True)
        made.append((name, img.getbbox()))
    clipped = [n for n, bb in made if not bb or bb[0] < 2 or bb[1] < 2 or bb[2] > CANVAS - 2 or bb[3] > CANVAS - 2]
    over = [n for n, bb in made if bb[2] - bb[0] > BAND_W + 2 or bb[3] - bb[1] > BAND_H + 2]
    print("%d %s graphics written to %s%s%s" % (len(made), game, os.path.normpath(out),
          "; CLIPPED: " + ", ".join(clipped) if clipped else "", "; OVER BAND: " + ", ".join(over) if over else ""))
    return out


# Contact sheets

def sheet(folder, path):
    """Each callout's band at 1x over mid-gray and over a dark noisy ground, and at 0.65x over the ground."""
    import numpy as np
    names = list(CALLOUTS)
    cw, ch, cols = 200, 64, 2
    cellw = cw * 2 + 140
    rows = (len(names) + cols - 1) // cols
    sh = Image.new("RGB", (cellw * cols, rows * ch), (128, 128, 128))
    rng = np.random.default_rng(7)
    lo = np.asarray(Image.fromarray((rng.random((rows * ch // 6 + 2, cellw * cols // 6 + 2)) * 255).astype(np.uint8))
                    .resize((cellw * cols, rows * ch), Image.BICUBIC)).astype(float)
    fine = rng.random((rows * ch, cellw * cols)) * 40
    tint = np.dstack([lo * 0.16 + fine, lo * 0.10 + fine * 0.8, lo * 0.08 + fine * 0.7]) + 4
    dark = Image.fromarray(np.clip(tint, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(sh)
    for i, n in enumerate(names):
        x0, y0 = (i % cols) * cellw, (i // cols) * ch
        im = Image.open(os.path.join(folder, n + ".png")).convert("RGBA")
        band = im.crop((0, 100 - ch // 2, 200, 100 + ch // 2))
        sh.paste(dark.crop((x0 + cw, y0, x0 + cellw, y0 + ch)), (x0 + cw, y0))
        sh.paste(band, (x0, y0), band)
        sh.paste(band, (x0 + cw, y0), band)
        small = band.resize((int(band.width * 0.65), int(band.height * 0.65)), Image.LANCZOS)
        sh.paste(small, (x0 + cw * 2 + 2, y0 + (ch - small.height) // 2), small)
        d.line([(x0 + cellw - 1, y0), (x0 + cellw - 1, y0 + ch)], fill=(70, 70, 70))
        d.text((x0 + 2, y0 + 1), n, fill=(200, 200, 200))
    sh.save(path)
    print("sheet", path)


def main():
    global OUT, ROOT
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", help="also write graphics/callouts/<set>/: %s, a renderer under --root's "
                    "tools/themes/, or all" % ", ".join(TP.BUILTIN))
    ap.add_argument("--sheet", metavar="DIR", help="write callouts_sheet_<set>.png into DIR")
    ap.add_argument("--root", metavar="DIR", help="mod tree to write into (default: the arcade); a theme module such as ../arcade_themes")
    ap.add_argument("--only", metavar="NAMES", help="comma-separated CALLOUTS entries to write; the rest stay as they are")
    args = ap.parse_args()

    if args.only:
        want = [n.strip() for n in args.only.split(",") if n.strip()]
        unknown = [n for n in want if n not in CALLOUTS]
        if unknown:
            raise SystemExit("not in CALLOUTS: " + ", ".join(unknown))
        for n in list(CALLOUTS):
            if n not in want:
                del CALLOUTS[n]

    folders = {}
    ROOT = args.root
    if args.root:
        OUT = os.path.join(args.root, "graphics")
    else:
        os.makedirs(OUT, exist_ok=True)
        made = []

        for name, (text, col) in CALLOUTS.items():
            img = render(text, col)
            p = os.path.join(OUT, name + ".png")
            img.save(p)
            made.append((name, img.getbbox()))

        for n, bb in made:
            print("%-20s %s" % (n, bb))
        print("%d graphics written to %s" % (len(made), os.path.normpath(OUT)))
        folders["default"] = OUT

    games = TP.sets(args.root, args.set)
    for g in games:
        folders[g] = write_game(g)

    if args.sheet:
        for s, folder in folders.items():
            sheet(folder, os.path.join(args.sheet, "callouts_sheet_%s.png" % s))


if __name__ == "__main__":
    main()
