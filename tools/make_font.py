"""Generate the arcade's HUD fonts into graphics/cshfont/ and fontdefs.txt.

Run (cwd anywhere but E:/tmp):
  python tools/make_font.py                    CSHARCADE: graphics/cshfont/CSHF*.png and its fontdefs.txt section
  python tools/make_font.py --set hexen        CSHHEXEN: graphics/cshfont/hexen/CSHX*.png and its section
  python tools/make_font.py --set bloom        CSHBLOOM: graphics/cshfont/bloom/CSHB*.png and its section
  python tools/make_font.py --set ghost        CSHGHOST: graphics/cshfont/ghost/CSHG*.png and its section
  python tools/make_font.py --set phosphor     CSHPHOS: graphics/cshfont/phosphor/CSHP*.png and its section
  python tools/make_font.py --set all          CSHHEXEN, CSHBLOOM, CSHGHOST and CSHPHOS
  python tools/make_font.py --sheet E:/tmp     font_sheet_<set>.png for every font from the glyphs on disk;
                                               with --set, after writing that set

A run rewrites only its own fontdefs.txt sections, in the order CSHARCADE, CSHHEXEN, CSHBLOOM, CSHGHOST, CSHPHOS; every
other section stays byte for byte. CSH_Theme.Hud (csh_classes/theme.txt) picks the font by theme.

| Font      | Lumps | Face                                   | Glyphs                                          |
| CSHARCADE | CSHF  | Impact (C:/Windows/Fonts/impact.ttf),  | solid white; drawn by pda/tools/make_font.py    |
|           |       | sheared                                | render(), which this script only reads          |
| CSHHEXEN  | CSHX  | Texturina (SIL OFL 1.1) at Grimoire's  | stone cut in light relief, lit from the upper   |
|           |       | GRIMTEXT weight 680, display optical   | left, with grain and shallow pits               |
|           |       | size 72, lining figures, thickened     |                                                 |
| CSHBLOOM  | CSHB  | Voltaire (SIL OFL 1.1), thickened;     | wet and worn: chipped edge, lit edge, glints,   |
|           |       | tabular figures, whose 1 has a flag    | streaks, darker to the foot; stems of RUNS drip |
|           |       | and a foot and never reads as I        | below the baseline; figures stay clean          |
| CSHGHOST  | CSHG  | the PDA GHOST theme's GHOHEAD square-  | LCD cells: each design pixel a 4 px bevelled    |
|           |       | pen capitals and figures (GHOTEXT's    | cell and a dark 1 px gap, outside corners       |
|           |       | 5 by 7 letters where GHOHEAD has none) | rounded, strokes lit on their upper edge, the   |
|           |       | at 5 px a design pixel; dotted 0,      | whole fading toward the baseline                |
|           |       | curled S, tabular figures              |                                                 |
| CSHPHOS   | CSHP  | tools/phosphor.py's 7 by 9 capitals in | an old IBM green-screen: soft beam spots that   |
|           |       | the manner of an IBM monochrome        | melt along a row, faint scanlines, a light      |
|           |       | display, monospaced (every glyph and   | honeycomb mesh and grain; alpha follows the     |
|           |       | the space one 43 px cell), slashed 0;  | beam, so edges are soft                         |
|           |       | "_" is a full-cell block cursor        |                                                 |

All five share 46 characters (SUFFIX), a 65 px band, the cap top on row 1 and the baseline under row 57, so
font.GetHeight() and the HUD's spacing hold in every theme. A game glyph is its ink plus 2 px a side with
KERNING 0, which leaves a 4 px gap for the ring; a GHOST glyph takes 3 px a side, so the gap between glyphs
stays wider than a cell; a CSHPHOS glyph is one 43 px cell, as is its space, and CSH_Theme.Decode types behind
its "_", a full-cell block. Glyphs carry no outline: CSH_TextDraw.Outlined (csh_classes/draw.txt) draws the ring
at runtime. A text colour maps glyph luminance onto its ramp; flat white lands every pixel on the ramp's top.
The game glyphs keep their luminance between 120 and 255 (GHOST's gaps go to about 110) and declare
MinLuminosity 0 and MaxLuminosity 255, so a ramp keeps its depth and the relief shows in every colour.

CSHHEXEN and CSHBLOOM need numpy, and read Texturina and Voltaire from PDA_THEMES_FONTS (default
E:/tmp/grim/fonts; fetch with pda_themes/tools/fetch_fonts.py). They import blur() and light() from
../pda_themes/tools, which this script only reads. CSHGHOST needs numpy and imports the PATHS and TEXT tables
from ../pda/tools/make_fontghost.py, which this script only reads; GHOST_PATHS and GHOST_DOTS hold its own
changes to them. Each glyph's grain is seeded by its lump name, so a rerun writes the same pixels.

The sheet draws SHEET_TEXT at the HUD's smallest, middle and largest sizes (0.5, 0.85 and 1.5 of 65 px), as
the engine draws it: each colour through its TEXTCOLO ramp, the 8-way CR_BLACK ring 2 units out, over a dark
noisy ground (navy for GHOST). The theme's own ramps (textcolo.txt) join at the smallest size, SHEET_INKS at
the two smaller ones, and the last row is the smallest figures at 3x.
"""
import argparse
import theme_plugin as TP
import importlib.util
import io
import os
import re
import string
import sys
import zlib

