"""GHOST, after the PDA's GHOST theme: monoline. One style, set below, draws every image: hollow capitals in a fine
line over a glow of their color with a hairline under the word (callouts, comic words); the same face filled for
the HUD; icons as outlines; a hitmarker of four strokes; navy glass plates edged in GHOST's blue, a hairline under
their foot. Drawn from Chakra Petch (SIL OFL 1.1, fetch_fonts.py). Hooks: ../theme_plugin.py.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _shared as S  # noqa: E402

FONTS = os.environ.get("ARCADE_FONTS", "E:/tmp/grim/fonts")
FONT = os.path.join(FONTS, "ChakraPetch-SemiBold.ttf")

# The style: every share is of the letters' size, or of the image's for icons, the hitmarker and plates.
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


# The HUD face: the same Chakra Petch, filled so it reads at HUD sizes, plain so the ranges give it its colors.

FACE = ("CSHGHOST", "CSHG")
TALL = 65
SIZE = 56
BASE = 50
SPACE = 18
KERNING = 1


def glyph(G, ch):
    f = ImageFont.truetype(FONT, SIZE * WR)
    adv = int(f.getlength(ch)) + 2 * WR
    m = Image.new("L", (adv, TALL * WR), 0)
    ImageDraw.Draw(m).text((WR, BASE * WR), ch, font=f, fill=255, anchor="ls")
    m = m.resize((max(1, adv // WR), TALL), Image.LANCZOS)
    a = np.asarray(m).astype(float) / 255
    return 255 * a, 255 * a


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


def hit(G):
    """Four short strokes round the point of aim, in GHOST's accent."""
    k = 8
    N = G.HIT * k
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    c, r0, r1, w = N // 2, 7 * k, 14 * k, max(1, int(1.6 * k))
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        d.line([(c + sx * r0, c + sy * r0), (c + sx * r1, c + sy * r1)], fill=255, width=w)
    img = lit(m, ACCENT, N * 0.5)
    return S.centered(img, max(N, img.width, img.height)).resize((G.HIT, G.HIT), Image.LANCZOS)


def plate(G, name, w, h, ins, scale):
    """Navy glass edged in GHOST's blue with a glow of it, and a hairline in the accent along the foot inside."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    hair = max(1.0, 1.0 * scale)
    line = np.clip(1 - np.abs(edge - hair * 2.5) / hair, 0, 1)
    glow = np.clip(1 - np.abs(edge - hair * 2.5) / (hair * 3.0), 0, 1) * 0.35
    foot = (h - 1 - yy)
    rule = np.clip(1 - np.abs(foot - ins[3] * 0.45) / hair, 0, 1) * (np.minimum(xx, w - 1 - xx) > ins[0] * 0.5)
    rgb = NAVY[None, None] * np.ones((h, w, 1))
    rgb = rgb * (1 - glow[..., None]) + BLUE[None, None] * glow[..., None]
    rgb = rgb * (1 - line[..., None]) + BLUE[None, None] * line[..., None]
    rgb = rgb * (1 - rule[..., None]) + ACCENT[None, None] * rule[..., None]
    alpha = np.where(edge < hair * 2.5, np.maximum(glow, line), np.maximum(0.84, np.maximum(line, rule)))
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)]).astype(np.uint8), "RGBA")
    return G.nine_ready(im, ins, 8)
