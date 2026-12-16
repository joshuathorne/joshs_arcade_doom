"""Draws the HUD art of a theme set through its renderer: element icons, the hitmarker, and nine-slice panel plates.

Run (cwd anywhere but E:/tmp; numpy, scipy and Pillow):
  python tools/make_themeart.py --set ghost|facet|praetor|all
  python tools/make_themeart.py --set all --sheet E:/tmp     also writes themeart_sheet_<set>.png there
  python tools/make_themeart.py --set <set> --root ../arcade_themes
                                                             a theme module's set, into that tree

| Output                                   | Size    | Drops in for                  | Hook (theme_plugin.py) |
| graphics/cshicon/<set>/csh_el_*.png, *H  | 72x72   | graphics/cshicon/ (same names)| icon                   |
| graphics/callouts/<set>/HITMARKR.png     | 40x40   | graphics/HITMARKR.png         | hit                    |
| graphics/panels/<set>/cshcard.png         | 256x256 | results card backing          | plate                  |
| graphics/panels/<set>/cshstrip.png        | 160x64  | threat panel row list         | plate                  |

Icons keep the default set's glyphs, footprint and center: the glyph masks come from the PDA's
tools/make_icons.py (ELEMENTS, glyph_mask), which this script only reads, and the fill is each element's pip-bar
color (CSH_Elements.GetRGB). signed() and cover() turn a mask into a signed distance and its coverage. The
hitmarker keeps the default's 40x40 canvas, diagonal arms and clear center.

Plates are drawn for a stretching nine-slice: nine_ready() makes every edge row or column between the insets one
copy and the center one flat color, so stretched and tiled draws theme the same. Light text reads on the center.
INSETS lists left, top, right, bottom per plate. The csh prefix keeps the plates' 8-character lump names clear of
bare source literals ("card" in csh_classes/profiles.txt), which audit_art_names.py counts as references. The Font
Awesome glyphs need fontawesomefree in E:/tmp/pylibs (see make_icons.py).
"""
import argparse
import theme_plugin as TP
import importlib.util
import os
import sys
import zlib

sys.dont_write_bytecode = True

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
GFX = os.path.normpath(os.path.join(HERE, "..", "graphics"))
PDA_ICONS = os.path.normpath(os.path.join(HERE, "..", "..", "pda", "tools", "make_icons.py"))

# Nine-slice insets (left, top, right, bottom) in pixels of the plate.
INSETS = {"cshcard": (40, 40, 40, 40), "cshstrip": (20, 20, 20, 20)}
PLATES = {"cshcard": (256, 256), "cshstrip": (160, 64)}

HIT = 40            # hitmarker canvas; the default's arms are centered on it


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pda_icons():
    return load("pda_make_icons", PDA_ICONS)


def signed(mask, k):
    """Signed distance to the mask's edge in final pixels, positive inside."""
    ins = np.asarray(mask) >= 128
    din = ndimage.distance_transform_edt(ins)
    dout = ndimage.distance_transform_edt(~ins)
    return np.where(ins, din - 0.5, 0.5 - dout) / k


def cover(sd, at, k):
    """Coverage of sd > at, antialiased over one hi-res pixel."""
    return np.clip((sd - at) * k + 0.5, 0, 1)


def write_icons(game, fa, P):
    out = os.path.join(GFX, "cshicon", game)
    os.makedirs(out, exist_ok=True)
    made = []
    for name, cp, fill in fa.ELEMENTS:
        for hot in (False, True):
            im = P.icon(sys.modules[__name__], fa, name, cp, fill, hot)
            p = os.path.join(out, name + ("H" if hot else "") + ".png")
            im.save(p, optimize=True)
            made.append(p)
    print("%-6s icons      %d files in %s" % (game, len(made), out))
    return made


def write_hit(game, P):
    out = os.path.join(GFX, "callouts", game)
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, "HITMARKR.png")
    P.hit(sys.modules[__name__]).save(p, optimize=True)
    print("%-6s hitmarker  %s" % (game, p))
    return p


def write_plates(game, P):
    out = os.path.join(GFX, "panels", game)
    os.makedirs(out, exist_ok=True)
    made = []
    for name, (w, h) in PLATES.items():
        ins = INSETS[name]
        im = P.plate(sys.modules[__name__], name, w, h, ins, ins[0] / 40.0)
        p = os.path.join(out, name + ".png")
        im.save(p, optimize=True)
        made.append(p)
        print("%-6s plate      %s %dx%d insets l,t,r,b = %d,%d,%d,%d" % ((game, p, w, h) + ins))
    return made