# The PDA's and pda_themes' tools are read, never written: no bytecode cache lands beside them.
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "graphics", "cshfont")
FONTDEFS = os.path.join(HERE, "..", "fontdefs.txt")
TEXTCOLO = os.path.join(HERE, "..", "textcolo.txt")
RENDERER = os.path.join(HERE, "..", "..", "pda", "tools", "make_font.py")
THEMES = os.path.normpath(os.path.join(HERE, "..", "..", "pda_themes", "tools"))

MARK = "// Generated by tools/make_font.py"
ORDER = ("CSHARCADE", "CSHHEXEN", "CSHBLOOM", "CSHGHOST", "CSHPHOS")


# fontdefs.txt

def sections():
    """fontdefs.txt as {font name: section text}, in file order; a section runs from one MARK to the next."""
    if not os.path.isfile(FONTDEFS):
        return {}
    text = open(FONTDEFS, encoding="utf-8").read()
    out = {}
    for i, chunk in enumerate(c for c in re.split(r"(?m)^(?=%s)" % re.escape(MARK), text) if c.strip()):
        m = re.search(r"(?m)^([A-Za-z]\w*)\s*$", chunk)
        out[m.group(1) if m else "#%d" % i] = chunk.rstrip("\n") + "\n"
    return out


def write_section(name, text):
    have = sections()
    have[name] = text
    names = [n for n in ORDER if n in have] + [n for n in have if n not in ORDER]
    with open(FONTDEFS, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(have[n] for n in names))


# CSHARCADE

def arcade():
    spec = importlib.util.spec_from_file_location("pda_make_font", RENDERER)
    face = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(face)

    lines = [MARK + " - do not edit by hand.",
             "//",
             "// Glyphs are solid white with no baked outline; the black ring is",
             "// applied at draw time so it stays pure black under any CR_ colour.",
             "",
             "CSHARCADE",
             "{"] + face.render("CSHF", OUT) + ["}"]

    write_section("CSHARCADE", "\n".join(lines) + "\n")
    print("CSHARCADE section written to %s" % os.path.normpath(FONTDEFS))


# Game sets

# char -> lump suffix, as pda/tools/make_font.py names CSHARCADE's; a lump is its 4-letter prefix plus this.
SUFFIX = {d: "N" + d for d in string.digits}
SUFFIX.update({c: "L" + c for c in string.ascii_uppercase})
SUFFIX.update({"+": "PLUS", "-": "MINS", "!": "BANG", "%": "PCT", ".": "DOT", ",": "COMA", ":": "COLN",
               "/": "SLSH", "'": "APOS", "?": "QUES"})

TALL = 65             # glyph height, as CSHARCADE's
TOP = 1               # cap top row
BASE = 58             # first row under the baseline
WR = 4                # work resolution, pixels per final pixel


def _themes():
    """numpy and the pda_themes helpers, imported on first use so CSHARCADE needs Pillow alone."""
    if THEMES not in sys.path:
        sys.path.insert(0, THEMES)
    try:
        import numpy as np
        from make_grimoire import FONTS, blur, light
    except ImportError as e:
        raise SystemExit("game sets need numpy and %s (%s)" % (THEMES, e))
    return np, FONTS, blur, light


def noise(np, rng, h, w, cell, octaves=3, gain=0.55, stretch=1.0):
    """Value noise in -1..1 on the glyph's own generator; `stretch` draws it out vertically."""
    from PIL import Image
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for _ in range(octaves):
        gh, gw = max(2, int(h / (cell * stretch)) + 2), max(2, int(w / cell) + 2)
        g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8))
        out += (np.asarray(g.resize((w, h), Image.BICUBIC)).astype(float) / 127.5 - 1) * amp
        tot += amp
        amp *= gain
        cell = max(1.5, cell / 2)
    return out / tot


def dilate(np, a, r):
    """The mask grown by a disc of radius r pixels; ink at one edge never wraps round to the other."""
    ri = int(np.ceil(r))
    a = np.pad(a, ri)
    out = a.copy()
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            if dx * dx + dy * dy <= r * r + 0.5:
                out = np.maximum(out, np.roll(np.roll(a, dy, 0), dx, 1))
    return out[ri:-ri, ri:-ri]


def load_font(FONTS, path, axes, glyphs):
    """The face with `glyphs` (char -> glyph name) in its cmap, at a size whose H is the cap height."""
    from PIL import ImageFont

    src = os.path.join(FONTS, path)
    data = open(src, "rb").read()
    if glyphs:
        from fontTools.ttLib import TTFont
        f = TTFont(io.BytesIO(data))
        order = set(f.getGlyphOrder())
        for table in f["cmap"].tables:
            for ch, g in glyphs.items():
                if ord(ch) in table.cmap and g in order:
                    table.cmap[ord(ch)] = g
        buf = io.BytesIO()
        f.save(buf)
        data = buf.getvalue()

    def at(size):
        font = ImageFont.truetype(io.BytesIO(data), size)
        if axes:
            names = [a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
                     for a in font.get_variation_axes()]
            font.set_variation_by_axes([next((v for k, v in axes.items() if k in n), None) or a["default"]
                                        for n, a in zip(names, font.get_variation_axes())])
        return font

    probe = 400
    cap = -at(probe).getbbox("H", anchor="ls")[1]
    return at(int(round(probe * (BASE - TOP) * WR / cap)))


