"""Draws the Hexen, BlooM, GHOST and PHOSPHOR themes of the HUD art: element icons, the hitmarker, and nine-slice panel
plates.

Run (cwd anywhere but E:/tmp; numpy, scipy and Pillow):
  python tools/make_themeart.py --set hexen|bloom|ghost|phosphor|all
  python tools/make_themeart.py --set all --sheet E:/tmp     also writes lookart_sheet_<set>.png there

| Output                                   | Size    | Drops in for                  |
| graphics/cshicon/<set>/csh_el_*.png, *H  | 72x72   | graphics/cshicon/ (same names)|
| graphics/callouts/<set>/HITMARKR.png     | 40x40   | graphics/HITMARKR.png         |
| graphics/panels/<set>/cshcard.png         | 256x256 | results card backing          |
| graphics/panels/<set>/cshstrip.png        | 160x64  | threat panel row list         |

| Set   | Icons                                              | Hitmarker                        | Plates                                   |
| hexen | the glyph as enamel in a raised gilt-bronze cell,  | four bone-silver daggers carved  | carved stone: a rolled moulding, a gilt  |
|       | dark lip; hot: the enamel glows white towards its  | as a V, each with a crossbar;    | groove, corner blocks with iron bosses   |
|       | core, the bronze brightens, a halo of its colour   | dark lip and shadow              | cut with runes; near-black field         |
| bloom | the glyph as wet tissue of its colour, veined, in  | four curved knife slashes of wet | an old brass pipe round a rusted steel   |
|       | a rim of clotted blood with runs; hot: pale core,  | blood, flung drops; dark lip     | lip, meat between it and a blood gutter, |
|       | fresh blood rim, a halo of its colour              | and shadow                       | couplings and rot at the corners         |
| ghost | the glyph as a hologram: a bright contour of its   | four cyan corner brackets and    | navy glass in a thin blue frame, two     |
|       | colour over a translucent scanlined fill, a glow;  | cardinal ticks, pixel-crisp, a   | corners cut and lit cyan; card: a        |
|       | hot: white core, stronger glow, amber lock ticks   | navy lip and a faint glow        | scanlined header with a hatched tab and  |
|       | at the corners                                     |                                  | an amber cursor, ruled and ticked        |
|       |                                                    |                                  | corners; strip: a lit left rail          |
| phos- | the glyph lit on an old IBM green screen: soft     | four diagonal arms of soft beam  | CRT glass in a soft dark surround,       |
| phor  | scanlined beam, brighter rim, bloom and halation,  | spots, the inner one burning,    | darker into its corners, a green glow    |
|       | honeycomb and grain; hot: burns white, wider       | a bloom and a dark lip           | leaking from its edge, honeycomb; card:  |
|       | halation, a block cursor in its corner             |                                  | a status line, strip: a prompt chevron   |

Icons keep the default set's glyphs, footprint and centre: the glyph masks come from the PDA's
tools/make_icons.py (ELEMENTS, glyph_mask) and the fill is each element's pip-bar colour
(CSH_Elements.GetRGB). The hitmarker keeps the default's 40x40 canvas, diagonal arms and clear centre.

Plates are drawn for a stretching nine-slice: between the insets every edge row or column is one copy,
and the centre is one flat colour, so stretched and tiled draws theme the same. Light text reads on the
centre. INSETS lists left, top, right, bottom per plate. The csh prefix keeps the plates' 8-character
lump names clear of bare source literals ("card" in csh_classes/profiles.txt), which audit_art_names.py
counts as references. The Font Awesome glyphs need fontawesomefree in E:/tmp/pylibs (see make_icons.py).

GHOST is the PDA's GHOST theme (pda_classes/shell/ghost.txt): Project Brutality's blue HUD over an early
computer display. Its hatched tab takes the gauge colours from ../../pda/tools/make_artghost.py. The plates'
header scanlines run only along the top band, where every column is one copy; the centre stays flat.

Helpers come from ../../pda_themes/tools (make_grimoire: noise, light, solid; make_charnel: meat, steel),
../../pda/tools/make_icons.py and ../../pda/tools/make_artghost.py, which this script only reads; no
bytecode cache is written there.
Every image is seeded by its set and name, so a rerun writes the same pixels.
"""
import argparse
import theme_plugin as TP
import importlib.util
import math
import os
import sys
import zlib

sys.dont_write_bytecode = True

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
GFX = os.path.normpath(os.path.join(HERE, "..", "graphics"))
THEMES = os.path.normpath(os.path.join(HERE, "..", "..", "pda_themes", "tools"))
PDA_ICONS = os.path.normpath(os.path.join(HERE, "..", "..", "pda", "tools", "make_icons.py"))
PDA_GHOST = os.path.normpath(os.path.join(HERE, "..", "..", "pda", "tools", "make_artghost.py"))
SETS = ("hexen", "bloom", "ghost", "phosphor")

# Nine-slice insets (left, top, right, bottom) in pixels of the plate.
INSETS = {"cshcard": (40, 40, 40, 40), "cshstrip": (20, 20, 20, 20)}
PLATES = {"cshcard": (256, 256), "cshstrip": (160, 64)}

if THEMES not in sys.path:
    sys.path.insert(0, THEMES)
import make_grimoire as G   # noqa: E402
import make_charnel as C    # noqa: E402
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import phosphor as PH       # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pda_icons():
    return load("pda_make_icons", PDA_ICONS)


def seed(*tag):
    """Reseeds the generator make_grimoire.noise (and make_charnel through it) draws from."""
    G.rng = np.random.default_rng(zlib.crc32("/".join(tag).encode()))
    return G.rng


def rgba(rgb, a):
    return G.solid(rgb, a)


def mix(a, b, k):
    k = np.clip(k, 0, 1)[..., None]
    return a * (1 - k) + b * k


def signed(mask, k):
    """Signed distance to the mask's edge in final pixels, positive inside."""
    ins = np.asarray(mask) >= 128
    din = ndimage.distance_transform_edt(ins)
    dout = ndimage.distance_transform_edt(~ins)
    return np.where(ins, din - 0.5, 0.5 - dout) / k


def cover(sd, at, k):
    """Coverage of sd > at, antialiased over one hi-res pixel."""
    return np.clip((sd - at) * k + 0.5, 0, 1)


def glow_under(im, sd_px, col, reach, strength):
    """A halo of col outside the shape, fading over reach pixels; drawn under im."""
    beyond = np.maximum(0.0, -sd_px)
    a = np.exp(-beyond / reach) * strength * 255
    halo = rgba(np.broadcast_to(np.array(col, float), sd_px.shape + (3,)), a)
    halo.alpha_composite(im)
    return halo


# Element icons

