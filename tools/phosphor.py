"""The PHOSPHOR theme's shared parts: a 7 by 9 character set in the manner of an old IBM monochrome display,
the palette of its green phosphor, and the lo-fi CRT renderer make_callouts.py, make_comic.py, make_font.py
and make_themeart.py draw with.

A lit dot is a soft beam spot, wider than it is tall, so neighbours in a row melt into one stroke and the
rows show faint scanlines. Light leaks: a tight bloom round every stroke, a wide halation across the
glass, and a smear to the right where the phosphor trails the beam. The glass sits behind a honeycomb
anti-glare mesh, darkens towards its edges and carries grain. Words have no frame: the screen fades out at
its edges.

Every word is one colour: the display is monochrome. Emphasis is intensity, as on the IBM displays: HIGH
words burn whiter with a wider halation, DIM words are low intensity. The glyphs are original to this mod.
"""
import zlib

import numpy as np
from PIL import Image
from scipy import ndimage

CANVAS = 200
BAND_W = 186

# Palette: P39 green phosphor on dark glass.
BEAM = np.array([92, 255, 110], float)       # a lit stroke
CORE = np.array([206, 255, 196], float)      # where the beam saturates
GLOW = np.array([40, 220, 80], float)        # bloom and halation
DIM = np.array([40, 150, 64], float)         # low intensity
GLASS = np.array([4, 16, 9], float)          # the screen, unlit
MESH = np.array([1, 6, 3], float)            # the honeycomb's walls