def glyph_mask(np, font, ch, grow, pad):
    """The character on the band at work resolution, cropped to its ink plus `pad` final pixels a side."""
    from PIL import Image, ImageDraw
    size = font.size
    im = Image.new("L", (size * 3, TALL * WR), 0)
    ImageDraw.Draw(im).text((size, BASE * WR), ch, font=font, fill=255, anchor="ls")
    a = np.asarray(im).astype(float)
    if grow:
        a = dilate(np, a, grow * WR)
    cols = np.where(a.max(0) > 0)[0]
    a = a[:, cols[0]:cols[-1] + 1]
    w = int(np.ceil(a.shape[1] / WR)) + 2 * pad
    out = np.zeros((TALL * WR, w * WR))
    x = (out.shape[1] - a.shape[1]) // 2
    out[:, x:x + a.shape[1]] = a
    return out


def band_y(np, h):
    """0 at the cap top, 1 on the baseline, per work row."""
    return ((np.arange(h)[:, None] / WR) - TOP) / (BASE - TOP)


def hexen_paint(T, rng, a, ch):
    """Stone cut in light relief: bevelled, lit from the upper left, grained and shallowly pitted,
    dimming a little to the foot."""
    np, _, blur, light = T
    h, w = a.shape
    y = np.clip(band_y(np, h), 0, 1)
    hgt = blur(a, 1.2 * WR) / 255 * 6 + noise(np, rng, h, w, 3 * WR) * 0.30
    li, sp = light(hgt, 1.0, 0.50)
    grain = 1 + noise(np, rng, h, w, 1.0 * WR) * 0.09
    pits = np.clip((noise(np, rng, h, w, 1.6 * WR, 2) - 0.42) * 4, 0, 1) * 0.16
    lum = 204 * li * grain * (1 - pits) * (1.05 - 0.13 * y) + 255 * sp * 0.55
    return np.clip(lum, 120, 255), a


# Letters that stand on a vertical stem; a run under a bar or a diagonal reads as an accent.
RUNS = set("BDEFHIKLMNPRT")
STEM = 12             # final rows a stem must fill above the baseline


def bloom_paint(T, rng, a, ch):
    """Wet and worn: chipped edges, a lit edge and glints, vertical streaks, darker to the foot. Some
    stems run a short way below the baseline; figures stay clean."""
    np, _, blur, light = T
    h, w = a.shape
    edge = blur(a, 0.8 * WR) / 255
    # Chips out of the edge only: the stroke's middle stays whole.
    chips = np.clip((noise(np, rng, h, w, 1.4 * WR, 2) - 0.30) * 3, 0, 1)
    a = a * (1 - chips * np.clip((0.72 - edge) * 3, 0, 1) * 0.9)

    if ch in RUNS:
        from PIL import Image, ImageDraw
        stem = a[(BASE - STEM) * WR:(BASE - 1) * WR].min(0) > 200
        im = Image.fromarray(a.astype(np.uint8))
        d = ImageDraw.Draw(im)
        xs = np.where(stem)[0]
        for r in (np.split(xs, np.where(np.diff(xs) > 1)[0] + 1) if len(xs) else []):
            if len(r) < 3 * WR or rng.random() < 0.45:
                continue
            cx = (r[0] + r[-1]) / 2 + (rng.random() - 0.5) * len(r) * 0.3
            ln = (2.0 + 2.5 * rng.random()) * WR
            wide = min(len(r) * 0.45, (1.0 + 0.6 * rng.random()) * WR)
            y0 = BASE * WR - 2
            d.polygon([(r[0], y0), (cx - wide / 2, y0 + ln), (cx + wide / 2, y0 + ln), (r[-1], y0)], fill=255)
            d.ellipse([cx - wide * 0.6, y0 + ln - wide * 0.7, cx + wide * 0.6, y0 + ln + wide * 0.7], fill=255)
        a = np.asarray(im).astype(float)

    y = band_y(np, h)
    li, sp = light(blur(a, 0.9 * WR) / 255 * 6 + noise(np, rng, h, w, 2 * WR, 2) * 0.3, 1.0, 0.52)
    streak = 1 + noise(np, rng, h, w, 1.2 * WR, 2, stretch=6) * 0.10
    worn = 1 + noise(np, rng, h, w, 1.6 * WR) * 0.08
    shade = 1.06 - 0.26 * np.clip(y, 0, 1)
    lum = 206 * shade * np.clip(li * worn * streak, 0.55, 1.25) + 255 * sp * 0.6
    # Below the baseline the run darkens.
    lum *= 1 - 0.30 * np.clip((y - 1.0) * 6, 0, 1)
    return np.clip(lum, 120, 255), a


