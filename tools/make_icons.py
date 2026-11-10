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
]

# The OTHERS cell on the results grid: everything the row cap left out,
# aggregated, so there is no one species and no sprite to draw.
#
# Drawn at 144 so the grid scales it DOWN - a cell is about 139px of art at
# 1440p, and the element pips at 72 would have been upscaled into mush.
#
# Bone grey rather than any element's colour, so it reads as a summary of the
# rest and not as a species of its own.
TALLY = [
    ("csh_others", 0xF54C, (176, 176, 186), 144),   # skull

    # Scroll carets for the results grid. Solid triangles - a chevron's arms
    # are thin enough that the outline dilate closes them up.
    #
    # 96, not the ~24px they are drawn at: OUTLINE is in FINAL pixels, so at
    # 32 the ring was a third of the icon and ate the triangle entirely.
    ("csh_caretup", 0xF0D8, (210, 210, 220), 96),
    ("csh_caretdn", 0xF0D7, (210, 210, 220), 96),
]


def main():
    os.makedirs(OUT, exist_ok=True)

    if not os.path.exists(FA):
        raise SystemExit(
            "Font Awesome OTF not found at %s - "
            "pip install --target E:/tmp/pylibs fontawesomefree" % FA)

    for name, cp, col in ICONS:
        mask = glyph_mask(cp)
        if not mask.getbbox():
            raise SystemExit("glyph U+%04X rendered empty" % cp)

        for hot, suffix in ((False, ""), (True, "H")):
            _finish(mask, col, hot).save(os.path.join(OUT, name + suffix + ".png"))

        print("%-16s U+%04X  ok" % (name, cp))

    for name, cp, col, size in TALLY:
        mask = glyph_mask(cp, size)
        if not mask.getbbox():
            raise SystemExit("glyph U+%04X rendered empty" % cp)

        _finish(mask, col, False, size).save(os.path.join(OUT, name + ".png"))
        print("%-16s U+%04X  ok (%dpx)" % (name, cp, size))

    print("%d icons written to %s"
          % (len(ICONS) * 2 + len(TALLY), os.path.normpath(OUT)))


if __name__ == "__main__":
    main()