def hexen_icon(fa, name, cp, fill, hot):
    """Champleve: enamel of the element's colour in a raised cell of gilt bronze, a dark lip round it."""
    seed("hexen", name, "hot" if hot else "")
    K, n = fa.SS, fa.SIZE
    N = n * K
    sd = signed(fa.glyph_mask(cp), K)
    RW, OL = 2.0, 1.1
    c = np.array(fill, float)

    t = np.clip((sd + RW) / RW, 0, 1)
    ridge = np.sin(t * math.pi) * (sd <= 0) * (sd > -RW)
    dome = (1 - np.exp(-np.maximum(sd, 0) / 1.4)) * (sd > 0)
    hammer = G.noise(N, N, 2.5 * K, 3) * 0.12 * K
    hgt = ridge * RW * K * 0.55 + (dome * 0.6 - 0.45) * K * (sd > 0) + hammer * (sd <= 0)
    li, sp = G.light(hgt, 1.0, 0.38)

    tarnish = np.clip(0.82 + G.noise(N, N, 6 * K, 3) * 0.3, 0.5, 1.2)
    bronze = G.GOLD * (0.95 if hot else 0.74)
    rim = bronze[None, None] * (li * tarnish * (1.18 if hot else 1.0))[..., None] \
        + (sp * 120)[..., None] * np.array([1.0, 0.9, 0.7])

    mott = 1 + G.noise(N, N, 3 * K, 3) * 0.07
    meniscus = 0.70 + 0.30 * np.clip(sd / 1.6, 0, 1)
    enamel = c[None, None] * (np.clip(0.86 + 0.34 * (li - 1), 0.55, 1.2) * mott * meniscus)[..., None]
    if hot:
        core = np.clip(sd / 2.6, 0, 1) * 0.78
        pale = c + (255 - c) * 0.66
        enamel = mix(enamel, pale[None, None] * mott[..., None], core)
    enamel += (sp * (200 if hot else 150))[..., None]

    lip = np.array([16, 10, 7.0])
    rgb = mix(mix(np.broadcast_to(lip, (N, N, 3)), rim, cover(sd, -RW, K)), enamel, cover(sd, 0, K))
    im = rgba(rgb, cover(sd, -(RW + OL), K) * 255)
    if hot:
        im = glow_under(im, sd + RW + OL, c, 2.0, 0.55)
    im = im.resize((n, n), Image.LANCZOS)
    return G.shadow(im, (1, 1), 1.0, 0.6)


def drips(rng, solid_mask, k, count, lo, hi, bottom_limit):
    """Runs hanging off the lowest points of a mask: a tapering polygon and a bulb, hi-res L image."""
    H, W = solid_mask.shape
    rows = np.where(solid_mask.any(0), H - 1 - np.argmax(solid_mask[::-1], 0), -1)
    win = int(4 * k)
    cand = [x for x in range(win, W - win)
            if rows[x] > H * 0.5 and rows[x] == rows[x - win:x + win + 1].max()]
    picks = []
    for x in rng.permutation(cand):
        if all(abs(x - p) > 9 * k for p in picks):
            picks.append(int(x))
        if len(picks) == count:
            break
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for x in picks:
        y = rows[x]
        ln = min((lo + (hi - lo) * rng.random()) * k, bottom_limit - y - 1.5 * k)
        if ln < 1.2 * k:
            continue
        w = (0.55 + 0.3 * rng.random()) * k
        d.polygon([(x - w * 1.5, y - k), (x - w * 0.55, y + ln), (x + w * 0.55, y + ln), (x + w * 1.5, y - k)], fill=255)
        b = w * 0.95
        d.ellipse([x - b, y + ln - b * 1.2, x + b, y + ln + b * 1.0], fill=255)
    return np.asarray(im).astype(float) / 255


def bloom_icon(fa, name, cp, fill, hot):
    """The glyph as wet tissue of the element's colour, veined, in a rim of clotted blood that runs."""
    rng = seed("bloom", name, "hot" if hot else "")
    K, n = fa.SS, fa.SIZE
    N = n * K
    sd = signed(fa.glyph_mask(cp), K)
    OL = 3.0
    c = np.array(fill, float)

    meat = C.meat(N, N)
    fib = meat.mean(-1)
    fib = np.clip(fib / max(1e-3, fib[sd > 0].mean()), 0.45, 1.7)

    glyph = cover(sd, 0, K)
    # The rim sags: thicker where its edge faces down.
    gy, gx = np.gradient(sd)
    down = np.clip(-gy / np.maximum(np.hypot(gx, gy), 1e-6), 0, 1) ** 1.5
    rim = OL + 1.1 * down
    outer = cover(sd + rim - OL, -OL, K)
    run = drips(rng, sd + rim - OL > -OL, K, 3, 2.0, 5.0, N - 1.5 * K)

    plump = np.sqrt(np.clip(sd / 2.4, 0, 1))
    bead = G.blur(np.maximum(outer, run) * 255, 1.1 * K) / 255
    hgt = plump * 1.8 * K + (fib - 1) * 0.35 * K * glyph + bead * 1.6 * K * (1 - glyph)
    li, sp = G.light(hgt, 1.0, 0.30)

    vein = np.exp(-(G.noise(N, N, 9 * K, 3) / 0.035) ** 2) * glyph
    lum = (0.50 + 0.50 * fib) * np.clip(li, 0.45, 1.35)
    tissue = c[None, None] * lum[..., None]
    tissue = mix(tissue, c[None, None] * 0.28 + np.array([40, 0, 4.0]), vein * 0.55)
    if hot:
        core = np.clip(sd / 2.2, 0, 1) * 0.7
        pale = c + (255 - c) * 0.62
        tissue = mix(tissue, pale[None, None] * np.clip(li, 0.7, 1.3)[..., None], core)
    tissue += (sp * (230 if hot else 170))[..., None] * np.array([1.0, 0.86, 0.84])

    gore = np.array([165, 12, 8.0]) if hot else np.array([70, 4, 3.0])
    blood = gore[None, None] * np.clip(li, 0.4, 1.5)[..., None] \
        + (sp * 150)[..., None] * np.array([1.0, 0.72, 0.68])
    blood = mix(blood, np.array([22, 1, 1.0]), np.clip(-sd - rim + 1.2, 0, 1) * (run < 0.5) * 0.6)

    rgb = mix(blood, tissue, glyph)
    alpha = np.maximum(outer, run)
    im = rgba(rgb, alpha * 255)
    if hot:
        im = glow_under(im, sd + rim, c, 2.0, 0.5)
    im = im.resize((n, n), Image.LANCZOS)
    return G.shadow(im, (1, 1), 1.0, 0.55)


# GHOST palette (pda_classes/shell/ghost.txt).
GH_GROUND = np.array([0x02, 0x06, 0x0d], float)
GH_GLASS = np.array([0x03, 0x0a, 0x14], float)
GH_CHASSIS = np.array([0x0a, 0x1c, 0x30], float)
GH_EDGE = np.array([0x2a, 0x8c, 0xff], float)
GH_RULE = np.array([0x1f, 0x6f, 0xc0], float)
GH_DIVIDER = np.array([0x15, 0x44, 0x6f], float)
GH_ACCENT = np.array([0x32, 0xc8, 0xff], float)
GH_CYAN = np.array([0x5c, 0xe0, 0xff], float)
GH_PALE = np.array([0xc8, 0xf4, 0xff], float)
GH_INK = np.array([0xe8, 0xfb, 0xff], float)
GH_AMBER = np.array([0xff, 0xc8, 0x4a], float)
GH_FILL = 0.82          # panelFill


def scan(h, w, period=3, keep=0.55):
    """Alpha multiplier of faint scanlines: every period-th row dimmed to keep."""
    rows = np.where(np.arange(h) % period == period - 1, keep, 1.0)
    return np.broadcast_to(rows[:, None], (h, w))