FIGURES = "zero one two three four five six seven eight nine".split()

SETS = {
    # set: font, lump prefix, face, axes, glyphs, grow (final px), pad (final px), kerning, space, paint
    "hexen": ("CSHHEXEN", "CSHX", "Texturina.ttf", {"eight": 680, "ptical": 72},
              {str(i): n + ".lf" for i, n in enumerate(FIGURES)}, 0.45, 2, 0, 16, hexen_paint),
    "bloom": ("CSHBLOOM", "CSHB", "Voltaire-Regular.ttf", None,
              {str(i): n + ".tf" for i, n in enumerate(FIGURES)}, 0.55, 2, 0, 14, bloom_paint),
}


def game(name):
    from PIL import Image
    T = _themes()
    np, FONTS = T[0], T[1]
    font_name, prefix, path, axes, glyphs, grow, pad, kerning, space, paint = SETS[name]
    font = load_font(FONTS, path, axes, glyphs)

    out = os.path.join(OUT, name)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.upper().startswith(prefix):
            os.remove(os.path.join(out, f))

    body = []
    for ch, suffix in sorted(SUFFIX.items()):
        lump = prefix + suffix
        rng = np.random.default_rng(zlib.crc32(lump.encode()))
        a = glyph_mask(np, font, ch, grow, pad)
        lum, a = paint(T, rng, a, ch)
        a = np.clip(a, 0, 255)

        # Down to final pixels with the luminance weighted by coverage, so edges keep their face's light.
        size = (a.shape[1] // WR, TALL)
        A = np.asarray(Image.fromarray(a.astype(np.float32), "F").resize(size, Image.LANCZOS))
        LA = np.asarray(Image.fromarray((lum * a / 255).astype(np.float32), "F").resize(size, Image.LANCZOS))
        A = np.clip(A, 0, 255)
        L = np.where(A > 0.5, np.clip(LA * 255 / np.maximum(A, 0.5), 120, 255), 0)
        A = np.where(A < 1, 0, A)
        rgba = np.dstack([L, L, L, A]).round().astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, lump + ".png"), optimize=True)
        body.append("\t%s %s" % (ch, lump))

    lines = [MARK + " --set %s - do not edit by hand." % name,
             "//",
             "// Glyphs are white with lit relief and no baked outline; the black ring is",
             "// applied at draw time. Luminance runs 120-255 against a fixed 0-255 range,",
             "// so a CR_ colour keeps its ramp's depth.",
             "",
             font_name,
             "{"] + body + ["\tSPACEWIDTH %d" % space, "\tKERNING %d" % kerning,
                            "\tMinLuminosity 0", "\tMaxLuminosity 255", "}"]
    write_section(font_name, "\n".join(lines) + "\n")
    print("%s: %d glyphs -> %s; section written to %s" % (font_name, len(body), os.path.normpath(out),
                                                          os.path.normpath(FONTDEFS)))


# CSHGHOST

GHOST_TABLES = os.path.join(os.path.dirname(RENDERER), "make_fontghost.py")
CELL = 5              # final pixels per design pixel: a 4 px cell and the 1 px gap after it
# Final rows per design row, a 1 px gap between rows. Eleven cap rows fill rows 1-57; the top, middle and
# bottom rows take the 2 px that 11 x 5 leaves, so a bar is 10 px tall and a stem 9 px wide. Row 11 is the
# descender.
ROWS = (5, 4, 4, 4, 4, 5, 4, 4, 4, 4, 5, 4)
FIG_COLS = 8          # every figure's width in cells, so a counting score holds still
GHOST_PAD = 3         # final px a side: 6 px between glyphs against 1 px between cells
GHOST_SPACE = 18
# Changes to GHOHEAD's strokes: the comma ends one row under the baseline, inside the band; S's ends curl
# in, so its flat-ended 5 never matches it.
GHOST_PATHS = {",": [[(1, 8), (0, 10)]],
               "S": [[(6, 1), (5, 0), (1, 0), (0, 1), (0, 3), (1, 4), (5, 4), (6, 5), (6, 8), (5, 9), (1, 9),
                      (0, 8)]]}
# Cells added to a GHOHEAD glyph, (column, row): the zero's centre dot, which O lacks.
GHOST_DOTS = {"0": [(3, 4), (4, 4), (3, 5), (4, 5), (3, 6), (4, 6)]}

# A cell's luminance, as a fraction of white, before the top-to-foot fade.
CELL_TOP, CELL_LEFT, CELL_CORE, CELL_RIGHT, CELL_FOOT, CELL_CORNER = 1.0, 0.97, 0.93, 0.85, 0.78, 0.70
CELL_GAP = 0.54       # a gap between two lit cells: lit, dark, so the cell grid shows in every ramp
# A cell on a stroke's upper edge, its middle and its lower edge: each stroke stands in relief.
STROKE_TOP, STROKE_MID, STROKE_FOOT = 1.0, 0.95, 0.88
ROUND = 0.40          # alpha of a cell corner on the stroke's outside
FADE = 0.20           # luminance lost from the cap top to the baseline, as GHOHEAD's cyan deepens


