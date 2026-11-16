"""
Generates the arcade callout graphics for Arcade Doom 1.3.

The two graphics that shipped with the mod (Critical.png, Headshot.png) were
200x200 RGBA, with the word occupying a band roughly 190x38 centred at y=100,
drawn as a saturated fill under a heavy pure-black outline. Measured:

    Critical.png   bbox (8,80,197,120)   black 3037px  fill (34,255,4) 1898px
    Headshot.png   bbox (1,84,196,121)   black 2579px  fill (255,4,4) 1577px

Everything generated here matches that convention - same canvas, same band,
same outline-heavier-than-fill weight, and the original fill colours sampled
straight out of the two files. Critical and Headshot are regenerated too, so the
whole set shares one face rather than two hand-drawn words sitting next to nine
generated ones. The untouched originals remain in the 1.2 folder.

Impact is used as the base face (heavy, condensed, close to the original brush
lettering) with a shear applied for the forward lean.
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
        # the shear widens the glyph run, so budget for it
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

    # Shear about the vertical centre so the lean is symmetric.
    cy = big.height / 2
    big = big.transform(big.size, Image.AFFINE,
                        (1, SHEAR, -SHEAR * cy, 0, 1, 0),
                        resample=Image.BICUBIC)

    bb = big.getbbox()
    if not bb:
        raise SystemExit("empty render for %r" % text)
    crop = big.crop(bb)

    # Scale down to the band, preserving aspect.
    w, h = crop.size
    scale = min(BAND_W * SS / w, band_h * SS / h)
    crop = crop.resize((max(1, int(w * scale / SS)), max(1, int(h * scale / SS))),
                       Image.LANCZOS)

    out = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    out.paste(crop, ((CANVAS - crop.width) // 2, 100 - crop.height // 2), crop)
    return out


# name -> (text, fill colour)
#
# Critical and Headshot overwrite the mod's original hand-drawn art so the whole
# set shares one face. The originals are preserved untouched in the 1.2 folder
# alongside this one; their colours are reused exactly, sampled from the files:
# (34,255,4) green and (255,4,4) red.
CALLOUTS = {
    # The WORD is what the mechanic is called: a cancel deletes an attack from
    # the fight. The file stays Critical.png because GetGraphic names that lump
    # and audit_art_names checks it.
    "Critical":       ("CANCEL!!!",     (34, 255, 4)),
    "Headshot":       ("HEADSHOT!!!",   (255, 4, 4)),
    # Spelled out rather than left as PERFECT, because PERFECT alone does not
    # say what was perfect - and the parry half has its own last-instant catch,
    # so the bare word was ambiguous between two mechanics.
    "csh_perfect":    ("PERFECT CANCEL", (255, 226, 0)),
    "csh_backstab":   ("BACKSTAB!!!",   (196, 72, 255)),
    "csh_overkill":   ("OVERKILL!!!",   (255, 94, 0)),
    "csh_airshot":    ("AIRSHOT!!!",    (0, 222, 255)),
    "csh_pointblank": ("POINT BLANK!!", (0, 255, 142)),
    "csh_longshot":   ("LONG SHOT!!!",  (74, 146, 255)),

    # Magnified shots, two tiers. Greens so they read as a pair and do not
    # collide with LONG SHOT's blue, which is the state they most often land
    # alongside. The HUD colours match: CR_GREEN and CR_TEAL.
    "csh_scoped":     ("SCOPED!!!",     (60, 255, 120)),
    "csh_sighted":    ("SIGHTED!!!",    (90, 230, 190)),

    # The conditions. These are QUIET states - nothing puts them on the HUD -
    # so the art exists only for the SKILLS roster, which needs a picture per
    # row. Colours match the HUD rows: CR_FIRE, CR_DARKGREEN, CR_GREY.
    #
    # Thermal takes the ironbow white-hot end rather than another orange;
    # night vision takes the phosphor green an image intensifier actually
    # produces.
    "csh_thermal":    ("THERMAL!!!",    (255, 236, 170)),
    "csh_nightvis":   ("NIGHT VISION",  (90, 255, 110)),
    "csh_altfire":    ("ALT FIRE!!!",   (190, 198, 205)),
    "csh_revenge":    ("REVENGE!!!",    (255, 0, 122)),

    # Glory kills. Hooked off the "Execution" damage type, which both Project
    # Brutality's native fatalities and the GloryKills add-on use.
    "csh_glorykill":  ("GLORY KILL!!",  (255, 120, 0)),
    "csh_ripandtear": ("RIP AND TEAR!", (255, 40, 40)),

    # The GloryKills add-on's other execution-class kills, which feed the same
    # chain. Documented in its AGENTS.md damage-type table.
    "csh_crucible":   ("CRUCIBLE!!!",   (90, 220, 255)),
    "csh_bloodpunch": ("BLOOD PUNCH!",  (255, 60, 90)),
    "csh_brutality":  ("BRUTALITY!!!",  (255, 30, 30)),
    "csh_newrecord":  ("NEW RECORD!!",  (255, 215, 0)),

    # GloryKills equipment launcher.
    "csh_flamebelch": ("FLAME BELCH!",  (255, 140, 0)),
    "csh_icebomb":    ("ICE BOMB!!!",   (120, 225, 255)),

    # Elemental status procs and the combos between them. Hooked off the
    # damage types Project Brutality already deals.
    "csh_ignited":    ("IGNITED!!!",    (255, 118, 10)),
    "csh_frozen":     ("FROZEN!!!",     (90, 215, 255)),
    "csh_shocked":    ("SHOCKED!!!",    (255, 232, 40)),
    "csh_corroded":   ("CORRODED!!!",   (140, 255, 40)),

    # Blast is the fifth element: PB's explosive family, which the status
    # layer used to ignore entirely. Salmon, matching the pip and the
    # DamBrick damage number, and deliberately not another orange.
    "csh_concussed":  ("CONCUSSED!!",   (255, 120, 95)),

    # Stylish moves, matched on damage type and inflictor class name rather
    # than on any class reference. Kick is its own damage type
    # (MELEE.dec:1477); KnifeSwing and PB_Thrown* are matched on their names.
    "csh_kick":       ("KICK!!!",       (255, 214, 0)),
    "csh_knife":      ("KNIFE!!!",      (215, 235, 255)),
    "csh_thrown":     ("THROWN!!!",     (0, 220, 190)),

    # Parries. Sapphire rather than another hot colour: a deflection is the one
    # callout that is about the incoming shot, not about the damage dealt. The
    # fill matches CSH_ShotStates.GetColor (Font.CR_SAPPHIRE) and the starburst
    # tint the state declares, Color(85, 150, 215, 255).
    # Fires off the Parryable Projectiles mod, which is optional.
    "csh_parry":      ("PARRY!!!",      (150, 215, 255)),

    # What the returned shot then DID, off Parry_Impact. One family with PARRY,
    # walked cooler and darker as the moment gets rarer, so they read as
    # escalation rather than as three unrelated words.
    "csh_returned":   ("RETURNED!!!",   (105, 180, 255)),
    "csh_parrykill":  ("PARRY KILL!",   (170, 225, 255)),
    "csh_soulpunt":   ("SOUL PUNT!!",   (140, 235, 205)),

    # Mikk-'s Champions. One graphic for all 17 affixes times 5 mutations -
    # the affix itself is tagged above it as text, the same way the chain
    # multiplier is, because no finite set of PNGs covers that many.
    "csh_champion":   ("CHAMPION!!",    (255, 190, 40)),

    # Variety itself: a damage source this chain has not used yet.
    "csh_style":      ("STYLE!!!",      (255, 120, 255)),

    # Kills in a stylish context rather than a stylish hit.
    "csh_tauntkill":  ("TAUNT KILL!",   (255, 80, 200)),
    "csh_dashkill":   ("DASH KILL!!",   (140, 255, 90)),

    "csh_shatter":    ("SHATTER!!!",    (190, 245, 255)),
    "csh_inferno":    ("INFERNO!!!",    (255, 70, 0)),
    "csh_overload":   ("OVERLOAD!!!",   (255, 255, 120)),
    "csh_meltdown":   ("MELTDOWN!!!",   (190, 255, 0)),
    "csh_firestorm":  ("FIRESTORM!!",   (255, 170, 60)),
    "csh_prism":      ("PRISM!!!",      (235, 120, 255)),
}

# No multiplier art. The chain multiplier is open-ended - it keeps climbing
# with the chain rather than stopping at x8 - so there is no finite set of
# graphics that could cover it. The pop is drawn as text in CSHARCADE instead,
# which is the same face these graphics are generated from.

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