# Plates

def nine_ready(im, ins, blend, keep_center=False):
    """Makes every edge uniform along the way it stretches and the center one color; corners ease into
    the edges over the last `blend` pixels before each inset. `keep_center` leaves the center as drawn, to be
    stretched with the plate: draw it to meet the edges' color at the inset."""
    px = np.asarray(im).astype(float)
    h, w = px.shape[:2]
    l, t, r, b = ins
    mx, my = w // 2, h // 2
    top = px[:, mx:mx + 1].copy()          # each row's edge value, as the top/bottom edges carry it
    side = px[my:my + 1, :].copy()          # each column's edge value, as the side edges carry it
    out = px.copy()
    out[:, l:w - r] = top
    out[t:h - b] = side
    out[t:h - b, l:w - r] = px[my, mx]
    if blend:
        xs = np.arange(w) + 0.5
        ys = np.arange(h) + 0.5
        kx = np.clip(1 - np.where(xs < l, l - xs, xs - (w - r)) / blend, 0, 1)
        ky = np.clip(1 - np.where(ys < t, t - ys, ys - (h - b)) / blend, 0, 1)
        cy = (ys < t) | (ys > h - b)
        cx = (xs < l) | (xs > w - r)
        corner = cy[:, None] & cx[None, :]
        kx2 = np.broadcast_to(kx[None, :], (h, w))
        ky2 = np.broadcast_to(ky[:, None], (h, w))
        a = np.where(corner, kx2, 0)[..., None]
        bb = np.where(corner, ky2, 0)[..., None]
        towards_top = np.broadcast_to(top, (h, w, 4))
        towards_side = np.broadcast_to(side, (h, w, 4))
        blended = out * (1 - a) + towards_top * a
        blended = blended * (1 - bb) + towards_side * bb
        out = np.where(corner[..., None], blended, out)
    if keep_center:
        out[t:h - b, l:w - r] = px[t:h - b, l:w - r]
    res = Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGBA")
    check_nine(res, ins, keep_center)
    return res


def check_nine(im, ins, keep_center=False):
    px = np.asarray(im).astype(int)
    h, w = px.shape[:2]
    l, t, r, b = ins
    mid = px[:, l:w - r]
    if keep_center:
        mid = np.concatenate([mid[:t], mid[h - b:]])
    assert abs(mid - mid[:, :1]).max() <= 0, "top and bottom edges vary along their length"
    mid = px[t:h - b]
    if keep_center:
        mid = np.concatenate([mid[:, :l], mid[:, w - r:]], axis=1)
    assert abs(mid - mid[:1]).max() <= 0, "side edges vary along their length"



# Contact sheet

def nine(im, ins, W, H):
    """Draws a plate at W x H the way a stretching nine-slice does."""
    l, t, r, b = ins
    w, h = im.size
    xs = [(0, l, 0, l), (l, w - r, l, W - r), (w - r, w, W - r, W)]
    ys = [(0, t, 0, t), (t, h - b, t, H - b), (h - b, h, H - b, H)]
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if dx1 > dx0 and dy1 > dy0:
                out.paste(im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.BILINEAR), (dx0, dy0))
    return out