def ghost_tables():
    """pda/tools/make_fontghost.py, which this script only reads; its make_font93 import resolves beside it."""
    tools = os.path.dirname(GHOST_TABLES)
    sys.path.insert(0, tools)
    try:
        spec = importlib.util.spec_from_file_location("pda_make_fontghost", GHOST_TABLES)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(tools)
    return mod


def ghost_cells(np, G, ch):
    """The character as a cell mask, len(ROWS) rows: GHOHEAD's square-pen strokes, or GHOTEXT's 5 by 7
    letter stretched to the cap height where GHOHEAD has no glyph."""
    paths = GHOST_PATHS.get(ch) or G.PATHS.get(ch)
    m = np.zeros((len(ROWS) + 2, 16), bool)
    if paths:
        for s in paths:
            for a, b in zip(s, s[1:]):
                G.line(m, a, b, 0)
    else:
        text = G.TEXT[ch].split("/")
        for r in range(len(ROWS) - 1):
            src = text[r * 7 // (len(ROWS) - 1)] if r * 7 // (len(ROWS) - 1) < len(text) else ""
            for c in range(8):
                m[r, c + 1] = c * 5 // 8 < len(src) and src[c * 5 // 8] == "#"
    m = m[:len(ROWS)]
    cols = np.where(m.any(0))[0]
    m = m[:, cols[0]:cols[-1] + 1]
    for c, r in GHOST_DOTS.get(ch, ()):
        m[r, c] = True
    if ch in string.digits and m.shape[1] < FIG_COLS:
        left = (FIG_COLS - m.shape[1]) // 2
        m = np.pad(m, ((0, 0), (left, FIG_COLS - m.shape[1] - left)))
    return m


def ghost_paint(np, rng, cells):
    """The cells as an LCD: each a bevelled 4 px cell lit at its top and left, shaded at its foot and right,
    joined to a lit neighbour by a dark gap; outside corners rounded; each stroke lit on its upper edge and
    the whole fading to the baseline."""
    H, W = cells.shape
    top = [TOP]
    for h in ROWS[:-1]:
        top.append(top[-1] + h + 1)
    w = 2 * GHOST_PAD + W * CELL - 1
    L, A = np.zeros((TALL, w)), np.zeros((TALL, w))

    def on(r, c):
        return 0 <= r < H and 0 <= c < W and bool(cells[r, c])

    cw = CELL - 1
    for r, c in zip(*np.nonzero(cells)):
        y0, h, x0 = top[r], ROWS[r], GHOST_PAD + c * CELL
        cell = np.full((h, cw), CELL_CORE)
        cell[:, 0], cell[:, -1] = CELL_LEFT, CELL_RIGHT
        cell[0, :], cell[-1, :] = CELL_TOP, CELL_FOOT
        alpha = np.ones((h, cw))
        for yy, xx, dy, dx in ((0, 0, -1, -1), (0, -1, -1, 1), (-1, 0, 1, -1), (-1, -1, 1, 1)):
            cell[yy, xx] = CELL_CORNER
            if not on(r + dy, c) and not on(r, c + dx):
                alpha[yy, xx] = ROUND
        cell *= (STROKE_TOP if not on(r - 1, c) else STROKE_FOOT if not on(r + 1, c) else STROKE_MID)
        cell *= 1 + (rng.random() - 0.5) * 0.05
        L[y0:y0 + h, x0:x0 + cw], A[y0:y0 + h, x0:x0 + cw] = cell, alpha
        if on(r, c + 1):
            L[y0:y0 + h, x0 + cw], A[y0:y0 + h, x0 + cw] = CELL_GAP, 1
        if on(r + 1, c):
            L[y0 + h, x0:x0 + cw], A[y0 + h, x0:x0 + cw] = CELL_GAP, 1
        if on(r, c + 1) + on(r + 1, c) + on(r + 1, c + 1) >= 2:
            L[y0 + h, x0 + cw], A[y0 + h, x0 + cw] = CELL_GAP, 1

    fade = 1 - FADE * np.clip((np.arange(TALL)[:, None] - TOP) / (BASE - TOP), 0, 1.1)
    L =np.where(A > 0, np.clip(255 * L * fade, 0, 255), 0)
    return L, A * 255


def ghost():
    import numpy as np
    from PIL import Image
    G = ghost_tables()
    font_name, prefix = "CSHGHOST", "CSHG"
    out = os.path.join(OUT, "ghost")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.upper().startswith(prefix):
            os.remove(os.path.join(out, f))

    body = []
    for ch, suffix in sorted(SUFFIX.items()):
        lump = prefix + suffix
        rng = np.random.default_rng(zlib.crc32(lump.encode()))
        L, A = ghost_paint(np, rng, ghost_cells(np, G, ch))
        rgba = np.dstack([L, L, L, A]).round().astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, lump + ".png"), optimize=True)
        body.append("\t%s %s" % (ch, lump))

    lines = [MARK + " --set ghost - do not edit by hand.",
             "//",
             "// Glyphs are white LCD cells with bevelled relief and dark gaps, and no baked",
             "// outline; the black ring is applied at draw time. Against a fixed 0-255",
             "// range a CR_ colour puts the gaps low on its ramp and the cells high.",
             "",
             font_name,
             "{"] + body + ["\tSPACEWIDTH %d" % GHOST_SPACE, "\tKERNING 0",
                            "\tMinLuminosity 0", "\tMaxLuminosity 255", "}"]
    write_section(font_name, "\n".join(lines) + "\n")
    print("%s: %d glyphs -> %s; section written to %s" % (font_name, len(body), os.path.normpath(out),
                                                          os.path.normpath(FONTDEFS)))


