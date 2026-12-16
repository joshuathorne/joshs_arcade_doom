"""Generates the callout PNGs: 200x200 RGBA, the word fitted into a ~186x46 band centered at y=100.

Run (cwd anywhere but E:/tmp; Pillow, plus numpy for the game sets):
  python tools/make_callouts.py                  default set only, into graphics/
  python tools/make_callouts.py --set hexen      default set, and graphics/callouts/hexen/
  python tools/make_callouts.py --set bloom      default set, and graphics/callouts/bloom/
  python tools/make_callouts.py --set ghost      default set, and graphics/callouts/ghost/
  python tools/make_callouts.py --set phosphor   default set, and graphics/callouts/phosphor/
  python tools/make_callouts.py --set all        default set and the four other sets
  python tools/make_callouts.py --set all --only csh_smash,csh_cooked
                                                 the named entries alone, every other file left as it is
  python tools/make_callouts.py --set all --sheet E:/tmp
                                                 also writes callouts_sheet_<set>.png there: each callout
                                                 at 1x over mid-gray and over a dark noisy ground, and at
                                                 0.65x over the dark ground

Every set writes the same filenames, one per entry of CALLOUTS, so the runtime swaps the folder.

| Set     | Face                                               | Treatment                                       |
| default | Impact (C:/Windows/Fonts/impact.ttf), capitals     | sheared for lean, black outline, flat fill      |
| hexen   | Manufacturing Consent (SIL OFL 1.1), small letters | Grimoire's GRIMHEXN carving: stone relief lit   |
|         |                                                    | from the upper left, grain, pits; dark lip and  |
|         |                                                    | shadow; upright                                 |
| bloom   | Charnel's CHAHEAD capitals, drawn with a pen from  | Charnel's gore paint: darker towards the foot,  |
|         | pda_themes/tools/make_fonts.py letters(), plus "!" | lit edge, wear; runs drip off stems and corners |
|         | and "-"; no font file                              | and go to blood; dark outline, shadow; upright  |
| ghost   | the PDA GHOST theme's GHOHEAD capitals, from       | a neon arcade HUD: the state's color, lit at   |
|         | pda/tools/make_fontghost.py head_glyph(), enlarged | the top with a pale core, scanlines, a red and  |
|         | in whole or half grid-pixel steps; no font file,   | a cyan ghost a pixel aside, a glow, a navy      |
|         | no anti-aliasing                                   | keyline; on PB's slanted navy plate with a blue |
|         |                                                    | frame, lit notched corners and a hatched bar    |
| phosphor| tools/phosphor.py's 7 by 9 capitals in the manner  | an old IBM green-screen: soft beam spots with   |
|         | of an IBM monochrome display; no font file         | faint scanlines, bloom and halation leaking     |
|         |                                                    | onto vignetted glass behind a honeycomb mesh,   |
|         |                                                    | grain, edges that fade; PHOSPHOR_TONE states at |
|         |                                                    | high or low intensity                           |

The default set matches the original Critical.png/Headshot.png layout (fills (34,255,4) and (255,4,4));
originals are in the 1.2 folder. A game set keeps each state's fill color, so a callout reads as the same
state in every game. Hexen ends a word in one "!", BlooM and GHOST in two; a word without "!" stays without.
SET_WORDS holds the words a game renames. Each game callout's grain, and GHOST's slipped slice, are seeded
by its set and lump name, so a rerun writes the same pixels.

GHOST letters keep one cap height, 33 pixels, and narrow their grid pixels from 3 to 1.5 wide to fit the
band; a half step alternates two whole widths, so the 2-pixel pen stays a whole 3 or 5 pixels, and the
plate's margin gives way before the letters narrow. Its palette is GH_*, after pda_classes/shell/ghost.txt;
GHOST_CALLOUT holds the build, and make_comic.py draws GHOST_COMIC with the same renderer. About one word in
five carries a slipped slice, a still form of the runtime's GHOST jitter.

The game sets need numpy. Hexen reads Manufacturing Consent from PDA_THEMES_FONTS (default
E:/tmp/grim/fonts; fetch with pda_themes/tools/fetch_fonts.py). Hexen and BlooM import letters(), blur()
and light() from ../pda_themes/tools; GHOST imports PATHS and head_glyph() from ../pda/tools. The script
only reads both folders and writes no bytecode into them.
"""
import argparse
import theme_plugin as TP
import os
import sys
import zlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "C:/Windows/Fonts/impact.ttf"
CANVAS = 200
BAND_W = 186          # max content width
MAX_PT = 76
SHEAR = 0.22          # forward lean, ~12 degrees
SS = 4                # supersample factor for clean edges

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "graphics")
THEMES = os.path.normpath(os.path.join(HERE, "..", "..", "pda_themes", "tools"))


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

    # Glory kills: the "Execution" damage type (PB fatalities and the GloryKills add-on).
    "csh_glorykill":  ("GLORY KILL!!",  (255, 120, 0)),
    "csh_ripandtear": ("RIP AND TEAR!", (255, 40, 40)),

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
    "csh_thrown":     ("THROWN!!!",     (0, 220, 190)),

    # Moves from other mods: Meteor Smash's blast, and a grenade Cook Grenades reports cooked.
    "csh_smash":      ("SMASH!!!",      (255, 130, 30)),
    "csh_cooked":     ("COOKED!!!",     (255, 70, 30)),

    # Parries, from the optional Parryable Projectiles mod. Matches CSH_ShotStates.GetColor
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
    "csh_slidedodge": ("SLIDE DODGE!",  (110, 200, 255)),

    "csh_shatter":    ("SHATTER!!!",    (190, 245, 255)),
    "csh_inferno":    ("INFERNO!!!",    (255, 70, 0)),
    "csh_overload":   ("OVERLOAD!!!",   (255, 255, 120)),
    "csh_meltdown":   ("MELTDOWN!!!",   (190, 255, 0)),
    "csh_firestorm":  ("FIRESTORM!!",   (255, 170, 60)),
    "csh_prism":      ("PRISM!!!",      (235, 120, 255)),
}