def ghost_icon(fa, name, cp, fill, hot):
    """A hologram of the glyph: a bright contour of its colour over a translucent scanlined fill, a navy lip
    and a glow outside. Hot: a white core, a stronger glow, amber lock ticks at the corners."""
    K, n = fa.SS, fa.SIZE
    N = n * K
    sd = signed(fa.glyph_mask(cp), K)
    c = np.array(fill, float)
    LW = 2.3
    line_c = c + (255 - c) * (0.72 if hot else 0.30)

    # Lower layers, which the scanlines cut: lip, glow, fill.
    beyond = np.maximum(0.0, -sd)
    lip_a = cover(sd, -2.6, K) * 0.62
    glow_a = np.exp(-beyond / (3.2 if hot else 2.1)) * (0.95 if hot else 0.6) * (sd < 0.5)
    inner = sd - LW
    fres = np.exp(-np.maximum(inner, 0) / 2.2)
    body = cover(sd, 0, K)
    fill_a = body * ((0.66 if hot else 0.50) + 0.28 * fres)
    fill_c = np.broadcast_to(mix(GH_GLASS, c, np.full((N, N), 0.7 if hot else 0.62)), (N, N, 3)).copy()
    if hot:
        core = np.clip((inner - 0.6) / 3.0, 0, 1)
        fill_c = mix(fill_c, mix(c + (255 - c) * 0.7, GH_INK, np.full((N, N), 0.5)), core)
        fill_a = np.maximum(fill_a, core * 0.95)

    lower = rgba(np.broadcast_to(GH_GROUND, (N, N, 3)), lip_a * 255)
    lower.alpha_composite(rgba(np.broadcast_to(c, (N, N, 3)), glow_a * 255))
    lower.alpha_composite(rgba(fill_c, fill_a * 255))
    lower = lower.resize((n, n), Image.LANCZOS)
    la = np.asarray(lower).astype(float)
    la[..., 3] *= scan(n, n)
    lower = Image.fromarray(np.clip(np.round(la), 0, 255).astype(np.uint8), "RGBA")

    # The contour, crisp over everything, with a faint second contour inside it.
    ring = cover(sd, -0.4, K) * (1 - cover(sd, LW - 0.4, K))
    echo = cover(sd, 3.9, K) * (1 - cover(sd, 4.7, K)) * (0.55 if hot else 0.45)
    top = rgba(np.broadcast_to(line_c, (N, N, 3)), np.maximum(ring, echo) * 255)
    top = top.resize((n, n), Image.LANCZOS)
    lower.alpha_composite(top)
    if not hot:
        return lower

    # Hot: amber lock ticks at the corners.
    q = n // 2
    arm, wd = 8, 2
    corner = np.zeros((q, q), bool)
    corner[1:1 + wd, 1:1 + arm] = True
    corner[1:1 + arm, 1:1 + wd] = True
    on = np.block([[corner, corner[:, ::-1]], [corner[::-1], corner[::-1, ::-1]]])
    t = rgba(np.broadcast_to(GH_AMBER, (n, n, 3)), on * 240.0)
    lower.alpha_composite(t)
    return lower


def phosphor_icon(fa, name, cp, fill, hot):
    """The glyph lit on the green screen: a soft beam fill with faint scanlines and a brighter rim, a bloom
    and a halation leaking round it, the honeycomb and grain over all. The display is monochrome, so every
    element is the same green and reads by its glyph. Hot: the beam burns toward white, the halation
    doubles, and a soft block cursor glows in the bottom-right corner."""
    K, n = fa.SS, fa.SIZE
    sd = signed(fa.glyph_mask(cp), K)
    rng = PH.seeded("icon/%s/%s" % (name, hot))
    N = n * K
    body = cover(sd, 0, K)
    rim = cover(sd, -0.3, K) * (1 - cover(sd, 1.8, K))
    lit = body * (0.62 if hot else 0.46) + rim * 0.5
    yy = np.arange(N)[:, None] / K
    lit = lit * (1 - 0.22 * (0.5 + 0.5 * np.cos(2 * np.pi * yy / 3.0)))
    small = lambda a: np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
                                 .resize((n, n), Image.LANCZOS)).astype(float) / 255
    lit = small(lit)
    if hot:
        q = np.zeros((n, n))
        q[n - 13:n - 3, n - 10:n - 3] = 0.9
        lit = np.maximum(lit, PH.blur(q, 0.6))
    glow = PH.blur(lit, 1.2) * 0.6 + PH.blur(lit, 3.5) * (0.75 if hot else 0.4)
    mesh = PH.honeycomb(n, n, 2.4, 3)
    k = (1 - 0.22 * mesh) * PH.grain(rng, n, n, 0.05)
    rgb = PH.GLOW[None, None] * np.clip(glow, 0, 1)[..., None] + PH.BEAM[None, None] * lit[..., None]
    burn = np.clip(lit - (0.4 if hot else 0.75), 0, 1) / (0.6 if hot else 0.25)
    rgb = (rgb + (PH.CORE - PH.BEAM)[None, None] * burn[..., None] * 0.8) * k[..., None]
    # A dark lip under the light keeps the icon legible over a bright wall.
    lip = np.clip(small(cover(sd, -2.6, K)) * 0.55, 0, 1)
    a = np.maximum(np.maximum(lip, np.clip(glow * 1.3, 0, 0.9)), np.clip(lit * 1.6, 0, 1))
    rgb = np.where((lit + glow < 0.02)[..., None], PH.GLASS[None, None], rgb)
    return rgba(rgb, a * 255)


def phosphor_hit():
    """Four diagonal arms of soft beam spots round a clear centre, the spot nearest the centre burning
    brightest, a bloom and a dark lip. Drawn in the top-left quadrant and mirrored, so the centre is exact."""
    q = HIT // 2
    spots = np.zeros((q, q))
    for i, d in enumerate(range(q - 7, 1, -3)):
        spots[d, d] = 1.6 if i == 0 else 1.0
    full = np.block([[spots, spots[:, ::-1]], [spots[::-1], spots[::-1, ::-1]]])
    lit = np.clip(PH.blur(full, 0.75) * 7.0, 0, 1)
    glow = PH.blur(lit, 1.6) * 0.8
    lip = np.clip(PH.blur((lit > 0.15).astype(float), 1.0) * 1.6, 0, 0.75)
    rgb = PH.GLASS[None, None] * np.ones((HIT, HIT, 1))
    rgb = rgb + PH.GLOW[None, None] * np.clip(glow, 0, 1)[..., None] + PH.BEAM[None, None] * lit[..., None]
    rgb = rgb + (PH.CORE - PH.BEAM)[None, None] * np.clip(lit - 0.75, 0, 1)[..., None] * 3
    a = np.maximum(np.maximum(lip, np.clip(glow * 1.2, 0, 0.8)), lit)
    return rgba(rgb, a * 255)


def phosphor_plate(name, w, h, ins, s):
    """A CRT screen: a soft dark surround, rounded glass that darkens into its corners, a faint green glow
    leaking in from the glass's edge, and the honeycomb over the edges' light. The card adds a dim
    scanlined status line along its top with a block cursor at its left and two status blocks at its right;
    the strip a prompt chevron. The nine-slice keeps the centre one flat colour."""
    card = name == "cshcard"
    R, B = (18, 7) if card else (10, 4)     # glass corner radius, surround width
    e, dx, dy = edges(w, h, R)
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    rng = PH.seeded("plate/" + name)

    surround = np.clip(e / 2.0, 0, 1)
    glass = np.clip(e - B + 0.5, 0, 1)
    depth = np.clip((e - B) / (16.0 if card else 8.0), 0, 1)
    shade = 0.35 * (1 - glass) + (0.4 + 0.6 * depth) * glass
    rgb = PH.GLASS[None, None] * shade[..., None]
    rim = np.exp(-np.maximum(e - B, 0) / 2.5) * glass
    rgb = rgb + PH.GLOW[None, None] * (rim * 0.16)[..., None]
    a = surround * 235 * (1 - glass) + glass * 255 * (0.86 + 0.08 * (1 - depth))

    lights = np.zeros((h, w))
    if card:
        hy0, hy1 = B + 6, B + 17
        line = glass * ((yy >= hy0) & (yy < hy1)) * (e >= B + 4)
        lights = np.maximum(lights, line * (0.16 + 0.06 * np.cos(2 * np.pi * (yy - hy0) / 3.0)))
        lights = np.maximum(lights, ((yy >= hy1 + 1) & (yy < hy1 + 2) & (e >= B + 4)) * 0.3)
        lights = np.maximum(lights, ((xx >= B + 7) & (xx < B + 14) & (yy >= hy0 + 1) & (yy < hy1 - 1)) * 0.95)
        for x0 in (w - B - 23, w - B - 14):
            lights = np.maximum(lights, ((xx >= x0) & (xx < x0 + 6) & (yy >= hy0 + 4) & (yy < hy1 - 2)) * 0.45)
    else:
        for cx, cy in ((0, 0), (1, 1), (2, 2), (1, 3), (0, 4)):
            lights = np.maximum(lights, ((np.floor(xx) >= B + 4 + cx * 2) & (np.floor(xx) < B + 6 + cx * 2)
                                         & (np.floor(yy) >= B + 4 + cy * 2) & (np.floor(yy) < B + 6 + cy * 2)) * 0.95)
    lights = PH.blur(lights, 0.5)
    glow = PH.blur(lights, 1.5) * 0.6
    rgb = rgb + PH.GLOW[None, None] * glow[..., None] + PH.BEAM[None, None] * lights[..., None]
    mesh = PH.honeycomb(h, w, 2.4, 5)
    rgb = rgb * ((1 - 0.25 * mesh) * PH.grain(rng, h, w, 0.04))[..., None]
    a = np.maximum(a, np.clip((lights + glow) * 255, 0, 255))
    return nine_ready(rgba(rgb, a), INSETS[name], 0)