# CSHPHOS

PH_DOT_W = 5          # final px per dot column
PH_PAD = 4            # final px a side: 8 px between glyphs, under two dot columns
PH_CELL = 2 * PH_PAD + 7 * PH_DOT_W
PH_FLOOR = 0.47       # luminance of a stroke's faint edge: a ramp keeps its depth in every colour
PH_MESH = 2.4         # honeycomb cell, final px
PH_WR = 3             # work resolution


def phosphor_paint(np, rng, m, seed):
    """The 7 by 9 matrix as soft beam spots on the cap band, with faint scanlines, a light honeycomb and
    grain; alpha follows the beam, so the ring and the glyph's soft edge agree."""
    import phosphor as P
    from PIL import Image
    ky = (BASE - TOP) / P.CAP * PH_WR
    kx = PH_DOT_W * PH_WR
    H, W = TALL * PH_WR, PH_CELL * PH_WR
    lit = P.beam(m, kx, ky, H, W, PH_PAD * PH_WR, TOP * PH_WR)
    mesh = P.honeycomb(H, W, PH_MESH * PH_WR, seed % 7)
    L = (PH_FLOOR + (1 - PH_FLOOR) * lit) * (1 - 0.12 * mesh) * P.grain(rng, H, W, 0.03)
    A = np.clip(lit * 1.8, 0, 1)
    down = lambda a: np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
                                .resize((PH_CELL, TALL), Image.LANCZOS)).astype(float)
    La, Aa = down(L * A), down(A)
    L = np.where(Aa > 0, La / np.maximum(Aa, 1) * 255, 0)
    return np.clip(L, 0, 255), Aa


def phosphor_font():
    import numpy as np
    from PIL import Image
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import phosphor as P
    font_name, prefix = "CSHPHOS", "CSHP"
    out = os.path.join(OUT, "phosphor")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.upper().startswith(prefix):
            os.remove(os.path.join(out, f))

    chars = dict(SUFFIX, **{"_": "UNDR"})
    body = []
    for ch, suffix in sorted(chars.items()):
        lump = prefix + suffix
        seed = zlib.crc32(lump.encode())
        L, A = phosphor_paint(np, np.random.default_rng(seed), P.matrix(ch), seed)
        rgba = np.dstack([L, L, L, A]).round().astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, lump + ".png"), optimize=True)
        body.append("\t%s %s" % (ch, lump))

    lines = [MARK + " --set phosphor - do not edit by hand.",
             "//",
             "// Glyphs are white beam spots with faint scanlines and a honeycomb, monospaced,",
             "// and no baked outline; the black ring is applied at draw time. \"_\" is the block cursor.",
             "",
             font_name,
             "{"] + body + ["\tSPACEWIDTH %d" % PH_CELL, "\tKERNING 0",
                            "\tMinLuminosity 0", "\tMaxLuminosity 255", "}"]
    write_section(font_name, "\n".join(lines) + "\n")
    print("%s: %d glyphs -> %s; section written to %s" % (font_name, len(body), os.path.normpath(out),
                                                          os.path.normpath(FONTDEFS)))


def plugin_font(name, P):
    """A theme renderer's face: one glyph per character from P.glyph, named by P.FACE."""
    import numpy as np
    from PIL import Image
    font_name, prefix = P.FACE
    out = os.path.join(OUT, name)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.upper().startswith(prefix):
            os.remove(os.path.join(out, f))

    # A theme that types its text in (decode=type) sets CURSOR: CSH_Theme.Decode draws "_" as the cursor.
    chars = dict(SUFFIX, **{"_": "UNDR"}) if getattr(P, "CURSOR", False) else SUFFIX
    body = []
    for ch, suffix in sorted(chars.items()):
        lump = prefix + suffix
        L, A = P.glyph(sys.modules[__name__], ch)
        rgba = np.dstack([L, L, L, A]).round().astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, lump + ".png"), optimize=True)
        body.append("\t%s %s" % (ch, lump))

    lines = [MARK + " --set %s --root - do not edit by hand." % name, "", font_name, "{"] + body + [
        "\tSPACEWIDTH %d" % getattr(P, "SPACE", 30), "\tKERNING %d" % getattr(P, "KERNING", 0),
        "\tMinLuminosity 0", "\tMaxLuminosity 255", "}"]
    write_section(font_name, "\n".join(lines) + "\n")
    print("%s: %d glyphs -> %s; section written to %s" % (font_name, len(body), os.path.normpath(out),
                                                          os.path.normpath(FONTDEFS)))