# Glyphs: 9 cap rows and a 10th for the comma's tail; '#' is a lit dot.
GLYPHS = {
    "A": ["..###..", ".#...#.", "#.....#", "#.....#", "#######", "#.....#", "#.....#", "#.....#", "#.....#"],
    "B": ["######.", ".#....#", ".#....#", ".#....#", ".#####.", ".#....#", ".#....#", ".#....#", "######."],
    "C": ["..####.", ".#....#", "#......", "#......", "#......", "#......", "#......", ".#....#", "..####."],
    "D": ["#####..", ".#...#.", ".#....#", ".#....#", ".#....#", ".#....#", ".#....#", ".#...#.", "#####.."],
    "E": ["#######", ".#....#", ".#.....", ".#..#..", ".####..", ".#..#..", ".#.....", ".#....#", "#######"],
    "F": ["#######", ".#....#", ".#.....", ".#..#..", ".####..", ".#..#..", ".#.....", ".#.....", "###...."],
    "G": ["..####.", ".#....#", "#......", "#......", "#......", "#...###", "#.....#", ".#....#", "..#####"],
    "H": ["#.....#", "#.....#", "#.....#", "#.....#", "#######", "#.....#", "#.....#", "#.....#", "#.....#"],
    "I": [".#####.", "...#...", "...#...", "...#...", "...#...", "...#...", "...#...", "...#...", ".#####."],
    "J": ["...####", "....#..", "....#..", "....#..", "....#..", "....#..", "#...#..", "#...#..", ".###..."],
    "K": ["###..##", ".#...#.", ".#..#..", ".#.#...", ".##....", ".#.#...", ".#..#..", ".#...#.", "###..##"],
    "L": ["####...", ".#.....", ".#.....", ".#.....", ".#.....", ".#.....", ".#....#", ".#....#", "#######"],
    "M": ["#.....#", "##...##", "#.#.#.#", "#..#..#", "#.....#", "#.....#", "#.....#", "#.....#", "#.....#"],
    "N": ["#.....#", "##....#", "##....#", "#.#...#", "#..#..#", "#...#.#", "#....##", "#....##", "#.....#"],
    "O": ["..###..", ".#...#.", "#.....#", "#.....#", "#.....#", "#.....#", "#.....#", ".#...#.", "..###.."],
    "P": ["######.", ".#....#", ".#....#", ".#....#", ".#####.", ".#.....", ".#.....", ".#.....", "###...."],
    "Q": ["..###..", ".#...#.", "#.....#", "#.....#", "#.....#", "#...#.#", "#....#.", ".#...#.", "..###.#"],
    "R": ["######.", ".#....#", ".#....#", ".#....#", ".#####.", ".#..#..", ".#...#.", ".#....#", "###...#"],
    "S": [".#####.", "#.....#", "#......", ".#.....", "..###..", ".....#.", "......#", "#.....#", ".#####."],
    "T": ["#######", "#..#..#", "...#...", "...#...", "...#...", "...#...", "...#...", "...#...", "..###.."],
    "U": ["#.....#", "#.....#", "#.....#", "#.....#", "#.....#", "#.....#", "#.....#", ".#...#.", "..###.."],
    "V": ["#.....#", "#.....#", "#.....#", "#.....#", "#.....#", ".#...#.", ".#...#.", "..#.#..", "...#..."],
    "W": ["#.....#", "#.....#", "#.....#", "#.....#", "#..#..#", "#..#..#", "#.#.#.#", "##...##", "#.....#"],
    "X": ["#.....#", "#.....#", ".#...#.", "..#.#..", "...#...", "..#.#..", ".#...#.", "#.....#", "#.....#"],
    "Y": ["#.....#", "#.....#", ".#...#.", "..#.#..", "...#...", "...#...", "...#...", "...#...", "..###.."],
    "Z": ["#######", "#....#.", "....#..", "...#...", "..#....", ".#.....", "#......", "#.....#", "#######"],
    # The zero is slashed, so it never reads as O.
    "0": ["..###..", ".#...#.", "#....##", "#...#.#", "#..#..#", "#.#...#", "##....#", ".#...#.", "..###.."],
    "1": ["...#...", "..##...", ".#.#...", "...#...", "...#...", "...#...", "...#...", "...#...", ".#####."],
    "2": [".#####.", "#.....#", "......#", ".....#.", "...##..", "..#....", ".#.....", "#.....#", "#######"],
    "3": [".#####.", "#.....#", "......#", "......#", "..####.", "......#", "......#", "#.....#", ".#####."],
    "4": ["....##.", "...#.#.", "..#..#.", ".#...#.", "#....#.", "#######", ".....#.", ".....#.", "....###"],
    "5": ["#######", "#......", "#......", "######.", "......#", "......#", "......#", "#.....#", ".#####."],
    "6": ["..###..", ".#.....", "#......", "#......", "######.", "#.....#", "#.....#", "#.....#", ".#####."],
    "7": ["#######", "#.....#", "......#", ".....#.", "....#..", "...#...", "...#...", "...#...", "...#..."],
    "8": [".#####.", "#.....#", "#.....#", "#.....#", ".#####.", "#.....#", "#.....#", "#.....#", ".#####."],
    "9": [".#####.", "#.....#", "#.....#", "#.....#", ".######", "......#", "......#", ".....#.", ".####.."],
    "+": [".......", ".......", "...#...", "...#...", "#######", "...#...", "...#...", ".......", "......."],
    "-": [".......", ".......", ".......", ".......", "#######", ".......", ".......", ".......", "......."],
    "!": ["...#...", "..###..", "..###..", "..###..", "...#...", "...#...", ".......", "...#...", "...#..."],
    "%": [".......", "##....#", "##...#.", "....#..", "...#...", "..#....", ".#...##", "#....##", "......."],
    ".": [".......", ".......", ".......", ".......", ".......", ".......", ".......", "..##...", "..##..."],
    ",": [".......", ".......", ".......", ".......", ".......", ".......", ".......", "..##...", "..##...",
          "..#...."],
    ":": [".......", ".......", "..##...", "..##...", ".......", ".......", "..##...", "..##...", "......."],
    "/": ["......#", ".....#.", ".....#.", "....#..", "...#...", "..#....", ".#.....", ".#.....", "#......"],
    "'": ["..##...", "..##...", "...#...", "..#....", ".......", ".......", ".......", ".......", "......."],
    "?": [".#####.", "#.....#", "......#", ".....#.", "....#..", "...#...", "...#...", ".......", "...#..."],
    # The block cursor CSH_Theme.Decode types behind.
    "_": ["#######"] * 9,
    " ": ["......."] * 9,
}
COLS, CAP, ROWS = 7, 9, 10   # dots across, cap rows, rows with the comma's tail


def matrix(ch):
    """The character as a bool array, ROWS by COLS."""
    if ch not in GLYPHS:
        raise SystemExit("the phosphor face has no %r" % ch)
    rows = GLYPHS[ch] + ["." * COLS] * (ROWS - len(GLYPHS[ch]))
    return np.array([[c == "#" for c in r] for r in rows], bool)


def line(text, rows=CAP):
    """One line of text: each character seven dots and one blank dot column, monospaced."""
    parts = []
    for i, ch in enumerate(text):
        if i:
            parts.append(np.zeros((ROWS, 1), bool))
        parts.append(matrix(ch))
    return np.hstack(parts)[:rows]