ICON_STYLE = {"hexen": hexen_icon, "bloom": bloom_icon, "ghost": ghost_icon, "phosphor": phosphor_icon}


def write_icons(game, fa):
    out = os.path.join(GFX, "cshicon", game)
    os.makedirs(out, exist_ok=True)
    made = []
    for name, cp, fill in fa.ELEMENTS:
        for hot in (False, True):
            im = ICON_STYLE[game](fa, name, cp, fill, hot)
            p = os.path.join(out, name + ("H" if hot else "") + ".png")
            im.save(p, optimize=True)
            made.append(p)
    print("%-6s icons      %d files in %s" % (game, len(made), out))
    return made


# Hitmarker

HIT = 40            # canvas; the default's arms are centred on it
HIT_K = 8


def arms_frame(k):
    """Per-pixel (along, across) coordinates of the four diagonal arms, final pixels, at supersample k."""
    N = HIT * k
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / k
    px, py = xx - HIT / 2, yy - HIT / 2
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        ux, uy = sx / math.sqrt(2), sy / math.sqrt(2)
        u = px * ux + py * uy
        v = px * -uy + py * ux
        yield sx, sy, u, v


def hexen_hit():
    """Four bone-silver daggers, points in, each cut as a V and crossed near its pommel."""
    seed("hexen", "HITMARKR")
    k = HIT_K
    N = HIT * k
    R0, R1, RC = 5.6, 21.0, 17.2
    hgt = np.full((N, N), -9.0)
    for sx, sy, u, v in arms_frame(k):
        s = np.clip((u - R0) / (R1 - R0), 0, 1)
        hw = (0.22 + 0.95 * s ** 0.8) * np.clip((R1 + 0.2 - u) / 1.8, 0, 1)
        blade = np.where((u > R0 - 0.3) & (u < R1 + 0.2), hw - abs(v), -9)
        bar = np.where(abs(v) < 2.9, 0.62 - abs(u - RC), -9)
        hgt = np.maximum(hgt, np.maximum(blade, bar))
    mask = np.clip(hgt * k + 0.5, 0, 1)
    li, sp = G.light(np.clip(hgt, 0, None) * k * 0.95, 1.0, 0.34)
    bone = np.array([206, 196, 170.0])
    grain = 1 + G.noise(N, N, 1.5 * k, 2) * 0.06
    rgb = bone[None, None] * (li * grain)[..., None] + (sp * 120)[..., None]
    lip = ndimage.grey_dilation(mask, footprint=disc(1.0 * k))
    body = rgba(mix(np.broadcast_to(np.array([18, 12, 8.0]), (N, N, 3)), rgb, mask), lip * 255)
    body = body.resize((HIT, HIT), Image.LANCZOS)
    return G.shadow(body, (1, 1), 0.8, 0.7)


def bloom_hit():
    """Four curved knife slashes of wet blood, points in, drops flung off their outer ends."""
    rng = seed("bloom", "HITMARKR")
    k = HIT_K
    N = HIT * k
    R0, R1 = 5.8, 21.5
    shape = np.zeros((N, N))
    hgt = np.zeros((N, N))
    for sx, sy, u, v in arms_frame(k):
        s = np.clip((u - R0) / (R1 - R0), 0, 1)
        bend = 1.9 * s ** 2
        hw = 2.1 * s ** 0.5 * (1 - s) ** 0.3
        d = hw - abs(v - bend)
        inside = (u > R0) & (u < R1)
        shape = np.maximum(shape, np.where(inside, np.clip(d * k + 0.5, 0, 1), 0))
        hgt = np.maximum(hgt, np.where(inside, np.clip(d, 0, None), 0))
    drops = Image.new("L", (N, N), 0)
    dd = ImageDraw.Draw(drops)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        for _ in range(3):
            r = R1 - 2.5 + rng.random() * 4.0
            side = 2.6 + rng.random() * 2.2
            ang = math.atan2(sy, sx) + (side / r) * (1 if rng.random() < 0.5 else -1)
            x, y = HIT / 2 + r * math.cos(ang), HIT / 2 + r * math.sin(ang)
            q = 0.45 + rng.random() * 0.45
            if 1.5 < x < HIT - 1.5 and 1.5 < y < HIT - 1.5:
                dd.ellipse([(x - q) * k, (y - q) * k, (x + q) * k, (y + q) * k], fill=255)
    dm = np.asarray(drops).astype(float) / 255
    shape = np.maximum(shape, dm)
    hgt = hgt + G.blur(dm * 255, 0.4 * k) / 255 * 0.5
    li, sp = G.light(hgt * k * 0.9, 1.0, 0.30)
    thick = np.clip(hgt / 1.2, 0, 1)
    gore = np.array([176, 14, 9.0]) * (1 - thick)[..., None] + np.array([104, 3, 4.0]) * thick[..., None]
    rgb = gore * np.clip(li, 0.4, 1.4)[..., None] + (sp * 210)[..., None] * np.array([1.0, 0.74, 0.7])
    lip = ndimage.grey_dilation(shape, footprint=disc(0.75 * k))
    body = rgba(mix(np.broadcast_to(np.array([24, 2, 2.0]), (N, N, 3)), rgb, shape), lip * 255)
    body = body.resize((HIT, HIT), Image.LANCZOS)
    return G.shadow(body, (1, 1), 0.8, 0.7)


def disc(r):
    ri = int(math.ceil(r))
    yy, xx = np.mgrid[-ri:ri + 1, -ri:ri + 1]
    return (xx * xx + yy * yy) <= r * r + 0.5


def ghost_hit():
    """Four cyan corner brackets round a clear centre and a tick on each axis, pixel-crisp, a navy lip and a
    faint glow. Drawn in the top-left quadrant and mirrored, so the canvas centre (20, 20) is exact."""
    q = HIT // 2
    line = np.zeros((q, q))                 # 1 = cyan line, 2 = pale highlight
    B, ARM, W = 9, 6, 2                     # bracket corner at (B, B) from the canvas corner
    line[B:B + W, B:B + ARM] = 1
    line[B:B + ARM, B:B + W] = 1
    line[B, B] = 2
    line[2:6, q - 1] = 1                    # axis ticks, two pixels wide once mirrored
    line[q - 1, 2:6] = 1
    line[2, q - 1] = 2
    line[q - 1, 2] = 2
    full = np.block([[line, line[:, ::-1]], [line[::-1], line[::-1, ::-1]]])
    on = full > 0
    lip = ndimage.binary_dilation(on, structure=np.ones((3, 3))) & ~on
    glow = ndimage.gaussian_filter(on.astype(float), 1.4) * ~on * ~lip
    rgb = np.zeros((HIT, HIT, 3))
    rgb[:] = GH_ACCENT
    rgb[lip] = GH_GROUND
    rgb[full == 1] = GH_CYAN
    rgb[full == 2] = GH_PALE
    a = np.where(on, 255.0, np.where(lip, 190.0, np.clip(glow * 260, 0, 90)))
    return rgba(rgb, a)