# Legibility sheet

SHEET_TEXT = "0123456789 X12 X4 +450 SCORE 1284500 BEST SSS S A B C D F CHAIN LOST"
SIZES = (0.5, 0.85, 1.5)
SHEET_W = 1900
RING = 2              # CSH_TextDraw.Outlined's thickness, in glyph pixels

# Stock TEXTCOLO ramps (gzdoom.pk3 textcolors.txt): dark end, light end.
STOCK = {"CR_GOLD": ("#732B00", "#FFFF73"), "CR_RED": ("#3F0000", "#FF0000")}
BLACK = ("#131313", "#505050")
LOOK_INKS = {"hexen": ("CshHxGilt", "CshHxBlood"), "bloom": ("CshBlBile", "CshBlGore"),
             "phosphor": ("CshPhText", "CshPhHigh", "CshPhDim", "CshPhAlert")}
# A set's own sheet ramps (dark end, light end), drawn at the two smaller sizes.
SHEET_INKS = {"ghost": {"ice": ("#3E6C88", "#E8FBFF"), "cyan": ("#08304E", "#32C8FF"),
                        "amber": ("#5E3E0A", "#FFC84A")}}
SHEETS = (("arcade", "CSHARCADE"), ("hexen", "CSHHEXEN"), ("bloom", "CSHBLOOM"), ("ghost", "CSHGHOST"),
          ("phosphor", "CSHPHOS"))
# Ground per set: noise gain per channel and the floor under it; navy for GHOST's display, dark green glass
# for PHOSPHOR's.
GROUNDS = {"ghost": ((0.03, 0.06, 0.13), (0.10, 0.22, 0.45), (3, 8, 22)),
           "phosphor": ((0.02, 0.07, 0.03), (0.08, 0.25, 0.12), (2, 10, 5))}
BROWN = ((0.18, 0.12, 0.10), (1.0, 0.8, 0.7), (6, 6, 6))


def ramp(np, lo, hi):
    c0 = np.array([int(lo[i:i + 2], 16) for i in (1, 3, 5)], float)
    c1 = np.array([int(hi[i:i + 2], 16) for i in (1, 3, 5)], float)
    t = np.linspace(0, 1, 256)[:, None]
    return (c0 + (c1 - c0) * t).round().astype(np.uint8)


def look_ramps():
    """textcolo.txt's single-range ramps by name."""
    if not os.path.isfile(TEXTCOLO):
        return {}
    text = open(TEXTCOLO, encoding="utf-8").read()
    return {m.group(1): (m.group(2), m.group(3))
            for m in re.finditer(r"(?m)^(\w+)\s*\{\s*(#[0-9A-Fa-f]{6})\s+(#[0-9A-Fa-f]{6})", text)}


def read_font(np, font_name):
    """A fontdefs.txt font as the engine loads it: glyph RGBA arrays, space, kerning and luminance range."""
    from PIL import Image
    sec = sections().get(font_name)
    if not sec:
        return None
    files = {}
    for dp, _, fn in os.walk(OUT):
        for f in fn:
            files[os.path.splitext(f)[0].upper()] = os.path.join(dp, f)
    glyphs, space, kern, mn, mx = {}, 16, 0, -1, -1
    for line in sec.splitlines():
        p = line.split()
        if len(p) != 2 or line.startswith("//"):
            continue
        k, v = p
        if k.upper() == "SPACEWIDTH":
            space = int(v)
        elif k.upper() == "KERNING":
            kern = int(v)
        elif k.lower() == "minluminosity":
            mn = int(v)
        elif k.lower() == "maxluminosity":
            mx = int(v)
        elif len(k) == 1 and v.upper() in files:
            glyphs[k] = np.asarray(Image.open(files[v.upper()]).convert("RGBA")).copy()
    # font.cpp LoadTranslations: the range of every pixel with any alpha, widened by the declared one.
    lo, hi = 255, 0
    for g in glyphs.values():
        lum = lumin(np, g)[g[..., 3] > 0]
        lo, hi = min(lo, int(lum.min())), max(hi, int(lum.max()))
    if 0 <= mn < lo:
        lo = mn
    if mx > hi:
        hi = mx
    return glyphs, space, kern, lo, hi


def lumin(np, g):
    g = g.astype(int)
    return (g[..., 0] * 77 + g[..., 1] * 143 + g[..., 2] * 37) >> 8