# The beam

SPOT_X, SPOT_Y = 0.50, 0.36   # the spot's spread, as fractions of the dot pitch
GAIN = 2.2                    # how hard the beam saturates
SCAN = 0.16                   # depth of the scanlines inside a stroke


def beam(dots, kx, ky, H, W, ox=0.0, oy=0.0):
    """The stroke brightness 0-1 on an H by W grid: each lit dot a gaussian spot centred on its cell,
    kx by ky pixels, the grid's top left at (ox, oy); two scanlines a dot row."""
    imp = np.zeros((H, W))
    for r, c in zip(*np.nonzero(dots)):
        y = oy + (r + 0.5) * ky
        x = ox + (c + 0.5) * kx
        yi, xi = int(y), int(x)
        if 0 <= yi < H and 0 <= xi < W:
            imp[yi, xi] += 1.0
    sx, sy = SPOT_X * kx, SPOT_Y * ky
    # A spot's peak, so that one dot alone reaches the same brightness at any size.
    peak = 1.0 / (2 * np.pi * sx * sy)
    field = ndimage.gaussian_filter(imp, (sy, sx), mode="constant") / peak
    lit = 1 - np.exp(-GAIN * field)
    yy = np.arange(H)[:, None]
    scan = 1 - SCAN * (0.5 + 0.5 * np.cos(2 * np.pi * (yy - oy) / (ky / 2)))
    return np.clip(lit, 0, 1) * scan


def honeycomb(H, W, cell, seed=0):
    """The anti-glare mesh: 0 at the centre of each hexagonal cell, 1 on its walls."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    xx = xx + seed * 1.7
    a = cell
    h = a * np.sqrt(3) / 2
    best = np.full((H, W), np.inf)
    # The two interleaved rectangular lattices of hexagon centres.
    for ox, oy in ((0.0, 0.0), (a * 1.5, h)):
        cx = np.round((xx - ox) / (3 * a)) * 3 * a + ox
        cy = np.round((yy - oy) / (2 * h)) * 2 * h + oy
        best = np.minimum(best, np.hypot(xx - cx, yy - cy))
    return np.clip((best / h - 0.72) / 0.28, 0, 1)


def grain(rng, H, W, amount):
    return 1 + (rng.random((H, W)) - 0.5) * 2 * amount


def blur(a, r):
    return ndimage.gaussian_filter(a, r, mode="constant") if r > 0 else a


def rgba(rgb, alpha):
    a = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)])
    return Image.fromarray(np.round(a).astype(np.uint8), "RGBA")


def seeded(name):
    """A generator fixed by the art's name, so a rerun writes the same pixels."""
    return np.random.default_rng(zlib.crc32(("phosphor/%s" % name).encode()))


# Words

# How a callout and a comic word are built, in final pixels.
#   pad     glass round the letters, (x, y), before the field fades; feather: the fade's width
#   aspect  a dot is at least this many times as tall as wide, tall at most this; lines: most lines a word
#           may break into
#   mesh    honeycomb cell size; bloom/halo: radius and strength of the tight and the wide glow
CALLOUT = dict(pad=(9, 5), feather=5, aspect=1.15, tall=1.9, lines=2, mesh=2.6, bloom=(1.2, 0.5), halo=(4.5, 0.6))
COMIC = dict(pad=(10, 7), feather=7, aspect=1.1, tall=1.6, lines=2, mesh=3.2, bloom=(1.6, 0.5), halo=(6.0, 0.6))
LEAD = 1.5      # blank dot rows between two lines
MIN_KX = 1.5    # narrowest dot, in final pixels
WR = 3          # work resolution, pixels per final pixel


def splits(text, most):
    """The word on one line, and broken in two at each space or after each hyphen."""
    out = [[text]]
    if most > 1:
        for i, c in enumerate(text):
            if 0 < i < len(text) - 1 and c == " ":
                out.append([text[:i], text[i + 1:]])
            elif 0 < i < len(text) - 1 and c == "-":
                out.append([text[:i + 1], text[i + 1:]])
    return out