HIT_STYLE = {"hexen": hexen_hit, "bloom": bloom_hit, "ghost": ghost_hit, "phosphor": phosphor_hit}


def write_hit(game):
    out = os.path.join(GFX, "callouts", game)
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, "HITMARKR.png")
    HIT_STYLE[game]().save(p, optimize=True)
    print("%-6s hitmarker  %s" % (game, p))
    return p


# Plates

def edges(w, h, R=0.0):
    """Distance from the outer edge, rounded through radius R at the corners; and the per-axis distances."""
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    dx = np.minimum(xx, w - xx)
    dy = np.minimum(yy, h - yy)
    e = np.minimum(dx, dy)
    if R:
        cz = (dx < R) & (dy < R)
        e = np.where(cz, R - np.hypot(R - dx, R - dy), e)
    return e, dx, dy


def nine_ready(im, ins, blend, keep_centre=False):
    """Makes every edge uniform along the way it stretches and the centre one colour; corners ease into
    the edges over the last `blend` pixels before each inset. `keep_centre` leaves the centre as drawn, to be
    stretched with the plate: draw it to meet the edges' colour at the inset."""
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
    if keep_centre:
        out[t:h - b, l:w - r] = px[t:h - b, l:w - r]
    res = Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGBA")
    check_nine(res, ins, keep_centre)
    return res


def check_nine(im, ins, keep_centre=False):
    px = np.asarray(im).astype(int)
    h, w = px.shape[:2]
    l, t, r, b = ins
    mid = px[:, l:w - r]
    if keep_centre:
        mid = np.concatenate([mid[:t], mid[h - b:]])
    assert abs(mid - mid[:, :1]).max() <= 0, "top and bottom edges vary along their length"
    mid = px[t:h - b]
    if keep_centre:
        mid = np.concatenate([mid[:, :l], mid[:, w - r:]], axis=1)
    assert abs(mid - mid[:1]).max() <= 0, "side edges vary along their length"


RUNES = [
    # unit strokes on [-1, 1], drawn as incised lines
    [[(0, -1), (0, 1)], [(-0.75, -0.95), (0, -0.25), (0.75, -0.95)]],
    [[(-0.8, -0.8), (0.8, 0.8)], [(-0.8, 0.8), (0.8, -0.8)], [(-0.9, 0), (0.9, 0)]],
    [[(0, -1), (0.8, 0), (0, 1), (-0.8, 0), (0, -1)], [(0, -0.45), (0, 0.45)]],
    [[(-0.6, -1), (-0.6, 1)], [(-0.6, -0.9), (0.7, -0.2), (-0.6, 0.4)], [(0.1, 0.1), (0.8, 1)]],
]


