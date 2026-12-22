"""GHOST, after the PDA's GHOST theme: neon. One style, set below, draws every image: hollow capitals in a fine
line over a glow of their color with a hairline under the word (callouts, comic words); the same face as lit tubes
for the HUD, a hot core in a glow of its ink; icons as outlines; plates as the PDA GHOST holo strip, navy glass
between blue tubes with ice brackets at the corners (pda/tools/make_bars.py, ghost). Drawn from Chakra Petch
(SIL OFL 1.1, fetch_fonts.py). Hooks: ../theme_plugin.py.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _shared as S  # noqa: E402

FONTS = os.environ.get("ARCADE_FONTS", "E:/tmp/grim/fonts")
FONT = os.path.join(FONTS, "ChakraPetch-SemiBold.ttf")

# The style: every share is of the letters' size, or of the image's for icons and plates.
TRACK = 0.10       # letter spacing
LINE = 0.055       # the outline's width
RULE = 0.03        # the hairline under a word
GLOW = 0.10        # the glow's blur radius
GLOW_GAIN = 1.8    # how far the glow is pushed before it is capped
GLOW_MOST = 0.9    # the glow's strongest opacity

# The palette of pda_classes/shell/ghost.txt.
BLUE = np.array([0x2a, 0x8c, 0xff], float)     # glassEdge
ACCENT = np.array([0x32, 0xc8, 0xff], float)   # accent
NAVY = np.array([0x03, 0x0a, 0x14], float)     # glass
ICE = np.array([0xe8, 0xfb, 0xff], float)      # ink

BANGS = 2
WR = S.WR


def lit(m, rgb, px):
    """Coverage `m` as light: the line in `rgb` over a glow of it, `px` the size the shares are of."""
    c = np.array(rgb[:3], float)
    a = np.asarray(m).astype(float) / 255
    glow = np.asarray(m.filter(ImageFilter.GaussianBlur(max(1.0, px * GLOW)))).astype(float) / 255
    alpha = np.maximum(a, np.clip(glow * GLOW_GAIN, 0, 1) * GLOW_MOST)
    im = Image.fromarray(np.dstack([np.broadcast_to(c, a.shape + (3,)), alpha * 255]).astype(np.uint8), "RGBA")
    return im.crop(im.getbbox()) if im.getbbox() else im


def outlined(text, px):
    """`text` as outlined capitals `px` tall at the work resolution, a hairline under it; padded for the glow."""
    f = ImageFont.truetype(FONT, int(px))
    t = text.upper()
    adv = [f.getlength(c) for c in t]
    w = int(sum(adv) + TRACK * px * (len(t) - 1))
    stroke = max(1, int(round(px * LINE)))
    pad = int(px * 0.35)
    outer = Image.new("L", (w + 2 * pad, int(px * 1.5) + 2 * pad), 0)
    inner = Image.new("L", outer.size, 0)
    x = pad
    for c, a in zip(t, adv):
        ImageDraw.Draw(outer).text((x, pad + px), c, font=f, fill=255, anchor="ls", stroke_width=stroke,
                                   stroke_fill=255)
        ImageDraw.Draw(inner).text((x, pad + px), c, font=f, fill=255, anchor="ls")
        x += a + TRACK * px
    m = ImageChops.subtract(outer, inner)
    y = pad + px + int(px * 0.28)
    ImageDraw.Draw(m).line([(pad, y), (pad + w, y)], fill=200, width=max(1, int(round(px * RULE))))
    return m


def _word(text, band_w, band_h, rgb):
    return S.word(text, band_w, band_h, lambda t, px: lit(outlined(t, px), rgb, px))


def callout(G, name, word, col):
    return S.centered(_word(word, G.BAND_W, G.BAND_H, col), G.CANVAS)


def comic(G, text, fill, name):
    return S.centered(_word(text, G.mc.BAND_W, G.WORD_BAND_H, fill), G.mc.CANVAS)


# The HUD face: the same Chakra Petch as lit tubes. The core carries the top of the ink's ramp and the glow its
# foot, so each textcolo.txt range lights the word in its own color (CshGh* ranges: saturated foot, white-hot top).

FACE = ("CSHGHOST", "CSHG")
TALL = 65
SIZE = 54
BASE = 49
HALO = 7           # glow padding each side of a glyph, pixels at TALL
HALO_BLUR = 4.0    # the glow's blur radius, pixels at TALL
HALO_MOST = 0.85   # the glow's strongest opacity
SPACE = 18 + 2 * HALO
KERNING = 2 - 2 * HALO


def glyph(G, ch):
    f = ImageFont.truetype(FONT, SIZE * WR)
    adv = int(f.getlength(ch)) + 2 * WR
    m = Image.new("L", (adv + 2 * HALO * WR, TALL * WR), 0)
    ImageDraw.Draw(m).text(((1 + HALO) * WR, BASE * WR), ch, font=f, fill=255, anchor="ls")
    m = m.resize((max(1, m.width // WR), TALL), Image.LANCZOS)
    core = np.asarray(m).astype(float) / 255
    glow = np.asarray(m.filter(ImageFilter.GaussianBlur(HALO_BLUR))).astype(float) / 255
    glow = np.clip(glow * 1.8, 0, 1) ** 0.8 * HALO_MOST
    a = np.maximum(core, glow)
    lum = np.where(a > 0, (core * 255 + (1 - core) * glow * 40) / np.maximum(a, 1e-6), 0)
    return np.clip(lum, 0, 255), 255 * a


def icon(G, fa, name, cp, fill, hot):
    """The icon's outline, the line LINE of its size, over a glow; a hot icon brighter."""
    K, n = fa.SS, fa.SIZE
    sd = G.signed(fa.glyph_mask(cp), K)
    body = Image.fromarray((G.cover(sd, 0, K) * 255).astype(np.uint8))
    r = max(1, int(round(body.height * LINE * 0.5)))
    edge = ImageChops.subtract(body, body.filter(ImageFilter.MinFilter(2 * r + 1)))
    c = np.array(fill[:3], float)
    c = c + (255 - c) * (0.45 if hot else 0.15)
    im = lit(edge, c, body.height * 0.5)
    out = Image.new("RGBA", body.size, (0, 0, 0, 0))
    im.thumbnail(out.size, Image.LANCZOS)
    out.alpha_composite(im, ((out.width - im.width) // 2, (out.height - im.height) // 2))
    return out.resize((n, n), Image.LANCZOS)


def plate(G, name, w, h, ins, scale):
    """The PDA GHOST holo strip as a frame: translucent navy glass, a blue tube round it with its glow, an ice tube
    along the foot, and ice brackets with a glow at the four corners."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    ex = np.minimum(xx, w - 1 - xx)
    ey = np.minimum(yy, h - 1 - yy)
    edge = np.minimum(ex, ey)
    hair = max(1.0, scale)
    tube = hair * 3.0
    k = ins[0] * 0.9

    def band(d, at, width):
        return np.clip(1 - np.abs(d - at) / width, 0, 1)

    line = band(edge, tube, hair * 1.4)
    halo = band(edge, tube, hair * 6.0) ** 1.5 * 0.7
    foot = band(h - 1 - yy, ins[3] * 0.42, hair * 1.1) * (ex > tube + hair)
    foot_halo = band(h - 1 - yy, ins[3] * 0.42, hair * 4.0) ** 1.5 * 0.5 * (ex > tube + hair)
    near = (ex < k) & (ey < k)
    corner = near * np.maximum(band(ex, tube, hair * 2.2) * (ey <= k), band(ey, tube, hair * 2.2) * (ex <= k))
    corner_halo = ((ex < k + hair * 4) & (ey < k + hair * 4)) * band(edge, tube, hair * 8.0) ** 1.5 * 0.8
    glass = (edge > tube).astype(float)
    NAVY_GLASS = NAVY * 0.6 + np.array([0x06, 0x1c, 0x38], float) * 0.4

    rgb = NAVY_GLASS[None, None] * np.ones((h, w, 1))
    a = glass * 0.74
    for amt, col in ((halo, BLUE), (foot_halo, ACCENT), (corner_halo, ACCENT), (line, BLUE * 0.6 + ACCENT * 0.4), (foot, ICE * 0.85 + ACCENT * 0.15),
                     (corner, ICE)):
        rgb = rgb * (1 - amt[..., None]) + col[None, None] * amt[..., None]
        a = np.maximum(a, amt)
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255, 0, 255)]).astype(np.uint8), "RGBA")
    return G.nine_ready(im, ins, 8)