# The chain multiplier is unbounded and drawn as text in the CSHARCADE font.


# Game sets

SETS = ("hexen", "bloom", "ghost", "phosphor")

# Words a game renames; every other entry keeps its default word. The "!" count is set by BANGS.
SET_WORDS = {
    "hexen": {"csh_knife": "CLEAVE!", "csh_thrown": "HURLED!"},
    "bloom": {"csh_knife": "SKEWERED!", "csh_thrown": "TNT!"},
    "ghost": {"csh_perfect": "PERFECT!"},
    "phosphor": {},
}
BANGS = {"hexen": 1, "bloom": 2, "ghost": 2, "phosphor": 2}
# PHOSPHOR is monochrome: the top states burn at high intensity.
PHOSPHOR_TONE = {"csh_perfect": "high", "csh_glorykill": "high", "csh_ripandtear": "high",
                 "csh_newrecord": "high", "csh_parrykill": "high"}

BAND_H = 46
WR = 4                # work resolution of a game set, in pixels per final pixel

ROOT = None           # --root: the tree a run writes into, and where theme renderers live


def set_text(game, name, text):
    """The word as a game set draws it."""
    P = TP.load(ROOT, game)
    words = getattr(P, "WORDS", {}) if P else SET_WORDS[game]
    bangs = getattr(P, "BANGS", 2) if P else BANGS[game]
    text = words.get(name, text)
    word = text.rstrip("!")
    if game == "hexen":
        # Blackletter capitals read as other letters, so a Hexen word is all small letters, as in Grimoire.
        word = word.lower()
    return word + "!" * bangs if text.endswith("!") else word


def _themes():
    """numpy and the pda_themes helpers, imported on first use so the default set needs Pillow alone."""
    # pda_themes is read, never written: no bytecode cache lands in its tools/.
    sys.dont_write_bytecode = True
    if THEMES not in sys.path:
        sys.path.insert(0, THEMES)
    try:
        import numpy as np
        from make_grimoire import FONTS, blur, light
        from make_fonts import letters
    except ImportError as e:
        raise SystemExit("game sets need numpy and %s (%s)" % (THEMES, e))
    return np, FONTS, blur, light, letters