def scene(game, w, h):
    """A dim noisy wall and floor to judge the art against."""
    rng = np.random.default_rng(zlib.crc32(("%s/scene/%d/%d" % (game, w, h)).encode()))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    lo = np.asarray(Image.fromarray((rng.random((h // 8 + 2, w // 8 + 2)) * 255).astype(np.uint8))
                    .resize((w, h), Image.BICUBIC)).astype(float) / 255
    rgb = np.array([74, 78, 66.0])[None, None] * (0.55 + 0.35 * lo + 0.15 * rng.random((h, w)))[..., None]
    floor = np.clip((yy / h - 0.62) / 0.38, 0, 1)
    rgb = rgb * (1 - floor * 0.55)[..., None]
    lamp = np.exp(-(((xx - w * 0.3) / (w * 0.5)) ** 2 + ((yy - h * 0.3) / (h * 0.6)) ** 2))
    rgb = rgb * (0.55 + 0.6 * lamp)[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full((h, w), 255.0)]).astype(np.uint8), "RGBA")


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


IMPACT = "C:/Windows/Fonts/impact.ttf"
BOLD = "C:/Windows/Fonts/arialbd.ttf"


def label(d, xy, text, size=14, fill=(210, 210, 210)):
    d.text(xy, text, font=font(BOLD, size), fill=fill)


def card_text(im, scale):
    d = ImageDraw.Draw(im)
    W, H = im.size
    f1 = font(BOLD, int(13 * scale))
    f2 = font(IMPACT, int(44 * scale))
    f3 = font(BOLD, int(12 * scale))
    d.text((W / 2, H * 0.2), "MAP07  DEAD SIMPLE", font=f1, fill=(170, 170, 170), anchor="mm")
    d.text((W / 2, H * 0.43), "1,284,450", font=f2, fill=(255, 210, 60), anchor="mm")
    d.text((W / 2, H * 0.6), "SCORE", font=f1, fill=(170, 170, 170), anchor="mm")
    rows = [("KILLS", "45 / 52"), ("CHAIN", "x12"), ("STYLE", "S")]
    y = H * 0.7
    for k, v in rows:
        if y > H - 30 * scale:
            break
        d.text((W * 0.22, y), k, font=f3, fill=(200, 200, 200))
        d.text((W * 0.78, y), v, font=f3, fill=(235, 235, 235), anchor="ra")
        y += 16 * scale


def strip_text(im, scale):
    d = ImageDraw.Draw(im)
    W, H = im.size
    f = font(BOLD, int(12 * scale))
    rows = [("IMP FIREBALL", "0.2s", (255, 70, 60)), ("CACO BALL", "0.6s", (255, 170, 40)),
            ("MANCUBUS", "1.4s", (120, 210, 255)), ("REVENANT", "1.9s", (120, 210, 255))]
    y = 18 * scale
    for n, t, c in rows:
        if y + 14 * scale > H - 12 * scale:
            break
        d.text((22 * scale, y), n, font=f, fill=c)
        d.text((W - 22 * scale, y), t, font=f, fill=c, anchor="ra")
        y += 17 * scale


def tint_overlay(im, col):
    """DTA_ColorOverlay at full alpha: every pixel takes the color, alpha kept (the kill-shot tint)."""
    a = im.getchannel("A")
    out = Image.new("RGBA", im.size, col + (255,))
    out.putalpha(a)
    return out


def sheet(game, path, fa):
    W = 1500
    out = Image.new("RGBA", (W, 2200), (34, 34, 36, 255))
    d = ImageDraw.Draw(out)
    y = 8
    label(d, (12, y), "%s  element icons: 1x over a scene and over gray, then 2x, then pip sizes 36 and 24 px; default set on the right" % game.upper(), 16)
    y += 26
    names = [nm + suf for nm, _, _ in fa.ELEMENTS for suf in ("", "H")]
    icons = [Image.open(os.path.join(GFX, "cshicon", game, nm + ".png")).convert("RGBA") for nm in names]
    defaults = [Image.open(os.path.join(GFX, "cshicon", nm + ".png")).convert("RGBA") for nm in names]

    bg = scene(game, W, 92)
    out.alpha_composite(bg, (0, y))
    for i, im in enumerate(icons):
        out.alpha_composite(im, (12 + i * 80, y + 10))
    for i, im in enumerate(defaults[:6]):
        out.alpha_composite(im, (830 + i * 80, y + 10))
    y += 96
    d.rectangle([0, y, W, y + 88], fill=(128, 128, 128))
    for i, im in enumerate(icons):
        out.alpha_composite(im, (12 + i * 80, y + 8))
    y += 94
    out.alpha_composite(scene(game, W, 300), (0, y))
    for i, im in enumerate(icons):
        out.alpha_composite(im.resize((144, 144), Image.LANCZOS), (12 + (i % 10) * 148 if i < 10 else 0, y + 6) if i < 10 else (12 + (i - 10) * 148, y + 154))
    y += 304
    out.alpha_composite(scene(game, W, 70), (0, y))
    for i, im in enumerate(icons):
        out.alpha_composite(im.resize((36, 36), Image.LANCZOS), (12 + i * 44, y + 4))
        out.alpha_composite(im.resize((24, 24), Image.LANCZOS), (12 + i * 44 + 6, y + 44))
    for i, im in enumerate(defaults):
        out.alpha_composite(im.resize((36, 36), Image.LANCZOS), (W - 460 + i * 44, y + 4))
        out.alpha_composite(im.resize((24, 24), Image.LANCZOS), (W - 460 + i * 44 + 6, y + 44))
    y += 80

    label(d, (12, y), "hitmarker over a scene with a crosshair: 1x, 2x, 3x, kill-shot tint at 2x; default at 2x last", 16)
    y += 26
    hit = Image.open(os.path.join(GFX, "callouts", game, "HITMARKR.png")).convert("RGBA")
    dflt = Image.open(os.path.join(GFX, "HITMARKR.png")).convert("RGBA")
    cells = [(hit, 1), (hit, 2), (hit, 3), (tint_overlay(hit, (255, 60, 60)), 2), (dflt, 2)]
    x = 12
    for im, k in cells:
        cw = 220
        cell = scene(game, cw, 200)
        cd = ImageDraw.Draw(cell)
        cx, cy = cw // 2, 100
        for dxy in ((-5, 0, -2, 0), (2, 0, 5, 0), (0, -5, 0, -2), (0, 2, 0, 5)):
            cd.line([(cx + dxy[0], cy + dxy[1]), (cx + dxy[2], cy + dxy[3])], fill=(90, 255, 90), width=1)
        big = im.resize((HIT * k, HIT * k), Image.NEAREST if k > 1 else Image.LANCZOS)
        cell.alpha_composite(big, (cx - HIT * k // 2, cy - HIT * k // 2))
        out.alpha_composite(cell, (x, y))
        x += cw + 10
    y += 210

    label(d, (12, y), "results card plate, nine-sliced at 260x190, 440x300, 640x400 (insets %s)" % (INSETS["cshcard"],), 16)
    y += 26
    card = Image.open(os.path.join(GFX, "panels", game, "cshcard.png")).convert("RGBA")
    back = scene(game, W, 420)
    back = Image.alpha_composite(back, Image.new("RGBA", back.size, (0, 0, 0, 150)))
    out.alpha_composite(back, (0, y))
    x = 12
    for (cw, ch), sc in (((260, 190), 0.75), ((440, 300), 1.1), ((640, 400), 1.45)):
        p = nine(card, INSETS["cshcard"], cw, ch)
        card_text(p, sc)
        out.alpha_composite(p, (x, y + 8))
        x += cw + 14
    y += 430

    label(d, (12, y), "threat panel strip, nine-sliced at 220x80, 300x120, 420x170 (insets %s)" % (INSETS["cshstrip"],), 16)
    y += 26
    strip = Image.open(os.path.join(GFX, "panels", game, "cshstrip.png")).convert("RGBA")
    out.alpha_composite(scene(game, W, 200), (0, y))
    x = 12
    for (cw, ch), sc in (((220, 80), 0.9), ((300, 120), 1.0), ((420, 170), 1.25)):
        p = nine(strip, INSETS["cshstrip"], cw, ch)
        strip_text(p, sc)
        out.alpha_composite(p, (x, y + 12))
        x += cw + 14
    y += 200
    label(d, (12, y), "the plates as stored, 1x", 16)
    y += 26
    out.alpha_composite(card, (12, y))
    out.alpha_composite(strip, (12 + card.width + 20, y))
    y += card.height
    out = out.crop((0, 0, W, y + 8))
    out.convert("RGB").save(path)
    print("sheet  %s" % path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", required=True, help="%s, a renderer under --root's tools/themes/, or all"
                    % ", ".join(TP.BUILTIN))
    ap.add_argument("--sheet", help="directory for themeart_sheet_<set>.png")
    ap.add_argument("--root", metavar="DIR", help="mod tree to write into (default: the arcade); a theme module such as ../arcade_themes")
    a = ap.parse_args()
    if a.root:
        global GFX
        GFX = os.path.normpath(os.path.join(a.root, "graphics"))
    fa = pda_icons()
    for game in TP.sets(a.root, a.set):
        P = TP.load(a.root, game)
        write_icons(game, fa, P)
        write_hit(game, P)
        write_plates(game, P)
        if a.sheet:
            sheet(game, os.path.join(a.sheet, "themeart_sheet_%s.png" % game), fa)


if __name__ == "__main__":
    main()
