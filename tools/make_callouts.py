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
    "Critical":       ("CRITICAL!!!",   (34, 255, 4)),
    "Headshot":       ("HEADSHOT!!!",   (255, 4, 4)),
    "csh_perfect":    ("PERFECT!!!",    (255, 226, 0)),
    "csh_backstab":   ("BACKSTAB!!!",   (196, 72, 255)),
    "csh_overkill":   ("OVERKILL!!!",   (255, 94, 0)),
    "csh_airshot":    ("AIRSHOT!!!",    (0, 222, 255)),
    "csh_pointblank": ("POINT BLANK!!", (0, 255, 142)),
    "csh_longshot":   ("LONG SHOT!!!",  (74, 146, 255)),
    "csh_revenge":    ("REVENGE!!!",    (255, 0, 122)),
}

# Combo multipliers escalate in heat.
MULTS = {
    2: (120, 255, 60),
    3: (255, 232, 0),
    4: (255, 150, 0),
    6: (255, 48, 0),
    8: (255, 0, 160),
}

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

    for m, col in MULTS.items():
        # Multipliers are the loudest thing on screen when a chain climbs,
        # so they get the full height of the canvas rather than the word band.
        img = render("x%d" % m, col, stroke=7, band_h=124, max_pt=200)
        p = os.path.join(OUT, "csh_mult%d.png" % m)
        img.save(p)
        made.append(("csh_mult%d" % m, img.getbbox()))

    make_extras()

    for n, bb in made:
        print("%-20s %s" % (n, bb))
    print("%d graphics written to %s" % (len(made), os.path.normpath(OUT)))




# ---------------------------------------------------------------- starburst
def make_burst(path, spikes=12, outer=104, inner=66, jag=0.86):
    """
    Comic-book impact starburst, drawn white so it can be tinted per state.

    Sits behind a callout at low alpha. Alternating long and short spikes with a
    little per-point jitter keep it from reading as a tidy gear.
    """
    import math, random as _r
    _r.seed(0xB0054)

    SSB = 4
    size = 256
    img = Image.new("RGBA", (size * SSB, size * SSB), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size * SSB / 2

    pts = []
    for i in range(spikes * 2):
        ang = (i / (spikes * 2)) * 2 * math.pi
        if i % 2 == 0:
            rad = outer * SSB * _r.uniform(0.86, 1.0)
        else:
            rad = inner * SSB * _r.uniform(jag, 1.0)
        pts.append((c + math.cos(ang) * rad, c + math.sin(ang) * rad))

    # A thin edge only. A heavy one eats the spikes, which are narrow at the
    # tip, and the whole shape reads as a black gear instead of a flash.
    d.polygon(pts, fill=(255, 255, 255, 255),
              outline=(0, 0, 0, 255), width=2 * SSB)

    img = img.resize((size, size), Image.LANCZOS)
    img.save(path)
    return img.getbbox()


def make_extras():
    bb = make_burst(os.path.join(OUT, "csh_burst.png"))
    print("%-20s %s" % ("csh_burst", bb))


if __name__ == "__main__":
    main()