def rune_mask(w, h, centres, rad, width, ss=4):
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    for (cx, cy), strokes in zip(centres, RUNES):
        for st in strokes:
            pts = [((cx + x * rad) * ss, (cy + y * rad) * ss) for x, y in st]
            d.line(pts, fill=255, width=max(1, int(width * ss)), joint="curve")
            for x, y in (pts[0], pts[-1]):
                q = width * ss / 2
                d.ellipse([x - q, y - q, x + q, y + q], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(float) / 255


def corner_centres(w, h, c):
    return [(c, c), (w - c, c), (c, h - c), (w - c, h - c)]


def ridge(e, a, b):
    """A half-round from a to b across the edge distance e, 0 to 1."""
    return np.sqrt(np.clip(1 - ((e - (a + b) / 2) / ((b - a) / 2)) ** 2, 0, 1))


def occlusion(hgt, r):
    """Darker in hollows: the height against its own blur."""
    return np.clip(1 + (hgt - ndimage.gaussian_filter(hgt, r)) * 0.32, 0.45, 1.15)


def crack(rng, w, h, x, y, ang, steps, step, width, ss=4):
    """A crack wandering from (x, y): an L image of its line."""
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    pts = [(x * ss, y * ss)]
    for _ in range(steps):
        ang += (rng.random() - 0.5) * 1.1
        x, y = x + step * math.cos(ang), y + step * math.sin(ang)
        pts.append((x * ss, y * ss))
    d.line(pts, fill=255, width=max(1, int(width * ss)), joint="curve")
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(float) / 255


def hexen_plate(name, w, h, ins, s):
    """Carved stone: a bead, a rolled moulding, a gilt fillet and a cove, then a step down to a near-black
    field; at each corner a rough block, cracked and chipped, with an iron boss ringed by rivets and cut
    with a rune on the card."""
    rng = seed("hexen", name)
    P = lambda v: v * s  # noqa: E731
    e, dx, dy = edges(w, h)
    F = P(29)

    hgt = ridge(e, P(1), P(4.2)) * P(1.3)
    hgt += ridge(e, P(5), P(14.5)) ** 0.7 * P(3.6)
    hgt += (np.clip((e - P(15)) * 2, 0, 1) * np.clip((P(17.2) - e) * 2, 0, 1)) * P(2.0)
    cove = np.clip((e - P(17.2)) / P(6.8), 0, 1)
    hgt += np.where((e > P(17.2)) & (e < P(24)), P(2.2) - np.sin(cove * math.pi) * P(1.5), 0)
    hgt += np.where((e >= P(24)) & (e < F), P(2.2) - np.clip((e - P(25.5)) / P(3.5), 0, 1) * P(4.8), 0)
    hgt += np.where(e >= F, -P(2.6), 0)
    gilt = np.clip((e - P(15.2)) * 2, 0, 1) * np.clip((P(17.0) - e) * 2, 0, 1)

    grain = G.noise(h, w, 3, 3) * 0.6 + G.noise(h, w, 12, 3) * 0.9 + G.noise(h, w, 40, 2) * 0.8
    hgt += grain * s * (e < F)

    # Corner blocks: rough-hewn, chamfered, a crack or two, the outer corner broken off.
    B = P(33)
    block = (dx < B) & (dy < B)
    rough = (G.noise(h, w, 3, 3) * 0.8 + G.noise(h, w, 10, 3) * 1.4) * s
    top = P(3.6) * np.clip((B - np.maximum(dx, dy)) / P(3.0), 0, 1) * np.clip(e / P(2.0), 0, 1) + rough
    cracks = np.zeros((h, w))
    for cx, cy in corner_centres(w, h, P(2)):
        a0 = math.atan2((h / 2 - cy), (w / 2 - cx)) + (rng.random() - 0.5) * 0.9
        cracks = np.maximum(cracks, crack(rng, w, h, cx, cy, a0, 6, P(4.5), max(0.8, P(1.1))))
    top -= cracks * P(2.4)
    cen = P(16.5)
    rb = np.hypot(dx - cen, dy - cen)
    RB = P(9.5)
    boss = (rb < RB + 0.5) & block
    hammer = G.noise(h, w, 2, 2) * 0.35 * s
    domeh = P(3.4) + P(2.4) * np.sqrt(np.clip(1 - (rb / RB) ** 2, 0, 1)) + hammer
    seat = np.exp(-((rb - P(10.6)) / P(0.9)) ** 2) * P(1.4)
    rivets = np.zeros((h, w))
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        q = np.hypot(dx - (cen + P(12.6) * math.cos(a)), dy - (cen + P(12.6) * math.sin(a)))
        rivets = np.maximum(rivets, np.sqrt(np.clip(1 - (q / P(1.7)) ** 2, 0, 1)))
    rivets *= block
    blockh = np.where(boss, domeh, np.where(rivets > 0, np.maximum(top - seat, P(3.2) + rivets * P(2.4)), top - seat))
    if s >= 0.75:
        rune = rune_mask(w, h, corner_centres(w, h, cen), P(5.6), 1.7) * boss
    else:
        rune = ((np.minimum(abs(dx - cen), abs(dy - cen)) < 0.6) & (rb < RB * 0.62)).astype(float) * boss
    blockh -= rune * P(1.2)
    hgt = np.where(block, blockh, hgt)

    li, sp = G.light(hgt, 1.0, 0.30)
    ao = occlusion(hgt, P(2.5))
    strata = np.clip(0.80 + G.noise(h, w, 22, 3) * 0.34, 0.5, 1.2)
    stone = np.array([66, 64, 57.0])
    rgb = stone[None, None] * (li * strata * ao)[..., None] + (sp * 18)[..., None]
    moss = np.clip(G.noise(h, w, 9, 3) * 2.2 - 0.6, 0, 1) * np.clip(1.4 - li, 0, 1)
    rgb = mix(rgb, np.array([34, 38, 26.0])[None, None] * li[..., None], moss * 0.5)
    blockstone = np.array([72, 69, 61.0])[None, None] * (li * ao * (0.86 + G.noise(h, w, 8, 3) * 0.18))[..., None] \
        + (sp * 22)[..., None]
    rgb = np.where(block[..., None], blockstone, rgb)
    rgb *= (1 - cracks * 0.9 * block)[..., None]
    iron = G.IRON[None, None] * 0.85 * (li * ao * (0.82 + G.noise(h, w, 5, 3) * 0.24))[..., None] + (sp * 85)[..., None]
    rgb = np.where((boss | (rivets > 0.05))[..., None], mix(rgb, iron, np.maximum(boss, np.clip(rivets * 3, 0, 1))), rgb)
    gold = G.GOLD[None, None] * np.clip(li, 0.5, 1.4)[..., None] + (sp * 110)[..., None]
    rgb = mix(rgb, gold * 0.95, rune * 0.95)
    worn = np.clip(0.55 + G.noise(h, w, 6, 3) * 0.7, 0, 1)
    rgb = mix(rgb, G.GOLD[None, None] * 0.62 * np.clip(li, 0.6, 1.35)[..., None] + (sp * 60)[..., None],
              gilt * (~block) * worn * 0.85)
    rgb *= np.clip(0.4 + e / P(2.4), 0, 1)[..., None]

    field = np.array([14, 12, 11.0])
    shade = 0.32 + 0.68 * np.clip((e - F) / P(10), 0, 1)
    fk = np.clip((e - F) * 2, 0, 1) * (~block)
    rgb = mix(rgb, field[None, None] * shade[..., None], fk)
    alpha = np.where(fk > 0.5, 240.0, 255.0)
    broken = (dx + dy) - (P(4.5) + G.noise(h, w, 2, 2) * P(2.0))
    alpha *= np.clip(broken + 0.5, 0, 1)
    im = rgba(rgb, alpha)
    return nine_ready(im, INSETS[name], P(6))


def bloom_plate(name, w, h, ins, s):
    """An old brass pipe round a rusted steel lip, a band of muscle with its sinew, a gutter of blood, a
    dried-blood field; at the corners the pipe bends through couplings and the meat has swollen over
    it, rotting, a bone through it, blood thrown about."""
    rng = seed("bloom", name)
    P = lambda v: v * s  # noqa: E731
    e, dx, dy = edges(w, h, P(15))
    FLD = P(35.5)

    lipk = np.clip((P(3.5) - e) * 1.5, 0, 1)
    lip_h = P(1.4) * np.clip(e / P(1.2), 0, 1)
    pc, pr = P(9.5), P(6)
    pipe_k = np.clip((pr - abs(e - pc)) * 1.5, 0, 1)
    pipe_h = ridge(e, pc - pr, pc + pr) * pr * 0.95

    coup = np.zeros((h, w))
    bolt = np.zeros((h, w))
    for along, across in ((dx, dy), (dy, dx)):
        on = (abs(along - P(29)) < P(3)) & (abs(across - pc) < pr + P(1.4)) & (across < P(20))
        coup = np.maximum(coup, on * np.sqrt(np.clip(1 - ((across - pc) / (pr + P(1.4))) ** 2, 0, 1)))
        bolt = np.maximum(bolt, np.clip(1 - np.hypot(along - P(29), across - pc) / P(1.6), 0, 1))
    pipe_h = np.maximum(pipe_h, coup * (pr + P(1.4)) * 0.95) + bolt * P(1.2)
    pipe_k = np.maximum(pipe_k, (coup > 0) * 1.0)

    # Muscle: fibres along the band, a pale sinew on its outer side.
    m0, m1 = P(17.5), P(31)
    meat_k = np.clip((e - m0) * 1.2, 0, 1) * np.clip((m1 - e) * 1.2, 0, 1)
    fib_n = G.noise(h, w, 2, 2)
    fibre = np.sin(e / P(0.8) * math.pi + fib_n * 3.0) * 0.5 + 0.5
    # Three bundles with dark crevices between.
    b1, b2 = m0 + (m1 - m0) / 3, m0 + 2 * (m1 - m0) / 3
    bundles = ridge(e, m0, b1) ** 0.7 * P(2.6) + ridge(e, b1, b2) ** 0.7 * P(3.2) + ridge(e, b2, m1) ** 0.7 * P(2.3)
    crevice = np.exp(-((e - b1) / P(0.7)) ** 2) + np.exp(-((e - b2) / P(0.7)) ** 2)
    meat_h = bundles + fibre * P(0.35) + G.noise(h, w, 6, 3) * P(0.6)
    sinew = np.exp(-((e - P(19.4)) / P(0.9)) ** 2)
    meat_tex = C.meat(h, w)

    # Overgrowth at the corners.
    cz = (dx < P(34)) & (dy < P(34))
    wob = G.noise(h, w, 5, 2)
    lr = np.hypot(dx - P(19), dy - P(19)) / P(14.5 + 3.5 * wob)
    lump = np.clip(1 - lr, 0, 1) * cz
    over_k = np.clip(lump * 3 - 0.15, 0, 1)
    meat_h = np.where(over_k > 0, np.maximum(meat_h * (1 - over_k), lump ** 0.5 * P(7.5) + G.noise(h, w, 3, 3) * P(0.9)),
                      meat_h)
    meat_k = np.maximum(meat_k, over_k)

    # A splinter of bone through the swelling.
    bone = np.zeros((h, w))
    if s >= 0.75:
        for qx, qy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            if rng.random() < 0.5:
                continue
            ax, ay = (dx - P(20)), (dy - P(20))
            a = math.radians(30 + 30 * rng.random())
            u = ax * math.cos(a) + ay * math.sin(a)
            v = -ax * math.sin(a) + ay * math.cos(a)
            sel = ((np.arange(w)[None, :] < w / 2) == (qx > 0)) & ((np.arange(h)[:, None] < h / 2) == (qy > 0))
            bone = np.maximum(bone, sel * np.sqrt(np.clip(1 - (u / P(9)) ** 2 - (v / P(1.8)) ** 2, 0, 1)))
    meat_h = np.maximum(meat_h, bone * P(8.5))

    gut_k = np.clip((e - P(30.5)) * 1.2, 0, 1) * np.clip((FLD - e) * 1.2, 0, 1)
    gut_h = -P(1.6) + ridge(e, P(30.5), FLD) * P(0.6)

    hgt = lip_h * lipk + pipe_h * pipe_k * (1 - meat_k) + meat_h * meat_k + gut_h * gut_k \
        - P(1.2) * (1 - lipk) * (1 - pipe_k) * (1 - meat_k) * (1 - gut_k) * (e < FLD)
    hgt += G.noise(h, w, 3, 3) * 0.25 * s
    li, sp = G.light(hgt, 1.0, 0.28)
    ao = occlusion(hgt, P(2.5))

    steel = C.steel(h, w) * 0.85 * np.clip(li * ao, 0.4, 1.5)[..., None]
    steel = mix(steel, np.array([78, 36, 18.0])[None, None] * np.clip(li, 0.5, 1.3)[..., None],
                np.clip(G.noise(h, w, 8, 3) * 2 - 0.2, 0, 1) * 0.7)
    grime = np.clip(0.72 + C.streaks(h, w, 9, 30) * 0.35, 0.4, 1.1)
    brass = np.array([108, 86, 56.0])
    rustk = np.clip(G.noise(h, w, 14, 4) * 1.8 - 0.25, 0, 1)
    pipe = brass[None, None] * (li * grime * ao)[..., None] + (sp * 70)[..., None] * np.array([1.0, 0.92, 0.8])
    pipe = mix(pipe, np.array([70, 36, 20.0])[None, None] * np.clip(li, 0.4, 1.3)[..., None], rustk * 0.75)
    pipe = mix(pipe, np.array([150, 140, 120.0])[None, None] * np.clip(li, 0.4, 1.4)[..., None], bolt)

    lo, hi_ = np.array([44, 7, 6.0]), np.array([116, 36, 26.0])
    tone = np.clip(0.2 + 0.6 * fibre * (0.7 + 0.5 * G.noise(h, w, 8, 3)) + G.noise(h, w, 30, 3) * 0.25, 0, 1)
    tone *= 1 - np.clip(crevice, 0, 1) * 0.8
    muscle = (lo[None, None] * (1 - tone)[..., None] + hi_[None, None] * tone[..., None])
    muscle = mix(muscle, meat_tex * 1.1, over_k * 0.85)
    muscle = mix(muscle, np.array([150, 124, 96.0])[None, None], sinew * 0.6 * (1 - over_k))
    meat = muscle * np.clip(li * ao, 0.35, 1.4)[..., None] + (sp * 55)[..., None] * np.array([1.0, 0.86, 0.8])
    rot = np.clip(G.noise(h, w, 6, 3) * 2.8 - 0.7, 0, 1) * over_k
    meat = mix(meat, np.array([38, 34, 14.0])[None, None] * np.clip(li, 0.5, 1.3)[..., None], rot * 0.85)
    bonec = C.BONE[None, None] * 1.15 * np.clip(li, 0.4, 1.5)[..., None] + (sp * 60)[..., None]
    meat = mix(meat, bonec, np.clip(bone * 4, 0, 1))
    gutter = np.array([44, 2, 2.0])[None, None] * np.clip(li, 0.5, 1.4)[..., None] \
        + (sp * 70)[..., None] * np.array([1.0, 0.72, 0.68])
    dark = np.array([8, 3, 3.0])

    rgb = np.broadcast_to(dark, (h, w, 3)).copy()
    rgb = mix(rgb, steel, lipk)
    rgb = mix(rgb, pipe, pipe_k)
    rgb = mix(rgb, meat, meat_k)
    rgb = mix(rgb, gutter, gut_k)

    # Blood thrown about the corners, and runs off the swelling.
    sp_m = Image.new("L", (w * 4, h * 4), 0)
    sd_ = ImageDraw.Draw(sp_m)
    for cx, cy in corner_centres(w, h, P(18)):
        for _ in range(int(16 * s) + 4):
            a = rng.random() * 2 * math.pi
            r = P(6) + rng.random() ** 1.5 * P(15)
            q = (0.4 + rng.random() ** 2 * 1.8) * max(0.6, s)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            sd_.ellipse([(x - q) * 4, (y - q) * 4, (x + q) * 4, (y + q) * 4], fill=255)
        if cy < h / 2 and s >= 0.75:
            for _ in range(2):
                x = cx + (rng.random() - 0.5) * P(12)
                ln = P(8) + rng.random() * P(8)
                q = P(0.9) + rng.random() * P(0.6)
                y0 = cy + P(4)
                sd_.polygon([((x - q * 1.6) * 4, y0 * 4), ((x - q * 0.6) * 4, (y0 + ln) * 4),
                             ((x + q * 0.6) * 4, (y0 + ln) * 4), ((x + q * 1.6) * 4, y0 * 4)], fill=255)
                sd_.ellipse([(x - q) * 4, (y0 + ln - q) * 4, (x + q) * 4, (y0 + ln + q * 1.2) * 4], fill=255)
    spat = np.asarray(sp_m.resize((w, h), Image.LANCZOS)).astype(float) / 255 * cz
    rgb = mix(rgb, np.array([96, 5, 4.0])[None, None] * np.clip(li, 0.6, 1.3)[..., None] + (sp * 60)[..., None],
              spat * 0.92)

    field = np.array([18, 5, 4.0])
    shade = 0.38 + 0.62 * np.clip((e - FLD) / P(4.5), 0, 1)
    fk = np.clip((e - FLD) * 2, 0, 1) * (1 - np.maximum(meat_k, spat) * cz)
    rgb = mix(rgb, field[None, None] * shade[..., None], fk)
    rgb *= np.clip(0.5 + e / P(2.5), 0, 1)[..., None]
    alpha = np.where(fk > 0.5, 242.0, 255.0)
    rr = np.hypot(np.maximum(0, P(2.5) - dx), np.maximum(0, P(2.5) - dy))
    alpha *= np.clip(P(2.5) - rr + 0.5, 0, 1)
    im = rgba(rgb, alpha)
    return nine_ready(im, INSETS[name], P(6))


def hatched_tab(rgb, a, y0, rows, x0, width, lean):
    """A leaning bar hatched like the PDA GHOST gauge: rails round it, pale and mid stripes over the dark."""
    AG = load("pda_make_artghost", PDA_GHOST)
    rail = np.array(AG.BLUE, float)
    dark, mid, pale = (np.array(v, float) for v in ((0x06, 0x50, 0xa0), (0x10, 0x90, 0xf4), (0xb4, 0xe6, 0xff)))
    for i in range(rows):
        y = y0 + i
        s = round(i * lean / (rows - 1))
        l, r = x0 + s, x0 + width - 1 + s
        a[y, l:r + 1] = 255
        if i in (0, rows - 1):
            rgb[y, l:r + 1] = np.array(AG.CYAN, float) if i == 0 else rail
            continue
        rgb[y, l:r + 1] = dark
        for x in range(l + 2, r - 1):
            f = i / (rows - 1)
            if f < 0.45:
                rgb[y, x] = pale if (x + y) % 4 < 2 else mid
            elif f < 0.7:
                rgb[y, x] = mid if (x + y) % 4 < 2 else dark
        for x in (l, l + 1, r - 1, r):
            rgb[y, x] = rail


def ghost_plate(name, w, h, ins, s):
    """Navy glass in a thin blue frame, the top-left and bottom-right corners cut and lit cyan, after the PDA's
    GHOST panel9. The card adds a chassis band, a scanlined header with a hatched tab and an amber cursor, and
    ticks at the corners; the strip adds a lit left rail, a small tab and cursor."""
    card = name == "cshcard"
    yy, xx = np.mgrid[0:h, 0:w]
    dx = np.minimum(xx, w - 1 - xx)
    dy = np.minimum(yy, h - 1 - yy)
    notched = (xx < w / 2) == (yy < h / 2)
    cut, lit = (12, 16) if card else (6, 9)
    e = np.minimum(dx, dy)
    ec = np.where(notched, np.minimum(e, dx + dy - cut), e)
    G0 = 7 if card else 5                   # glass starts here
    rgb = np.zeros((h, w, 3))
    a = np.zeros((h, w))

    def put(m, col, alpha):
        rgb[m] = col
        a[m] = alpha

    glass = ec >= G0
    k = np.exp(-np.maximum(ec - G0, 0) / 4.0) * 0.18
    rgb[glass] = mix(GH_GLASS, GH_EDGE, k)[glass]
    a[glass] = (255 * (GH_FILL + 0.04 + 0.06 * np.exp(-np.maximum(ec - G0, 0) / 3.0)))[glass]
    put(ec == 0, GH_EDGE, 64)
    put((ec >= 1) & (ec <= 2), GH_EDGE, 255)
    put(ec == 3, GH_GROUND, 235)
    if card:
        put((ec >= 4) & (ec <= 5), GH_CHASSIS, 240)
        put(ec == 6, GH_DIVIDER, 255)
    else:
        put(ec == 4, GH_DIVIDER, 255)
        put((xx >= 1) & (xx <= 2) & (ec >= 1), GH_CYAN, 255)            # lit left rail

    litz = notched & (np.maximum(dx, dy) < cut + lit)
    put(litz & (ec == 0), GH_CYAN, 110)
    put(litz & (ec == 1), GH_CYAN, 255)
    put(litz & (ec == 2), GH_ACCENT, 255)
    put(notched & (ec == 1) & (dx + dy - cut == 1) & (np.minimum(dx, dy) >= 2), GH_PALE, 255)

    if card:
        # Ticks: an L in the square corners, a short diagonal inside each cut.
        o, arm = G0 + 4, 7
        sq = ~notched & (((dx == o) & (dy >= o) & (dy < o + arm)) | ((dy == o) & (dx >= o) & (dx < o + arm)))
        dg = notched & (dx + dy == cut + G0 + 9) & (np.minimum(dx, dy) >= G0 + 4)
        put(sq | dg, GH_ACCENT, 220)
        # Ruled ends down both sides of the bottom corners, as on the GHOST face frame.
        ruled = (dy >= 12) & (dy <= 34) & (dy % 2 == 0) & (dx >= 4) & (dx <= 8) & (yy > h / 2) & (ec >= 3)
        put(ruled, GH_RULE, 255)
        # A line of readout dashes beside the bottom-left tick.
        for row, segs, col in ((o, ((21, 24), (26, 27), (29, 34), (36, 37)), GH_RULE),
                               (o + 2, ((21, 28), (30, 31)), GH_DIVIDER)):
            for x0, x1 in segs:
                put((yy == h - 1 - row) & (xx >= x0) & (xx <= x1), col, 255)

        # Header: scanlined chassis under the top edge, ruled off.
        hy0, hy1 = 9, 28
        hd = (yy >= hy0) & (yy <= hy1) & (ec >= G0 + 1)
        rows = np.where(yy % 2 == 1, 1.0, 0.0)
        put(hd, GH_CHASSIS, 240)
        rgb[hd] = mix(mix(GH_CHASSIS, GH_EDGE, np.full((h, w), 0.10)), GH_GROUND, rows * 0.6)[hd]
        put((yy == hy1 + 1) & (ec >= G0 + 1), GH_RULE, 255)
        put((yy == hy1 + 2) & (ec >= G0 + 1), GH_GROUND, 236)
        hatched_tab(rgb, a, 11, 16, 12, 24, 4)
        # Cursor and status lights in the top-right corner.
        put((xx >= w - 17) & (xx <= w - 13) & (yy >= 12) & (yy <= 25), GH_AMBER, 255)
        put((xx >= w - 26) & (xx <= w - 22) & (yy >= 21) & (yy <= 25), GH_ACCENT, 255)
        put((xx >= w - 34) & (xx <= w - 30) & (yy >= 21) & (yy <= 25), GH_RULE, 255)
    else:
        hatched_tab(rgb, a, 4, 7, 7, 11, 2)
        put((xx >= w - 10) & (xx <= w - 8) & (yy >= 4) & (yy <= 10), GH_AMBER, 255)

    im = rgba(rgb, a)
    return nine_ready(im, INSETS[name], 0)


PLATE_STYLE = {"hexen": hexen_plate, "bloom": bloom_plate, "ghost": ghost_plate, "phosphor": phosphor_plate}


def write_plates(game):
    out = os.path.join(GFX, "panels", game)
    os.makedirs(out, exist_ok=True)
    made = []
    for name, (w, h) in PLATES.items():
        ins = INSETS[name]
        im = PLATE_STYLE[game](name, w, h, ins, ins[0] / 40.0)
        p = os.path.join(out, name + ".png")
        im.save(p, optimize=True)
        made.append(p)
        print("%-6s plate      %s %dx%d insets l,t,r,b = %d,%d,%d,%d" % ((game, p, w, h) + ins))
    return made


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
    """A dim game-like wall and floor to judge the art against."""
    seed(game, "scene", str(w), str(h))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    if game == "bloom":
        rgb = C.steel(h, w) * 0.75
        rgb = mix(rgb, C.meat(h, w) * 0.7, np.clip(G.noise(h, w, 90, 4) * 2.4 - 0.7, 0, 1))
    elif game in ("ghost", "phosphor"):
        pw, ph = 96, 64
        jx, jy = xx % pw, yy % ph
        joint = np.minimum.reduce([jx, pw - jx, jy, ph - jy])
        hgt = np.clip(joint / 1.5, 0, 1) * 1.5 + G.noise(h, w, 4, 3) * 0.3 + G.noise(h, w, 30, 3) * 0.6
        li, _ = G.light(hgt, 1.0, 0.4)
        rgb = np.array([62, 68, 76.0])[None, None] * (li * (0.85 + G.noise(h, w, 50, 3) * 0.2))[..., None]
    else:
        bw, bh = 64, 32
        jx = (xx + (np.floor(yy / bh) % 2) * bw / 2) % bw
        jy = yy % bh
        joint = np.minimum.reduce([jx, bw - jx, jy, bh - jy])
        hgt = np.clip(joint / 2, 0, 1) * 2 + G.noise(h, w, 6, 4) * 0.8 + G.noise(h, w, 40, 3)
        li, _ = G.light(hgt, 1.0, 0.4)
        rgb = np.array([74, 78, 66.0])[None, None] * (li * (0.85 + G.noise(h, w, 50, 3) * 0.2))[..., None]
    floor = np.clip((yy / h - 0.62) / 0.38, 0, 1)
    rgb = rgb * (1 - floor * 0.55)[..., None]
    lamp = np.exp(-(((xx - w * 0.3) / (w * 0.5)) ** 2 + ((yy - h * 0.3) / (h * 0.6)) ** 2))
    rgb = rgb * (0.55 + 0.6 * lamp)[..., None]
    return rgba(rgb, np.full((h, w), 255.0))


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
    """DTA_ColorOverlay at full alpha: every pixel takes the colour, alpha kept (the kill-shot tint)."""
    a = im.getchannel("A")
    out = Image.new("RGBA", im.size, col + (255,))
    out.putalpha(a)
    return out


def sheet(game, path, fa):
    W = 1500
    out = Image.new("RGBA", (W, 2200), (34, 34, 36, 255))
    d = ImageDraw.Draw(out)
    y = 8
    label(d, (12, y), "%s  element icons: 1x over a scene and over grey, then 2x, then pip sizes 36 and 24 px; default set on the right" % game.upper(), 16)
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
    ap.add_argument("--set", required=True, help="hexen, bloom, ghost, phosphor, a renderer under --root's "
                    "tools/themes/, or all")
    ap.add_argument("--sheet", help="directory for lookart_sheet_<set>.png")
    ap.add_argument("--root", metavar="DIR", help="mod tree to write into (default: the arcade); a theme module such as ../arcade_themes")
    a = ap.parse_args()
    if a.root:
        global GFX
        GFX = os.path.normpath(os.path.join(a.root, "graphics"))
    fa = pda_icons()
    for game in TP.sets(a.root, a.set):
        P = TP.load(a.root, game)
        if P:
            G = sys.modules[__name__]
            ICON_STYLE[game] = lambda fa, name, cp, fill, hot, P=P: P.icon(G, fa, name, cp, fill, hot)
            HIT_STYLE[game] = lambda P=P: P.hit(G)
            PLATE_STYLE[game] = lambda name, w, h, ins, s, P=P: P.plate(G, name, w, h, ins, s)
        write_icons(game, fa)
        write_hit(game)
        write_plates(game)
        if a.sheet:
            sheet(game, os.path.join(a.sheet, "lookart_sheet_%s.png" % game), fa)


if __name__ == "__main__":
    main()
