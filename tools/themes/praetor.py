"""PRAETOR, for the Doom 2016-style games, after the PDA's PRAETOR theme, drawn lean rather than as those games' heavy
plates: one style, set below, draws every image. Wide square capitals that run from white at the top into the state's
color, a thin shadow and a faint ember glow, a hairline in red under the word's first stretch; the same letters' sibling
Saira, semi-expanded and light, on the HUD; icons in the same paint; thin dark glass plates cut at two corners, a steel
hairline round them, a lit stroke at the top left and a red one at the foot right. Drawn from Michroma and Saira (SIL
OFL 1.1, fetch_fonts.py). Hooks: ../theme_plugin.py.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _shared as S  # noqa: E402

FONTS = os.environ.get("ARCADE_FONTS", "E:/tmp/grim/fonts")
WIDE = os.path.join(FONTS, "Michroma-Regular.ttf")
HUD = os.path.join(FONTS, "Saira.ttf")

# The style: every share is of the letters' size, or of the image's for icons, the hitmarker and plates.
TRACK = 0.05       # letter spacing
HOT = 0.80         # how far the top of a letter goes from the state's color towards white
SHADOW = 0.035     # the shadow's offset, down and right
GLOW = 0.10        # the ember glow's blur radius
GLOW_MOST = 0.45   # its strongest opacity
RULE = 0.025       # the red hairline under the word
RULE_SPAN = 0.35   # how much of the word it runs under, from the left

# The palette of pda_themes/pda_themes/praetor.zs.
RED = np.array([0xe8, 0x35, 0x2a], float)      # accent
STEEL = np.array([0x8a, 0xa0, 0xb4], float)    # glassEdge
LIT = np.array([0xb4, 0xca, 0xde], float)      # the lit stroke
GLASS = np.array([0x0b, 0x0d, 0x11], float)    # glass
SHADE = np.array([4, 4, 6], float)

BANGS = 2
WR = S.WR

HUD_WEIGHT, HUD_WIDTH = 500, 112   # Saira's axes: a light semi-expanded face


def letters(text, px):
    """Coverage of `text` in tracked Michroma capitals `px` tall at the work resolution, padded for the glow."""
    f = ImageFont.truetype(WIDE, int(px))
    t = text.upper()
    adv = [f.getlength(c) for c in t]
    w = int(sum(adv) + TRACK * px * (len(t) - 1)) + 2
    pad = int(px * 0.4)
    m = Image.new("L", (w + 2 * pad, int(px * 1.4) + 2 * pad), 0)
    d = ImageDraw.Draw(m)
    x = pad
    for c, a in zip(t, adv):
        d.text((x, pad + px), c, font=f, fill=255, anchor="ls")
        x += a + TRACK * px
    return m


def painted(m, rgb, px, rule=False):
    """Coverage `m` painted: white at the top of its ink into `rgb` at the foot, a thin shadow, a faint glow of
    `rgb`; with `rule`, a red hairline under the first stretch of the ink."""
    c = np.array(rgb[:3], float)
    box = m.getbbox()
    if not box:
        return Image.new("RGBA", m.size, (0, 0, 0, 0))
    a = np.asarray(m).astype(float) / 255
    h, w = a.shape
    y = np.clip((np.arange(h)[:, None] - box[1]) / max(1, box[3] - box[1]), 0, 1)
    top = c + (255 - c) * HOT
    fill = top[None, None] * (1 - y[..., None]) + c[None, None] * y[..., None]
    off = max(1, int(round(px * SHADOW)))
    shade = np.roll(np.roll(a, off, 0), off, 1) * (1 - a)
    glow = np.asarray(m.filter(ImageFilter.GaussianBlur(max(1.0, px * GLOW)))).astype(float) / 255
    glow = np.clip(glow * 1.6, 0, 1) * GLOW_MOST
    rgb_ = c[None, None] * np.ones((h, w, 1))
    alpha = glow.copy()
    rgb_ = rgb_ * (1 - shade[..., None]) + SHADE[None, None] * shade[..., None]
    alpha = np.maximum(alpha, shade * 0.85)
    rgb_ = rgb_ * (1 - a[..., None]) + fill * a[..., None]
    alpha = np.maximum(alpha, a)
    if rule:
        ry = box[3] + max(2, int(px * 0.12))
        rh = max(1, int(round(px * RULE)))
        rx = int(box[0] + (box[2] - box[0]) * RULE_SPAN)
        if ry + rh < h:
            rgb_[ry:ry + rh, box[0]:rx] = RED
            alpha[ry:ry + rh, box[0]:rx] = 1.0
    im = Image.fromarray(np.dstack([np.clip(rgb_, 0, 255), np.clip(alpha, 0, 1) * 255]).astype(np.uint8), "RGBA")
    return im.crop(im.getbbox())


def _word(text, band_w, band_h, rgb):
    return S.word(text, band_w, band_h, lambda t, px: painted(letters(t, px), rgb, px, rule=True))


def callout(G, name, word, col):
    return S.centered(_word(word, G.BAND_W, G.BAND_H, col), G.CANVAS)


def comic(G, text, fill, name):
    return S.centered(_word(text, G.mc.BAND_W, G.WORD_BAND_H, fill), G.mc.CANVAS)


# The HUD face: Saira, light and semi-expanded, plain so the ranges give it its colors.

FACE = ("ATPRAE", "ATPR")
TALL = 65
SIZE = 54
BASE = 50
SPACE = 18
KERNING = 1


def glyph(G, ch):
    f = ImageFont.truetype(HUD, SIZE * WR)
    f.set_variation_by_axes([HUD_WEIGHT, HUD_WIDTH])
    adv = int(f.getlength(ch)) + 2 * WR
    m = Image.new("L", (adv, TALL * WR), 0)
    ImageDraw.Draw(m).text((WR, BASE * WR), ch, font=f, fill=255, anchor="ls")
    m = m.resize((max(1, adv // WR), TALL), Image.LANCZOS)
    a = np.asarray(m).astype(float) / 255
    return 255 * a, 255 * a


def icon(G, fa, name, cp, fill, hot):
    """The icon in the letters' paint; a hot icon whiter."""
    K, n = fa.SS, fa.SIZE
    sd = G.signed(fa.glyph_mask(cp), K)
    body = Image.fromarray((G.cover(sd, 0, K) * 255).astype(np.uint8))
    c = np.array(fill[:3], float)
    c = c + (255 - c) * (0.35 if hot else 0.0)
    im = painted(body, c, body.height * 0.5)
    out = Image.new("RGBA", body.size, (0, 0, 0, 0))
    im.thumbnail(out.size, Image.LANCZOS)
    out.alpha_composite(im, ((out.width - im.width) // 2, (out.height - im.height) // 2))
    return out.resize((n, n), Image.LANCZOS)


def hit(G):
    """Four thin strokes round the point of aim, white into red."""
    k = 8
    N = G.HIT * k
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    c, r0, r1, w = N // 2, 7 * k, 14 * k, max(1, int(1.4 * k))
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        d.line([(c + sx * r0, c + sy * r0), (c + sx * r1, c + sy * r1)], fill=255, width=w)
    img = painted(m, RED, N * 0.5)
    return S.centered(img, max(N, img.width, img.height)).resize((G.HIT, G.HIT), Image.LANCZOS)


def plate(G, name, w, h, ins, scale):
    """Thin dark glass cut at the top-left and bottom-right corners, a steel hairline round it, a lit stroke along
    the top after the first cut and a red one along the foot before the second, each within the corner's band."""
    cut = min(ins[0], ins[1]) * 0.35
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    tl = (xx + yy - cut) / np.sqrt(2)
    br = ((w - 1 - xx) + (h - 1 - yy) - cut) / np.sqrt(2)
    edge = np.minimum(edge, np.minimum(tl, br))
    hair = max(1.0, 1.0 * scale)
    line = np.clip(1 - np.abs(edge - hair * 1.5) / hair, 0, 1)
    top = (np.abs(yy - hair * 1.5) < hair) & (xx > cut + 2) & (xx < ins[0] - 2)
    foot = (np.abs((h - 1 - yy) - hair * 1.5) < hair) & ((w - 1 - xx) > cut + 2) & ((w - 1 - xx) < ins[2] - 2)
    rgb = GLASS[None, None] * np.ones((h, w, 1))
    rgb = rgb * (1 - line[..., None]) + STEEL[None, None] * line[..., None]
    rgb = np.where(top[..., None], LIT, rgb)
    rgb = np.where(foot[..., None], RED, rgb)
    alpha = np.where(line > 0, 0.80 * 0.6 + 0.4 * line, 0.80)
    alpha = np.where(top | foot, 1.0, alpha)
    alpha = np.where(edge < hair * 0.5, 0, alpha)
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255]).astype(np.uint8), "RGBA")
    return G.nine_ready(im, ins, 8)
