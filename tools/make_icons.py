"""
Generates the elemental status icons.

The shapes come from **Font Awesome 6 Free Solid**, rasterised out of its OTF
and recoloured into this mod's flat-fill / heavy-black-outline treatment, so
they sit alongside the callout art and CSHARCADE rather than looking imported.

Hand-plotted polygons were tried first and abandoned - getting a flame or a
snowflake to read at 72px by eye is a losing game against geometry somebody
already drew properly.

The outline is produced by dilating the glyph's own alpha mask rather than by
stroking it. Stroking eats thin geometry - the lightning bolt especially - the
same way it ate the starburst's spikes.

Each element gets two frames: a plain icon, and a "hot" variant with a brighter
core, used once a status is near its proc threshold.

Font Awesome Free is CC BY 4.0 (icons) / SIL OFL 1.1 (fonts); the attribution
is carried in credits.txt.

Install the source package with:
    pip install --target E:/tmp/pylibs fontawesomefree
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FA = ("E:/tmp/pylibs/fontawesomefree/static/fontawesomefree/otfs/"
      "Font Awesome 6 Free-Solid-900.otf")

SS = 6              # supersample
SIZE = 72           # final icon size
OUTLINE = 3         # final-pixel outline thickness
GLYPH = 0.76        # glyph height as a fraction of the icon, leaving outline room

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "graphics", "cshicon")

# The device's rail icons and carets are the PDA's art and are written into
# the PDA. The element pips are drawn by both mods - this mod's HUD and the
# PDA's bestiary - and each loads alone, so they are written into both.
PDA_OUT = os.path.join(HERE, "..", "..", "pda", "graphics", "pdaicon")


def DestsFor(name):
    if name.startswith("csh_el_"):
        return (OUT, PDA_OUT)
    return (PDA_OUT,)


def glyph_mask(cp, size=SIZE):
    """Render one Font Awesome glyph centred on the canvas as an alpha mask."""
    px = size * SS
    font = ImageFont.truetype(FA, int(px * GLYPH))

    m = Image.new("L", (px, px), 0)
    d = ImageDraw.Draw(m)
    d.text((px // 2, px // 2), chr(cp), font=font, fill=255, anchor="mm")

    # Re-centre on the inked pixels; Font Awesome glyphs are not all centred
    # on their own em box.
    bb = m.getbbox()
    if bb:
        cx = (bb[0] + bb[2]) // 2
        cy = (bb[1] + bb[3]) // 2
        m = m.transform(m.size, Image.AFFINE,
                        (1, 0, cx - px // 2, 0, 1, cy - px // 2))
    return m


def _finish(mask, fill, hot=False, size=SIZE):
    """Mask -> outlined, filled, downscaled RGBA icon."""
    r = OUTLINE * SS
    win = r * 2 + 1
    grown = mask.filter(ImageFilter.MaxFilter(min(win, 99)))

    img = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    img.paste((0, 0, 0, 255), (0, 0), grown)

    body = Image.new("RGBA", mask.size, fill + (255,))
    img.paste(body, (0, 0), mask)

    if hot:
        core = mask.filter(ImageFilter.MinFilter(min(r * 2 + 1, 99)))
        pale = tuple(min(255, int(c + (255 - c) * 0.62)) for c in fill)
        img.paste(Image.new("RGBA", mask.size, pale + (255,)), (0, 0), core)

    return img.resize((size, size), Image.LANCZOS)


# name -> (Font Awesome codepoint, fill colour)
#
# Codepoints, not literal characters: these all live in the private use area,
# where they render as blanks or tofu in most editors and are one careless
# save away from being mangled.
ICONS = [
    ("csh_el_fire",  0xF06D, (255, 118, 10)),   # fire
    ("csh_el_ice",   0xF2DC, (90, 215, 255)),   # snowflake
    ("csh_el_elec",  0xF0E7, (255, 232, 40)),   # bolt
    ("csh_el_acid",  0xF780, (140, 255, 40)),   # biohazard

    # Blast. "burst" rather than "bomb" or "explosion": bomb has a detached
    # sparkle and explosion has thin rays, and the outline here is a dilate of
    # the glyph's own mask, which fragments detached pieces and swallows thin
    # geometry. The starburst is one solid shape and survives it.
    #
    # Salmon rather than another orange, so the pip agrees with the DamBrick
    # damage number and still reads apart from the flame beside it.
    ("csh_el_blast", 0xE4DC, (255, 120, 95)),   # burst

    # ------------------------------------------------------------- PDA tabs
    # One per tab, in the pale instrument blue the chrome uses rather than the
    # elements' signal colours - a tab is furniture, not a reading.
    #
    # Solid, chunky glyphs only. The outline here is a dilate of the glyph's
    # own mask, so thin geometry is swallowed and detached pieces fragment -
    # the same constraint that picked "burst" over "bomb" above.
    ("csh_tab_results",  0xF080, (165, 205, 235)),   # chart-bar
    ("csh_tab_bestiary", 0xF54C, (165, 205, 235)),   # skull
    ("csh_tab_progress", 0xF279, (165, 205, 235)),   # map
    ("csh_tab_save",     0xF0C7, (165, 205, 235)),   # floppy-disk
    ("csh_tab_load",     0xF07C, (165, 205, 235)),   # folder-open

    # The two reference tabs.
    #
    # Font Awesome 6 FREE has no plain gun - f507 is Pro, and in the free OTF
    # it renders as an unrelated person-and-tag glyph. Re-verified 2026-11-16,
    # along with jet-fighter (e07b), which is a missing-glyph tofu box.
    #
    # KHANDA over person-rifle, and both of the old picks were replaced after
    # looking at them at the size the RAIL actually draws - 30 design units,
    # not the 96 a sheet shows. At 30px person-rifle is a figure made of
    # sticks and the old bestiary dragon (f6d5) is an abstract blob; neither
    # says what it is. Khanda is a weapons emblem - two swords, a blade, a
    # chakram - so it is exact for an armoury and shares a shape with nothing
    # else on the rail. Skull is the same pick the retro set already made, so
    # the two sets now agree on BESTIARY.
    #
    # hand-fist over ranking-star for SKILLS: a podium reads as PROGRESS, and
    # two tabs that mean different things must not share a shape.
    ("csh_tab_armory",   0xF66D, (165, 205, 235)),   # khanda
    ("csh_tab_skills",   0xF6DE, (165, 205, 235)),   # hand-fist

    # The rail entries that were label-only.
    #
    # COMPASS and not a second map: PROGRESS already carries the folded map
    # (f279), and two tabs that mean different things must not share a shape -
    # the same call that put a fist on SKILLS rather than a podium.
    #
    # GEAR for settings and CIRCLE-PLAY for a new game are the two shapes
    # nobody has to learn, which is the whole job of a rail icon: the label is
    # already there, so the picture is only earning the glance.
    # TOOLBOX for EQUIPMENT, and the candidates were rasterised and looked at
    # rather than picked off a codepoint list - which is the same discipline
    # the armoury note above records, and it paid again: f5d4 "backpack" is
    # PRO, and in the free OTF it renders as the missing-glyph tofu box.
    #
    # boxes-stacked and box-open both lose at 18px for the retro set - three
    # detached boxes mush into a blob and an open flap is too thin to survive
    # the dilate. A toolbox keeps a handle over a solid body at both sizes,
    # and it does not collide with the floppy disk the way a plain briefcase
    # does once both are square.
    ("csh_tab_equipment", 0xF552, (165, 205, 235)),  # toolbox
    ("csh_tab_settings", 0xF013, (165, 205, 235)),   # gear

    # QUIT, and the candidates were rasterised and looked at - the discipline
    # the armoury and equipment notes above record. Seven were drawn at both
    # sizes: circle-xmark and xmark both say CLOSE, which is the word this
    # screen deliberately stopped using; door-open and door-closed are a solid
    # slab with a dot at 18px and read as neither a door nor a way out;
    # right-from-bracket is good and is one bracket away from being two
    # shapes. power-off is the one nobody has to learn, it keeps its ring and
    # its gap on the retro grid, and it collides with no tab here - the
    # nearest is circle-play, a circle with a triangle, at the other end of
    # the rail.
    ("csh_tab_quit",     0xF011, (165, 205, 235)),   # power-off
]

# ICONS FOR DESTINATIONS THIS MOD DOES NOT OWN, asked for 2026-11-17.
#
# Three tabs on this device come from somewhere else: the framework's own
# Corruption Cards screen, Fuckable Monsters' ENCOUNTERS, and the map
# catalogue's COMPENDIUM. The art for a tab belongs with the mod that
# contributes it - otherwise a bare PDA rail, or anyone else's consumer,
# still draws them as label-only rows - so the OUTPUT goes there even though
# the generator stays here, which is where this tree's Font Awesome pipeline
# is. Re-running keeps every copy in step.
#
# Chosen the way the quit icon was: rasterised at BOTH sizes and looked at,
# because the 18-pixel Station grid is where a glyph dies.
#
#   clone          two offset cards, and the only card-ish glyph that
#                  survives the grid - layer-group (51.5%) and both dice come
#                  out as blobs.
#   heart          reads at 18px and stays restrained on a rail that also
#                  carries a skull; venus loses its cross, the people glyphs
#                  turn to clumps.
#   earth-americas a whole world of mapsets, asked for as a planet, and the
#                  only one of nine planet glyphs that keeps recognisable
#                  continents at 18px - globe and earth-oceania flatten to a
#                  plain disc, satellite falls apart. book-atlas was the
#                  first pick and is a blank rectangle there, echoing LORE's
#                  book.
#
# Font Awesome Free is CC BY 4.0 (icons) / SIL OFL 1.1 (fonts); each
# receiving mod carries the attribution in its own README.
FOREIGN = [
    ("pda_tab_cards",     0xF24D, (165, 205, 235), "../../pda/graphics"),
    # list-check, for the framework's LOADOUT destination. A loadout set IS
    # a checklist, and the glyph collides with nothing on the rail - the
    # near misses are equipment's toolbox, which briefcase and bag-shopping
    # both reduce to, and settings' sliders, which at 18px is a crossed
    # tangle rather than the horizontal rules it looks like at full size.
    ("pda_tab_loadout",   0xF0AE, (165, 205, 235), "../../pda/graphics/pdaicon"),
    ("fm_tab_encounters", 0xF004, (165, 205, 235),
     "../../FuckableMonsters/hand/graphics"),
    ("pdacat_tab_planet", 0xF57D, (165, 205, 235),
     "../../pda_catalog/build/icons"),
]

# The OTHERS cell on the results grid: everything the row cap left out,
# aggregated, so there is no one species and no sprite to draw.
#
# Drawn at 144 so the grid scales it DOWN - a cell is about 139px of art at
# 1440p, and the element pips at 72 would have been upscaled into mush.
#
TALLY = [
    # Scroll carets for the results grid. Solid triangles - a chevron's arms
    # are thin enough that the outline dilate closes them up.
    #
    # 96, not the ~24px they are drawn at: OUTLINE is in FINAL pixels, so at
    # 32 the ring was a third of the icon and ate the triangle entirely.
    ("csh_caretup", 0xF0D8, (210, 210, 220), 96),
    ("csh_caretdn", 0xF0D7, (210, 210, 220), 96),

    # The continue panel's chevron. Gold rather than the carets' grey, because
    # this one is the way OUT of the page and the carets are only scenery.
    ("csh_caretrt", 0xF0DA, (235, 205, 110), 96),
]


def main():
    os.makedirs(OUT, exist_ok=True)

    if not os.path.exists(FA):
        raise SystemExit(
            "Font Awesome OTF not found at %s - "
            "pip install --target E:/tmp/pylibs fontawesomefree" % FA)

    if not os.path.isdir(PDA_OUT):
        raise SystemExit("no such mod folder: %s" % os.path.normpath(PDA_OUT))

    for name, cp, col in ICONS:
        mask = glyph_mask(cp)
        if not mask.getbbox():
            raise SystemExit("glyph U+%04X rendered empty" % cp)

        for hot, suffix in ((False, ""), (True, "H")):
            img = _finish(mask, col, hot)
            for d in DestsFor(name):
                img.save(os.path.join(d, name + suffix + ".png"))

        print("%-16s U+%04X  ok" % (name, cp))

    for name, cp, col, size in TALLY:
        mask = glyph_mask(cp, size)
        if not mask.getbbox():
            raise SystemExit("glyph U+%04X rendered empty" % cp)

        _finish(mask, col, False, size).save(os.path.join(PDA_OUT, name + ".png"))
        print("%-16s U+%04X  ok (%dpx)" % (name, cp, size))

    print("%d icons written to %s and %s"
          % (len(ICONS) * 2 + len(TALLY), os.path.normpath(OUT),
             os.path.normpath(PDA_OUT)))

    # The contributed tabs' art, into the mods that contribute them.
    for name, cp, col, dest in FOREIGN:
        mask = glyph_mask(cp)
        if not mask.getbbox():
            raise SystemExit("glyph U+%04X rendered empty" % cp)

        d = os.path.join(HERE, dest)
        if not os.path.isdir(d):
            raise SystemExit("no such mod folder: %s" % os.path.normpath(d))

        for hot, suffix in ((False, ""), (True, "H")):
            _finish(mask, col, hot).save(
                os.path.join(d, name + suffix + ".png"))

        print("%-20s U+%04X  -> %s" % (name, cp, os.path.normpath(d)))


if __name__ == "__main__":
    main()
