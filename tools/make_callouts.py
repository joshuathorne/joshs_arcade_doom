"""Generates the callout PNGs in graphics/: 200x200 RGBA, word in a ~186x46 band at y=100, Impact sheared for lean.
Matches the original Critical.png/Headshot.png layout (fills (34,255,4) and (255,4,4)); originals are in the 1.2 folder.
Run: python tools/make_callouts.py (needs Pillow, E:/tmp/pylibs).
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/impact.ttf"
CANVAS = 200
BAND_W = 186          # max content width
MAX_PT = 76
SHEAR = 0.22          # forward lean, ~12 degrees
SS = 4                # supersample factor for clean edges

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "graphics")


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

    # Shear about the vertical centre.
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


# lump name -> (text, fill colour)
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

    # Magnified shots, two tiers. HUD colours: CR_GREEN, CR_TEAL.
    "csh_scoped":     ("SCOPED!!!",     (60, 255, 120)),
    "csh_sighted":    ("SIGHTED!!!",    (90, 230, 190)),

    # Conditions; drawn only in the SKILLS roster. HUD colours: CR_FIRE, CR_DARKGREEN, CR_GREY.
    "csh_thermal":    ("THERMAL!!!",    (255, 236, 170)),
    "csh_nightvis":   ("NIGHT VISION",  (90, 255, 110)),
    "csh_altfire":    ("ALT FIRE!!!",   (190, 198, 205)),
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

    # Blast element (PB explosives). Colour matches the pip and the DamBrick damage number.
    "csh_concussed":  ("CONCUSSED!!",   (255, 120, 95)),

    # Stylish moves. Kick is a damage type (MELEE.dec:1477); KnifeSwing and PB_Thrown* match by class name.
    "csh_kick":       ("KICK!!!",       (255, 214, 0)),
    "csh_knife":      ("KNIFE!!!",      (215, 235, 255)),
    "csh_thrown":     ("THROWN!!!",     (0, 220, 190)),

    # Parries, from the optional Parryable Projectiles mod. Matches CSH_ShotStates.GetColor
    # (Font.CR_SAPPHIRE) and the starburst tint Color(85, 150, 215, 255).
    "csh_parry":      ("PARRY!!!",      (150, 215, 255)),

    # Returned-shot outcomes, from Parry_Impact.
    "csh_returned":   ("RETURNED!!!",   (105, 180, 255)),
    "csh_parrykill":  ("PARRY KILL!",   (170, 225, 255)),
    "csh_soulpunt":   ("SOUL PUNT!!",   (140, 235, 205)),

    # Mikk-'s Champions: one graphic for all 17 affixes x 5 mutations; the affix is drawn above it as text.
    "csh_champion":   ("CHAMPION!!",    (255, 190, 40)),

    # A damage source this chain has not used yet.
    "csh_style":      ("STYLE!!!",      (255, 120, 255)),

    "csh_tauntkill":  ("TAUNT KILL!",   (255, 80, 200)),
    "csh_dashkill":   ("DASH KILL!!",   (140, 255, 90)),

    "csh_shatter":    ("SHATTER!!!",    (190, 245, 255)),
    "csh_inferno":    ("INFERNO!!!",    (255, 70, 0)),
    "csh_overload":   ("OVERLOAD!!!",   (255, 255, 120)),
    "csh_meltdown":   ("MELTDOWN!!!",   (190, 255, 0)),
    "csh_firestorm":  ("FIRESTORM!!",   (255, 170, 60)),
    "csh_prism":      ("PRISM!!!",      (235, 120, 255)),
}

# The chain multiplier is unbounded and drawn as text in the CSHARCADE font.

EXTRA = {
    "csh_combobreak": ("CHAIN LOST", (150, 150, 160)),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []

    for name, (text, col) in list(CALLOUTS.items()) + list(EXTRA.items()):
        img = render(text, col)
        p = os.path.join(OUT, name + ".png")
        img.save(p)
        made.append((name, img.getbbox()))

    for n, bb in made:
        print("%-20s %s" % (n, bb))
    print("%d graphics written to %s" % (len(made), os.path.normpath(OUT)))







if __name__ == "__main__":
    main()