def noise(np, rng, h, w, cell, octaves=4, gain=0.55):
    """make_grimoire.noise on a generator of its own, so each callout's grain is fixed by its name."""
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for _ in range(octaves):
        gh, gw = max(2, int(h / cell) + 2), max(2, int(w / cell) + 2)
        g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8))
        out += (np.asarray(g.resize((w, h), Image.BICUBIC)).astype(float) / 127.5 - 1) * amp
        tot += amp
        amp *= gain
        cell = max(1.5, cell / 2)
    return out / tot


def dilate(np, a, r):
    """The mask grown by a disc of radius r pixels; its edge keeps the mask's anti-aliasing."""
    out = a.copy()
    ri = int(np.ceil(r))
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            if dx * dx + dy * dy <= r * r + 0.5:
                out = np.maximum(out, np.roll(np.roll(a, dy, 0), dx, 1))
    return out


def rgba(np, rgb, alpha):
    a = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)])
    return Image.fromarray(a.astype(np.uint8), "RGBA")


# Hexen: Manufacturing Consent, carved as Grimoire's GRIMHEXN headings.

HEXEN_PT = 220
HEXEN_WEIGHT = 2.5    # hi-res pixels the letter is grown by, so its hairlines hold at 1x


def hexen_mask(T, text):
    np, FONTS, *_ = T
    font = ImageFont.truetype(os.path.join(FONTS, "ManufacturingConsent-Regular.ttf"), HEXEN_PT)
    l, t, r, b = font.getbbox(text)
    im = Image.new("L", (r - l + 40, b - t + 40), 0)
    ImageDraw.Draw(im).text((20 - l, 20 - t), text, font=font, fill=255)
    a = dilate(np, np.asarray(im).astype(float), HEXEN_WEIGHT)
    im = Image.fromarray(a.astype(np.uint8))
    return im.crop(im.getbbox()), None


def hexen_paint(T, rng, a, col, foot):
    """A letter cut in stone and lit from the upper left: make_fonts.carved in the state's color."""
    np, _, blur, light, _ = T
    h, w = a.shape
    hgt = blur(a, 1.4 * WR) / 255 * 7 + noise(np, rng, h, w, 3 * WR, 3) * 0.45
    li, sp = light(hgt, 1.0, 0.42)
    grain = 0.90 + noise(np, rng, h, w, 1.2 * WR, 3) * 0.22
    # Pits knocked out of the face.
    pits = np.clip((noise(np, rng, h, w, 1.5 * WR, 2) - 0.45) * 4, 0, 1) * 0.35
    c = np.array(col, float)
    base = c * 0.86 + 6
    hi = c * 0.4 + 150
    rgb = base[None, None] * (li * grain * (1 - pits))[..., None]
    rgb += hi[None, None] * (np.clip(li - 1.0, 0, 1) * 0.7 + sp * 0.45)[..., None]
    return rgb


# BlooM: Charnel's CHAHEAD capitals and gore.

PEN = 1.75            # of a letter's 10; Charnel's headings use 1.5
GAP = 1.0             # between letters, in a letter's units
SPACE = 3.0
DRIP = 3.2            # longest run below the baseline, in a letter's units
# Letters whose foot is a curve; a run under a curve reads as a cedilla.
ROUND_FOOT = set("!CGJOQSU")
FOOT = 9.3            # a stroke point at or below this line can run
BANG = (1.4, [[(.7, 0), (.7, 6.7)], [(.7, 8.5), (.7, 10)]])
# A bar on the letters' bar line, no foot, so it never runs.
HYPHEN = (3.6, [[(.6, 5.9), (3.0, 5.9)]])
# The free end of these letters' foot bar sits just above FOOT: a run off a bar's tip reads as an ogonek,
# so they run from the stem or the corner only. The pen still squares the foot off flat on the baseline.
BAR_TIP = ("ELZ", 9.25)


def charnel(letters):
    """Charnel's letters() with "!", "-" and the BAR_TIP feet."""
    q = letters()
    for c in BAR_TIP[0]:
        w, lines = q[c]
        q[c] = (w, [lines[0][:-1] + [(lines[0][-1][0], BAR_TIP[1])]] + lines[1:])
    q["!"] = BANG
    q["-"] = HYPHEN
    return q