def fit(text, spec, band_h):
    """The best layout as (lines, kx, ky): the one whose dots are largest against a slightly tall dot."""
    px, py = spec["pad"]
    room_w = BAND_W - 2 * px
    room_h = band_h - 2 * py
    best = None
    for lines in splits(text, spec["lines"]):
        cols = max(len(t) * (COLS + 1) - 1 for t in lines)
        rows = len(lines) * CAP + (len(lines) - 1) * LEAD
        ky = room_h / rows
        kx = min(room_w / cols, ky / spec["aspect"])
        ky = min(ky, kx * spec["tall"])
        if kx < MIN_KX:
            continue
        score = (min(kx * 1.15, ky), ky)
        if not best or score > best[0]:
            best = (score, lines, kx, ky)
    if not best:
        raise SystemExit("%r fits no phosphor scale" % text)
    return best[1:]


def render_word(name, text, band_h, spec, tone="normal"):
    """The word lit on a patch of CRT glass: soft beams with faint scanlines, a bloom and a halation that
    leak across the glass, a trail to the right, a honeycomb mesh, grain, and a field that darkens and fades
    at its edges. tone "high" overdrives the beam; "dim" is low intensity."""
    lines, kx, ky = fit(text, spec, band_h)
    rng = seeded(name)
    px, py = spec["pad"]
    cols = max(len(t) * (COLS + 1) - 1 for t in lines)
    w, h = cols * kx, (len(lines) * CAP + (len(lines) - 1) * LEAD) * ky
    W, H = int(np.ceil(w + 2 * px)), int(np.ceil(h + 2 * py))
    HW, WW = H * WR, W * WR

    # The letters' beam at work resolution.
    lit = np.zeros((HW, WW))
    for li, t in enumerate(lines):
        m = line(t)
        ox = (px + (cols - m.shape[1]) * kx / 2) * WR
        oy = (py + li * (CAP + LEAD) * ky) * WR
        lit = np.maximum(lit, beam(m, kx * WR, ky * WR, HW, WW, ox, oy))

    # The field: a rounded patch of glass that fades out over `feather`, darker towards its edges.
    yy, xx = (np.mgrid[0:HW, 0:WW] + 0.5) / WR
    f = spec["feather"]
    edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy))
    rad = min(H, W) * 0.35
    cdx = np.maximum(0, rad - np.minimum(xx, W - xx))
    cdy = np.maximum(0, rad - np.minimum(yy, H - yy))
    edge = np.where((cdx > 0) & (cdy > 0), rad - np.hypot(cdx, cdy), edge)
    field = np.clip(edge / f, 0, 1) ** 1.5
    vignette = 0.55 + 0.45 * np.clip(edge / (min(H, W) * 0.5), 0, 1)

    mesh = honeycomb(HW, WW, spec["mesh"] * WR, zlib.crc32(name.encode()) % 7)
    mesh_k = 1 - 0.24 * mesh
    noise = grain(rng, HW, WW, 0.06)

    k = 0.55 if tone == "dim" else 1.0
    burn = 1.6 if tone == "high" else 1.0
    trail = ndimage.gaussian_filter1d(np.roll(lit, int(1.5 * WR), 1), 2.5 * WR, axis=1) * 0.22
    bloom = blur(lit, spec["bloom"][0] * WR) * spec["bloom"][1]
    halo = blur(lit, spec["halo"][0] * WR) * spec["halo"][1]
    glow = (bloom + halo * burn + trail) * k
    stroke = lit * k
    base = (DIM if tone == "dim" else BEAM)[None, None]
    rgb = GLASS[None, None] * vignette[..., None]
    rgb = rgb + GLOW[None, None] * np.clip(glow, 0, 1)[..., None]
    rgb = rgb + base * stroke[..., None]
    if tone != "dim":
        hot = 0.45 if tone == "high" else 0.7
        rgb = rgb + (CORE - BEAM)[None, None] * (np.clip(lit - hot, 0, 1) / (1 - hot) * 0.8)[..., None]
    rgb = rgb * (mesh_k * noise)[..., None] + MESH[None, None] * (mesh * 0.3)[..., None]
    # Glass under the letters, and the glow leaking past the glass's edge.
    alpha = np.maximum(field * 0.88, np.clip(glow * 2.0, 0, 0.9))
    alpha = np.maximum(alpha, np.clip(stroke, 0, 1))

    im = rgba(rgb, alpha * 255).resize((W, H), Image.LANCZOS)
    crop = im.crop(im.getbbox())
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    canvas.paste(crop, ((CANVAS - crop.width) // 2, 100 - crop.height // 2), crop)
    return canvas
