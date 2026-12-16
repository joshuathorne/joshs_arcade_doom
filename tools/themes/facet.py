"""FACET, the Siren theme: thin, widely spaced capitals drawn as a vector monitor draws them, a pale core with the
state's color as bloom; the same letters for the HUD; navy glass panels cut at two corners and edged in steel, as
the PDA's FACET theme. Every image is drawn here from Jura (SIL OFL 1.1, fetch_fonts.py). Hooks:
../theme_plugin.py.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _shared as S  # noqa: E402

FONTS = os.environ.get("ARCADE_FONTS", "E:/tmp/grim/fonts")
FONT = os.path.join(FONTS, "Jura.ttf")
WEIGHT = 600       # Jura's weight axis: thin enough to read as a line, heavy enough to hold its glow
TRACK = 0.16       # letter spacing, a share of the size

BANGS = 2

WR = S.WR
CORE = 0.65        # how far the core goes from the state's color towards white


def letters(text, px):
    """Coverage of `text` in tracked Jura capitals, `px` tall at the work resolution, padded for the bloom."""
    f = ImageFont.truetype(FONT, int(px))
    f.set_variation_by_axes([WEIGHT])
    t = text.upper()
    adv = [f.getlength(c) for c in t]
    w = int(sum(adv) + TRACK * px * (len(t) - 1)) + 2
    pad = int(px * 0.45)
    m = Image.new("L", (w + 2 * pad, int(px * 1.3) + 2 * pad), 0)
    d = ImageDraw.Draw(m)
    x = pad
    for c, a in zip(t, adv):
        d.text((x, pad + px), c, font=f, fill=255, anchor="ls")
        x += a + TRACK * px
    return m.crop(m.getbbox()) if m.getbbox() else m


def glowing(m, rgb, px):
    """The letters as light: two blooms of the color, wide and close, under a pale core."""
    c = np.array(rgb[:3], float)
    pad = int(px * 0.4)
    base = Image.new("L", (m.width + 2 * pad, m.height + 2 * pad), 0)
    base.paste(m, (pad, pad))
    a = np.asarray(base).astype(float) / 255
    wide = np.asarray(base.filter(ImageFilter.GaussianBlur(px * 0.16))).astype(float) / 255
    close = np.asarray(base.filter(ImageFilter.GaussianBlur(px * 0.05))).astype(float) / 255
    bloom = np.clip(wide * 1.6, 0, 1) * 0.8
    bloom = np.maximum(bloom, np.clip(close * 1.4, 0, 1))
    core = c + (255 - c) * CORE
    rgb_ = c[None, None] * np.ones(a.shape + (1,))
    rgb_ = rgb_ * (1 - a[..., None]) + core[None, None] * a[..., None]
    alpha = np.maximum(bloom, a)
    im = Image.fromarray(np.dstack([np.clip(rgb_, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")
    return im.crop(im.getbbox())


def _word(text, band_w, band_h, rgb):
    return S.word(text, band_w, band_h, lambda t, px: glowing(letters(t, px), rgb, px))


def callout(G, name, word, col):
    return S.centered(_word(word, G.BAND_W, G.BAND_H, col), G.CANVAS)


def comic(G, text, fill, name):
    return S.centered(_word(text, G.mc.BAND_W, G.WORD_BAND_H, fill), G.mc.CANVAS)


# The HUD face: the same Jura, plain, so the ranges give it its colors.

FACE = ("ATFACET", "ATFC")
TALL = 65
SIZE = 56
BASE = 50
SPACE = 18
KERNING = 2


def glyph(G, ch):
    f = ImageFont.truetype(FONT, SIZE * WR)
    f.set_variation_by_axes([500])
    adv = int(f.getlength(ch)) + 2 * WR
    m = Image.new("L", (adv, TALL * WR), 0)
    ImageDraw.Draw(m).text((WR, BASE * WR), ch, font=f, fill=255, anchor="ls")
    m = m.resize((max(1, adv // WR), TALL), Image.LANCZOS)
    a = np.asarray(m).astype(float) / 255
    return 255 * a, 255 * a


def icon(G, fa, name, cp, fill, hot):
    K, n = fa.SS, fa.SIZE
    sd = G.signed(fa.glyph_mask(cp), K)
    body = G.cover(sd, 0, K)
    m = Image.fromarray((body * 255).astype(np.uint8))
    im = glowing(m, fill, body.shape[0] * (0.5 if hot else 0.35))
    out = Image.new("RGBA", (body.shape[1], body.shape[0]), (0, 0, 0, 0))
    im.thumbnail(out.size, Image.LANCZOS)
    out.alpha_composite(im, ((out.width - im.width) // 2, (out.height - im.height) // 2))
    return out.resize((n, n), Image.LANCZOS)


def hit(G):
    """Four short strokes round the point of aim, light on a vector monitor."""
    k = 8
    N = G.HIT * k
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    c, r0, r1, w = N // 2, 7 * k, 14 * k, max(1, int(1.6 * k))
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        d.line([(c + sx * r0, c + sy * r0), (c + sx * r1, c + sy * r1)], fill=255, width=w)
    img = glowing(m, (143, 211, 255), N * 0.12)
    return S.centered(img, max(N, img.width, img.height)).resize((G.HIT, G.HIT), Image.LANCZOS)


# Plates: FACET's glass. Navy, cut at the top-right and bottom-left corners, edged in steel.

NAVY = np.array([8, 17, 28], float)
STEEL = np.array([47, 85, 119], float)


def plate(G, name, w, h, ins, scale):
    cut = min(ins[0], ins[1]) * 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    # Distance inside the outline: the box, less the two cut corners.
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    tr = ((w - 1 - xx) + yy - cut) / np.sqrt(2)
    bl = (xx + (h - 1 - yy) - cut) / np.sqrt(2)
    edge = np.minimum(edge, np.minimum(tr, bl))
    hair = max(1.0, 1.0 * scale)
    line = np.clip(1 - np.abs(edge - hair * 1.5) / hair, 0, 1)
    rgb = NAVY[None, None] * np.ones((h, w, 1))
    rgb = rgb * (1 - line[..., None]) + STEEL[None, None] * line[..., None]
    alpha = np.where(line > 0, 150 + 105 * line, 217)
    alpha = np.where(edge < hair * 0.5, 0, alpha)
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8), "RGBA")
    return G.nine_ready(im, ins, 8)