def bloom_mask(T, text, rng):
    np, _, _, _, letters = T
    q = charnel(letters)
    k = 24                                  # hi-res pixels to a letter's unit
    top = 1.0                               # room over the top line
    width = sum(SPACE if c == " " else q[c][0] + GAP for c in text) - GAP + 1.2
    im = Image.new("L", (int(width * k), int((top + 10 + DRIP + 1.5) * k)), 0)
    d = ImageDraw.Draw(im)
    pen = int(PEN * k)
    at = lambda x, p: ((x + p[0] + 0.6) * k, (p[1] + top) * k)

    x, feet = 0.0, []
    for c in text:
        if c == " ":
            x += SPACE
            continue
        w, lines = q[c]
        for ln in lines:
            pts = [at(x, p) for p in ln]
            d.line(pts, fill=255, width=pen, joint="curve")
            # Strokes that reach the baseline can run.
            if c not in ROUND_FOOT:
                feet += [px for (px, py) in pts if py >= (top + FOOT) * k]
        x += w + GAP

    # A letter stops square at its lines.
    d.rectangle([0, 0, im.width, top * k - 1], fill=0)
    d.rectangle([0, (top + 10) * k, im.width, im.height], fill=0)

    # Runs off the baseline: one or two words' worth of feet bleed.
    feet = sorted(set(int(f) for f in feet))
    base_y = (top + 10) * k
    for f in feet:
        if rng.random() < 0.45:
            continue
        ln = (0.8 + (DRIP - 1.1) * rng.random() ** 1.4) * k
        wide = pen * (0.32 + 0.22 * rng.random())
        cx = f + (rng.random() - 0.5) * pen * 0.5
        d.polygon([(cx - pen * 0.5, base_y - 2), (cx - wide / 2, base_y + ln),
                   (cx + wide / 2, base_y + ln), (cx + pen * 0.5, base_y - 2)], fill=255)
        bulb = wide * 0.62
        d.ellipse([cx - bulb, base_y + ln - bulb * 1.1, cx + bulb, base_y + ln + bulb * 1.1], fill=255)

    a = np.asarray(im).astype(float)
    bb = im.getbbox()
    crop = im.crop(bb)
    # The lines as fractions of the crop's height: the paint darkens down to the baseline, and the runs below it.
    h = bb[3] - bb[1]
    return crop, ((top * k - bb[1]) / h, (base_y - bb[1]) / h)


def bloom_paint(T, rng, a, col, lines):
    """make_fonts.gore in the state's color: darker towards the foot, a lit edge, wear; runs go dark and wet."""
    np, _, blur, light, _ = T
    h, w = a.shape
    t0, t1 = lines
    y = (np.arange(h)[:, None] / h - t0) / (t1 - t0)
    li, sp = light(blur(a, 1.0 * WR) / 255 * 6 + noise(np, rng, h, w, 2 * WR, 2) * 0.3, 1.0, 0.5)
    worn = 0.92 + noise(np, rng, h, w, 1.6 * WR, 3) * 0.22
    c = np.array(col, float)
    shade = 1.10 - 0.40 * np.clip(y, 0, 1)
    rgb = c[None, None] * (shade * np.clip(li * worn, 0.40, 1.25))[..., None]
    rgb += (c * 0.3 + 170)[None, None] * (np.clip(li - 1.06, 0, 1) * 0.8 + sp * 0.35)[..., None]
    # Below the baseline the color runs into blood.
    run = np.clip((y - 1.0) / 0.25, 0, 1)
    blood = np.array([120, 6, 4.0])
    rgb = rgb * (1 - run * 0.75)[..., None] + (blood * np.clip(li, 0.5, 1.3)[..., None]) * (run * 0.75)[..., None]
    return rgb


# GHOST: the PDA's GHOST theme as a neon arcade HUD.

PDA_TOOLS = os.path.normpath(os.path.join(HERE, "..", "..", "pda", "tools"))