def translate(np, g, table, lo, hi):
    """V_ApplyLuminosityTranslation: every pixel, transparent ones too, through the ramp."""
    if table is None:
        return g
    idx = np.clip((lumin(np, g) - lo) * 255 // (hi - lo + 1), 0, 255)
    out = g.copy()
    out[..., :3] = table[idx]
    return out


def draw_line(np, font, text, table):
    """The text at glyph scale with its ring, as CSH_TextDraw.Outlined draws it, as an RGBA image."""
    from PIL import Image
    glyphs, space, kern, lo, hi = font
    m = RING + 2
    x, placed = 0, []
    for c in text:
        if c == " ":
            x += space + kern
        elif c in glyphs:
            placed.append((x, glyphs[c]))
            x += glyphs[c].shape[1] + kern
    canvas = Image.new("RGBA", (x + 2 * m, TALL + 2 * m), (0, 0, 0, 0))
    black = ramp(np, *BLACK)
    for ox, oy in ((-1, 1), (1, 1), (1, -1), (0, -1), (-1, -1), (-1, 0), (1, 0), (0, 1)):
        for gx, g in placed:
            im = Image.fromarray(translate(np, g, black, lo, hi), "RGBA")
            canvas.alpha_composite(im, (m + gx + ox * RING, m + oy * RING))
    for gx, g in placed:
        canvas.alpha_composite(Image.fromarray(translate(np, g, table, lo, hi), "RGBA"), (m + gx, m))
    return canvas


def ground(np, w, h, seed, theme=BROWN):
    from PIL import Image
    rng = np.random.default_rng(seed)
    lo = np.asarray(Image.fromarray((rng.random((h // 6 + 2, w // 6 + 2)) * 255).astype(np.uint8))
                    .resize((w, h), Image.BICUBIC)).astype(float)
    fine = rng.random((h, w)) * 36
    (gl, gf, floor) = theme
    tint = np.dstack([lo * gl[i] + fine * gf[i] + floor[i] for i in range(3)])
    return Image.fromarray(np.clip(tint, 0, 255).astype(np.uint8), "RGB")


def wrap(np, font, scale, width):
    lines, cur = [], ""
    for word in SHEET_TEXT.split():
        t = (cur + " " + word).strip()
        if cur and draw_line(np, font, t, None).width * scale > width:
            lines.append(cur)
            cur = word
        else:
            cur = t
    return lines + [cur]


def sheet(set_name, font_name, path):
    import numpy as np
    from PIL import Image, ImageDraw
    font = read_font(np, font_name)
    if not font:
        print("sheet: no %s section in fontdefs.txt" % font_name)
        return
    own = look_ramps()
    inks = [("white", None)] + [(k, ramp(np, *v)) for k, v in STOCK.items()]
    extra = [(n, ramp(np, *own[n])) for n in LOOK_INKS.get(set_name, ()) if n in own]
    sheet_inks = [(n, ramp(np, *v)) for n, v in SHEET_INKS.get(set_name, {}).items()]
    label_w = 150

    rows = []          # (label, RGBA image at size)
    for s in SIZES:
        for ink, table in (inks + (extra if s == SIZES[0] else [])
                           + (sheet_inks if s != SIZES[-1] else [])):
            for i, t in enumerate(wrap(np, font, s, SHEET_W - label_w - 20)):
                im = draw_line(np, font, t, table).convert("RGBa")
                im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
                rows.append(("%.2fx %s" % (s, ink) if i == 0 else "", im.convert("RGBA")))
    digits = draw_line(np, font, "0123456789 +450 X12", inks[1][1]).convert("RGBa")
    digits = digits.resize((round(digits.width * SIZES[0]), round(digits.height * SIZES[0])), Image.LANCZOS)
    digits = digits.convert("RGBA")
    rows.append(("%.2fx gold at 3x" % SIZES[0], digits.resize((digits.width * 3, digits.height * 3), Image.NEAREST)))

    H = sum(im.height + 6 for _, im in rows) + 40
    out = ground(np, SHEET_W, H, 7, GROUNDS.get(set_name, BROWN)).convert("RGBA")
    d = ImageDraw.Draw(out)
    d.text((10, 10), "%s  (%s)" % (font_name, set_name), fill=(230, 230, 230))
    y = 34
    for label, im in rows:
        if label:
            d.line([(0, y - 3), (SHEET_W, y - 3)], fill=(60, 60, 60))
            d.text((10, y + 2), label, fill=(200, 200, 200))
        out.alpha_composite(im, (label_w, y))
        y += im.height + 6
    out.convert("RGB").save(path)
    print("sheet", path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set",
                    help="write a game font instead of CSHARCADE")
    ap.add_argument("--sheet", metavar="DIR", help="write font_sheet_<set>.png for every font into DIR")
    ap.add_argument("--root", metavar="DIR", help="mod tree to write into (default: the arcade); a theme module such as ../arcade_themes")
    args = ap.parse_args()
    if args.root:
        global OUT, FONTDEFS, TEXTCOLO
        OUT = os.path.join(args.root, "graphics", "cshfont")
        FONTDEFS = os.path.join(args.root, "fontdefs.txt")
        TEXTCOLO = os.path.join(args.root, "textcolo.txt")

    if args.set:
        for name in TP.sets(args.root, args.set):
            P = TP.load(args.root, name)
            if P:
                plugin_font(name, P)
            else:
                ghost() if name == "ghost" else phosphor_font() if name == "phosphor" else game(name)
    elif not args.sheet:
        arcade()

    if args.sheet:
        for set_name, font_name in SHEETS:
            sheet(set_name, font_name, os.path.join(args.sheet, "font_sheet_%s.png" % set_name))


if __name__ == "__main__":
    main()