# The palette of pda_classes/shell/ghost.txt and pda/tools/make_artghost.py.
GH_NAVY = (0x02, 0x06, 0x0d)
GH_GLASS = (0x03, 0x0a, 0x14)
GH_DEEP = (0x0c, 0x40, 0x78)
GH_RULE = (0x1f, 0x6f, 0xc0)
GH_EDGE = (0x2a, 0x8c, 0xff)
GH_ACCENT = (0x32, 0xc8, 0xff)
GH_CYAN = (0x5c, 0xe0, 0xff)
GH_AMBER = (0xff, 0xc8, 0x4a)
GH_RED = (0xff, 0x5a, 0x3c)

GH_TOP, GH_ROWS = 2, 11     # the rows of head_glyph a capital fills
GH_GAP = 2                  # grid pixels between letters, the font's own spacing
GH_SPACE = 2                # grid pixels of a space, between the letters' own gaps
GH_LEAD = 2                 # grid rows between the lines of a two-line word

# How a callout and a comic word are built, in final pixels.
#   scales  (x, y) grid-pixel sizes; the tallest that fits wins. A half step alternates the two whole sizes
#   rows    room above the letters, between the letters and the bar, the bar, below the bar
#   pad     slab margin beside the letters; lean: the slab's slant over its height, PB's bars
#   skew    rise of the slab's top and foot from left to right
#   split   offset of the red and cyan ghosts; ring: keyline width; glow: blur radius, strength
#   scan    scanline period and the brightness a dimmed row keeps; glitch: share of words with a slice
GHOST_CALLOUT = dict(scales=[(3, 3), (2.5, 3), (2, 3), (1.5, 3)], rows=(3, 2, 4, 2), pad=5, lean=0.22,
                     skew=0, split=1, ring=1, glow=(2.5, 0.8), scan=(3, 0.70), glitch=0.25, lines=1)
# A comic word's grid pixels run from square to 1.4 times as tall as wide, in half steps.
GHOST_COMIC = dict(scales=[(kx / 2, ky / 2) for kx in range(3, 13) for ky in range(kx, int(kx * 1.4) + 1)],
                   rows=(4, 3, 7, 3), pad=7, lean=0.25, skew=6, split=2, ring=2,
                   glow=(3.2, 0.8), scan=(3, 0.66), glitch=0.2, lines=2)


def _ghost():
    """numpy and GHOHEAD's rasterizer from pda/tools/make_fontghost.py, imported on first use."""
    # pda/tools is read, never written: no bytecode cache lands there.
    sys.dont_write_bytecode = True
    if PDA_TOOLS not in sys.path:
        sys.path.insert(0, PDA_TOOLS)
    try:
        import numpy as np
        from make_fontghost import PATHS, head_glyph
    except ImportError as e:
        raise SystemExit("the ghost set needs numpy and %s (%s)" % (PDA_TOOLS, e))
    return np, PATHS, head_glyph


def gh_line(G, text):
    """One line of GHOHEAD capitals on the font's own grid: a bool array GH_ROWS high."""
    np, PATHS, head_glyph = G
    parts = []
    for c in text:
        if c == " ":
            parts.append(np.zeros((GH_ROWS, GH_SPACE), bool))
            continue
        if c not in PATHS:
            raise SystemExit("GHOHEAD has no %r (in %r)" % (c, text))
        a = head_glyph(c)[GH_TOP:GH_TOP + GH_ROWS, :, 3] > 0
        cols = np.nonzero(a.any(0))[0]
        parts.append(a[:, cols[0]:cols[-1] + 1])
    gap = np.zeros((GH_ROWS, GH_GAP), bool)
    out = [parts[0]]
    for p in parts[1:]:
        out += [gap, p]
    return np.hstack(out)


def gh_counts(n, k):
    """Final pixels for each of n grid pixels at size k: a half step alternates, so a 2-pixel pen is whole."""
    lo = int(k)
    return [lo + (i % 2 if k != lo else 0) for i in range(n)]


def gh_layouts(G, text, lines):
    """The word's grid as one line, and split after each hyphen when two lines are allowed."""
    np = G[0]
    out = [[gh_line(G, text)]]
    if lines > 1:
        for i, c in enumerate(text):
            if c == "-" and 0 < i < len(text) - 1:
                out.append([gh_line(G, text[:i + 1]), gh_line(G, text[i + 1:])])
    return out


def gh_fit(G, text, spec, wmax, hmax):
    """The largest letters that fit, as (lines, kx, ky), or None. Taller letters win, then wider."""
    best = None
    for lines in gh_layouts(G, text, spec["lines"]):
        rows = len(lines) * GH_ROWS + (len(lines) - 1) * GH_LEAD
        cols = max(a.shape[1] for a in lines)
        for kx, ky in spec["scales"]:
            if sum(gh_counts(cols, kx)) <= wmax and sum(gh_counts(rows, ky)) <= hmax:
                if not best or (ky, kx) > (best[2], best[1]):
                    best = (lines, kx, ky)
    return best


def gh_scale(G, lines, kx, ky):
    """The lines enlarged to final pixels, each centered on the widest."""
    np = G[0]
    cols = max(a.shape[1] for a in lines)
    grid = []
    for i, a in enumerate(lines):
        if i:
            grid.append(np.zeros((GH_LEAD, cols), bool))
        left = (cols - a.shape[1]) // 2
        grid.append(np.pad(a, ((0, 0), (left, cols - a.shape[1] - left))))
    grid = np.vstack(grid)
    rc = gh_counts(grid.shape[0], ky)
    return np.repeat(np.repeat(grid, rc, 0), gh_counts(cols, kx), 1), rc


def gh_grow(np, m, r):
    """The mask grown by r pixels, square: a keyline keeps the letters' corners square."""
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def gh_inner(np, m):
    """The mask's pixels whose four neighbors are all set: the core of a stroke."""
    out = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def gh_blur(np, a, r):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(float) / 255


def gh_slab(np, H, W, box, spec):
    """PB's slanted plate behind the word: its mask, the outline of its frame, and its lit notched corners."""
    x0, y0, x1, y1 = box
    lean = round((y1 - y0) * spec["lean"])
    skew = spec["skew"]
    cut = 3 + skew // 3
    tall, wide = max(1, y1 - y0 - skew), max(1, x1 - x0)
    # The ends slant as PB's bars do, the foot right of the head; the top-left and foot-right corners
    # are notched, as the PDA's panels are.
    pts = [(x0 + cut, y0 + skew - skew * cut / wide), (x1 - lean, y0), (x1 - lean * cut / tall, y1 - skew - cut),
           (x1 - cut, y1 - skew + skew * cut / wide), (x0 + lean, y1), (x0 + lean * cut / tall, y0 + skew + cut)]
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    m = np.asarray(im) > 0
    edge = m & ~gh_inner(np, m)
    yy, xx = np.mgrid[0:H, 0:W]
    near = lambda px, py, r: (abs(xx - px) + abs(yy - py)) <= r
    lit = edge & (near(x0, y0 + skew, cut + 9) | near(x1, y1 - skew, cut + 9))
    return m, edge, lit


def render_ghost(G, name, text, col, band_h=BAND_H, spec=GHOST_CALLOUT):
    """The word in GHOHEAD capitals as a neon arcade HUD, on PB's slanted hatched plate.

    Each grid pixel is a whole block of final pixels. Layers, from the bottom: the plate (navy glass, faint
    hatching, a blue frame lit cyan at its notches, a hatched bar under the word in the state's color), a glow
    in the state's color drawn towards cyan, a dark keyline, the red and cyan ghosts, and the letters: the
    state's color, lit at the top, pale at the core of each stroke, with a dimmed row every scan period.
    """
    np = G[0]
    c = np.array(col, float)
    rng = np.random.default_rng(zlib.crc32(("ghost/%s" % name).encode()))
    top, gap, bar, foot = spec["rows"]
    ring, split, pad = spec["ring"], spec["split"], spec["pad"]
    skew = spec["skew"]

    # The plate's margin gives way before the letters shrink below the smallest scale.
    hmax = band_h - (top + gap + bar + foot + 2 * skew + 2)
    fits = [(f[2], f[1], p, f[0]) for p in range(pad, 0, -1)
            for f in [gh_fit(G, text, spec, BAND_W - 2 * (p + ring + split), hmax)] if f]
    if not fits:
        raise SystemExit("%r fits no GHOST scale" % text)
    ky, kx, pad, lines = max(fits, key=lambda f: f[:3])
    m0, rc = gh_scale(G, lines, kx, ky)
    # A ghost wider than a narrow letter's counters fills them, so small letters split by one pixel.
    split = min(split, max(1, int(kx // 1.5)))
    h, w = m0.shape

    P = 24
    H, W = h + 2 * P + gap + bar + foot + 2 * skew, w + 2 * P
    ly, lx = P + skew, P                     # the letters' top left
    m = np.zeros((H, W), bool)
    m[ly:ly + h, lx:lx + w] = m0

    # A slice of a few words slips sideways, as a signal catching. The "!"s hold still: a slipped bang
    # reads as another letter.
    slip = np.zeros((H, W), bool)
    if rng.random() < spec["glitch"] and kx >= 2:
        row = int(rng.integers(3, GH_ROWS - 3))
        sy = ly + sum(rc[:row])
        sh = rc[row]
        dx = int(rng.choice((-1, 1))) * split * 2
        end = W
        if len(lines) == 1 and text.endswith("!"):
            end = lx + sum(gh_counts(gh_line(G, text.rstrip("!")).shape[1], kx))
        band = m[sy:sy + sh, :end].copy()
        band[:, -dx if dx > 0 else 0:None if dx > 0 else -dx] = False
        m[sy:sy + sh, :end] = np.roll(band, dx, 1)
        slip[sy:sy + sh, :end] = True

    red = np.roll(m, -split, 1)
    cyan = np.roll(m, split, 1)
    union = m | red | cyan
    key = gh_grow(np, union, ring)
    shadow = np.roll(np.roll(key, 1, 0), 1, 1) & ~key

    # The plate: around the letters, the bar under them.
    by0 = ly + h + gap
    box = (lx - pad, ly - top - skew, lx + w + pad - 1, by0 + bar + foot - 1 + skew)
    slab, edge, lit = gh_slab(np, H, W, box, spec)
    yy, xx = np.mgrid[0:H, 0:W]
    inner = slab & ~edge
    # The bar runs parallel to the plate's foot, rising with its skew.
    rise = np.round((xx - box[0]) / max(1, box[2] - box[0]) * skew).astype(int)
    by = yy - by0 + rise
    in_bar = inner & (by >= 0) & (by < bar) & (xx >= lx - pad + 2) & (xx <= lx + w + pad - 3)
    hatch = (xx + yy) % 4 < 2

    rgb = np.zeros((H, W, 3))
    alpha = np.zeros((H, W))

    def put(mask, color, a=1.0):
        """Paints color over the layers so far where mask is set, at opacity a."""
        a = mask * a
        total = alpha + a * (1 - alpha)
        k = (a / np.maximum(total, 1e-6))[..., None]
        rgb[:] = rgb * (1 - k) + np.asarray(color, float) * k
        alpha[:] = total

    put(slab, GH_GLASS, 0.84)
    put(inner & ((xx + yy) % 6 == 0), GH_DEEP, 0.55)
    # PB's gauge hatching: pale over the color in the bar's top half, the color over its shade below.
    upper = (by < bar // 2)[..., None]
    put(in_bar, np.where(hatch[..., None], np.where(upper, c * 0.55 + 115, c), np.where(upper, c, c * 0.45)))
    put(edge, GH_RULE)
    put(lit, GH_CYAN)

    # The glow stays inside the plate's box, so the band holds the whole callout.
    glow_col = c * 0.6 + np.array(GH_ACCENT, float) * 0.4
    g = gh_blur(np, gh_grow(np, union, 1).astype(float), spec["glow"][0]) * spec["glow"][1]
    inside = (xx >= box[0]) & (xx <= box[2]) & (yy >= box[1]) & (yy <= box[3])
    put(inside & ~key, glow_col, np.clip(g, 0, 1))
    put(shadow, GH_NAVY, 0.7)
    put(key, GH_NAVY)

    period, keep = spec["scan"]
    dim = np.where((yy - ly) % period == period - 1, keep, 1.0)
    put(red & ~m, np.array(GH_RED, float)[None, None] * dim[..., None], 0.95)
    put(cyan & ~m, np.array(GH_ACCENT, float)[None, None] * dim[..., None], 0.95)

    # The letters: lit at the top, a pale core down each stroke.
    t = np.clip((yy - ly) / max(1, h - 1), 0, 1)
    face = c[None, None] * (1.10 - 0.25 * t)[..., None]
    core = gh_inner(np, m)
    # A narrow stroke keeps a fainter core, so it reads as one stroke.
    white = 0.5 if kx >= 2.5 else 0.3
    face = np.where(core[..., None], face * (1 - white) + 255 * white, face)
    face = np.where(slip[..., None], face * 0.75 + np.array(GH_CYAN, float) * 0.25, face)
    put(m, face * dim[..., None])

    out = rgba(np, rgb, alpha * 255)
    bb = out.getbbox()
    crop = out.crop(bb)
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    canvas.paste(crop, ((CANVAS - crop.width) // 2, 100 - crop.height // 2), crop)
    return canvas


GAMES = {
    # game: (mask, paint, outline px, outline color, shadow offset px)
    "hexen": (lambda T, text, rng: hexen_mask(T, text), hexen_paint, 2.4, (10, 6, 4), 1.5),
    "bloom": (bloom_mask, bloom_paint, 2.2, (14, 2, 2), 1.5),
}


def render_game(T, game, name, text, col):
    np = T[0]
    maskf, paint, ring_px, ring_col, sh = GAMES[game]
    rng = np.random.default_rng(zlib.crc32(("%s/%s" % (game, name)).encode()))
    hi, lines = maskf(T, text, rng)

    # Fit the word and its outline and its shadow's blur into the band.
    room = 2 * ring_px + sh + 2
    s = min((BAND_W - room) / hi.width, (BAND_H - room) / hi.height)
    fw, fh = max(1, int(round(hi.width * s))), max(1, int(round(hi.height * s)))
    pad = int(np.ceil(ring_px + sh + 3))
    W, H = (fw + 2 * pad) * WR, (fh + 2 * pad) * WR
    m = Image.new("L", (W, H), 0)
    m.paste(hi.resize((fw * WR, fh * WR), Image.LANCZOS), (pad * WR, pad * WR))
    a = np.asarray(m).astype(float)

    # Lines as fractions of the work canvas.
    if lines:
        lines = tuple((pad * WR + f * fh * WR) / H for f in lines)
    body = rgba(np, paint(T, rng, a, col, lines), a)

    ring = dilate(np, a, ring_px * WR)
    shadow = np.roll(np.roll(ring, int(sh * WR), 0), int(sh * WR), 1)
    shadow = T[2](shadow, 1.2 * WR) * 0.8

    out = rgba(np, np.zeros((H, W, 3)), shadow)
    out.alpha_composite(rgba(np, np.broadcast_to(np.array(ring_col, float), (H, W, 3)), ring))
    out.alpha_composite(body)
    out = out.resize((W // WR, H // WR), Image.LANCZOS)

    crop = out.crop(out.getbbox())
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    canvas.paste(crop, ((CANVAS - crop.width) // 2, 100 - crop.height // 2), crop)
    return canvas


def _phosphor():
    """tools/phosphor.py, imported on first use: it needs numpy."""
    try:
        import phosphor
    except ImportError as e:
        raise SystemExit("the phosphor set needs numpy (%s)" % e)
    return phosphor


def render_set(T, game, name, word, col):
    if game == "ghost":
        return render_ghost(T, name, word, col)
    if game == "phosphor":
        return T.render_word(name, word, BAND_H, T.CALLOUT, PHOSPHOR_TONE.get(name, "normal"))
    return render_game(T, game, name, word, col)


def write_game(game):
    P = TP.load(ROOT, game)
    T = None if P else _ghost() if game == "ghost" else _phosphor() if game == "phosphor" else _themes()
    out = os.path.join(OUT, "callouts", game)
    os.makedirs(out, exist_ok=True)
    made = []
    for name, (text, col) in CALLOUTS.items():
        word = set_text(game, name, text)
        img = P.callout(sys.modules[__name__], name, word, col) if P else render_set(T, game, name, word, col)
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
    ap.add_argument("--set", help="also write graphics/callouts/<set>/: hexen, bloom, ghost, phosphor, a renderer "
                    "under --root's tools/themes/, or all")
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
