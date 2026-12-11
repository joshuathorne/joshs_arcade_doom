"""Writes the punch comic-word PNGs (graphics/comic/, centred grAb) and csh_classes/comic_words.txt.

Run (cwd anywhere but E:/tmp; Pillow, plus numpy for the game sets):
  python tools/make_comic.py                     default set and comic_words.txt
  python tools/make_comic.py --set hexen         default set, and graphics/comic/hexen/
  python tools/make_comic.py --set bloom         default set, and graphics/comic/bloom/
  python tools/make_comic.py --set ghost         default set, and graphics/comic/ghost/
  python tools/make_comic.py --set phosphor      default set, and graphics/comic/phosphor/
  python tools/make_comic.py --set all           default set and the four other sets
  python tools/make_comic.py --set all --sheet E:/tmp
                                                 also writes comic_sheet_<set>.png there: each word's band
                                                 at 1x over mid-grey and over a dark noisy ground, and at
                                                 0.65x over the ground

Every PNG is a 200x200 RGBA canvas with the word centred on (100, 100) and a grAb chunk naming that
centre, which is where the runtime places the word. Every set writes the same filenames, one per entry of
WORDS, and comic_words.txt names the default folder; the runtime swaps the folder for a game set.

| Set     | Lettering                                                                                  |
| default | make_callouts.render: Impact capitals, sheared, black outline, flat fill                   |
| hexen   | make_callouts' Hexen set: Manufacturing Consent carved as Grimoire's stone, small letters, |
|         | one "!", the word's PALETTE colour as the stone's tint                                     |
| bloom   | make_callouts' BlooM set: Charnel's pen-drawn capitals in gore paint, runs off straight    |
|         | feet, "!!", the word's PALETTE colour as the paint                                         |
| ghost   | make_callouts' GHOST set: GHOHEAD pixel capitals as a neon HUD on PB's hatched plate,      |
|         | "!!", the word's PALETTE colour as the letters; the plate is skewed, the letters bigger,   |
|         | the keyline and the red and cyan ghosts two pixels wide                                    |
| phosphor| tools/phosphor.py's IBM-style green-screen letters on a patch of glass, "!!"; about one    |
|         | word in PHOSPHOR_HIGH (by a hash of its name) burns at high intensity                       |

Hexen and BlooM draw make_callouts.render_game on the comic band (WORD_BAND_H) with a heavier outline and
shadow (SET_RING, SET_SHADOW), so a word keeps the card's weight; a long word is narrowed by up to
CONDENSE so it keeps its height. BlooM's letters, "-" included, are make_callouts.charnel. GHOST draws
make_callouts.render_ghost with make_callouts.GHOST_COMIC: the letters' grid pixels run from square to 1.4
times as tall as wide, and a hyphenated word breaks after its hyphen when two lines give taller letters.
A game word's grain, and GHOST's slipped slice, are seeded by the set and filename, so a rerun writes the
same pixels. The game sets read pda_themes/tools and pda/tools through make_callouts and write nothing there.
"""
import argparse
import io
import os
import struct
import sys
import zlib
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_callouts as mc  # noqa: E402
from make_callouts import render  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GFX = os.path.join(HERE, "..", "graphics", "comic")
ZS = os.path.join(HERE, "..", "csh_classes", "comic_words.txt")

# Pixels, on make_callouts' 200px canvas with its 186px-wide band. Short words
# fill the band height, long words its width.
WORD_BAND_H = 96
WORD_MAX_PT = 170
WORD_STROKE = 8


# Word fill colours, RGB.
PALETTE = {
    "yellow":    (255, 222, 0),
    "butter":    (255, 240, 90),
    "amber":     (255, 180, 40),
    "orange":    (255, 140, 0),
    "pumpkin":   (255, 150, 50),
    "tangerine": (255, 110, 30),
    "red":       (255, 70, 40),
    "scarlet":   (255, 60, 60),
    "coral":     (255, 80, 80),
    "magenta":   (255, 50, 110),
    "pink":      (255, 90, 190),
    "rose":      (255, 120, 220),
    "orchid":    (210, 140, 255),
    "violet":    (170, 120, 255),
    "blue":      (80, 170, 255),
    "cyan":      (90, 220, 255),
    "aqua":      (120, 230, 255),
    "teal":      (100, 255, 220),
    "jade":      (140, 255, 180),
    "mint":      (150, 255, 140),
    "green":     (120, 255, 90),
    "lime":      (190, 255, 60),
    "peach":     (255, 200, 120),
    "sand":      (255, 215, 150),
    "silver":    (190, 200, 215),
    "ice":       (200, 220, 240),
    "grey":      (170, 190, 210),
}


# The 1966 Batman fight-card words, spelled as the cards spell them. Colour
# follows the sound: metal silver/grey, wet blue/aqua, electric cyan/violet.
# Order is free; the picker is uniform and the switch is regenerated whole.
WORDS = [
    ("AIEEE!",       "rose"),
    ("AIIEEE!",      "pink"),
    ("ARRGH!",       "coral"),
    ("AWK!",         "sand"),
    ("AWKKKKKK!",    "peach"),
    ("BAM!",         "red"),
    ("BANG!",        "yellow"),
    ("BANG-ETH!",    "butter"),
    ("BIFF!",        "orange"),
    ("BLOOP!",       "blue"),
    ("BLURP!",       "aqua"),
    ("BOFF!",        "amber"),
    ("BONK!",        "silver"),
    ("CLANK!",       "ice"),
    ("CLANK-EST!",   "grey"),
    ("CLASH!",       "silver"),
    ("CLUNK!",       "grey"),
    ("CLUNK-ETH!",   "ice"),
    ("CRASH!",       "scarlet"),
    ("CRRAACK!",     "red"),
    ("CRUNCH!",      "tangerine"),
    ("CRUNCH-ETH!",  "pumpkin"),
    ("EEE-YOW!",     "rose"),
    ("FLRBBBBB!",    "lime"),
    ("GLIPP!",       "jade"),
    ("GLURPP!",      "mint"),
    ("KAPOW!",       "butter"),
    ("KAYO!",        "yellow"),
    ("KER-SPLOOSH!", "cyan"),
    ("KERPLOP!",     "blue"),
    ("KLONK!",       "ice"),
    ("KLUNK!",       "silver"),
    ("KRUNCH!",      "pumpkin"),
    ("OOOFF!",       "sand"),
    ("OOOOFF!",      "peach"),
    ("OUCH!",        "coral"),
    ("OUCH-ETH!",    "rose"),
    ("OWWW!",        "scarlet"),
    ("OW-ETH",       "coral"),
    ("PAM!",         "amber"),
    ("PLOP!",        "blue"),
    ("POW!",         "yellow"),
    ("POWIE!",       "butter"),
    ("QUNCKKK!",     "orchid"),
    ("RAKKK!",       "coral"),
    ("RIP!",         "magenta"),
    ("SLOSH!",       "aqua"),
    ("SOCK!",        "pink"),
    ("SPLATS!",      "rose"),
    ("SPLATT!",      "magenta"),
    ("SPLOOSH!",     "cyan"),
    ("SWAAP!",       "mint"),
    ("SWISH!",       "green"),
    ("SWOOSH!",      "jade"),
    ("THUNK!",       "silver"),
    ("THWACK!",      "green"),
    ("THWACKE!",     "mint"),
    ("THWAPE!",      "lime"),
    ("THWAPP!",      "green"),
    ("UGGH!",        "sand"),
    ("URKKK!",       "mint"),
    ("VRONK!",       "orchid"),
    ("WHACK!",       "red"),
    ("WHACK-ETH!",   "scarlet"),
    ("WHAM-ETH!",    "coral"),
    ("WHAMM!",       "scarlet"),
    ("WHAMMM!",      "red"),
    ("WHAP!",        "orange"),
    ("Z-ZWAP!",      "cyan"),
    ("ZAM!",         "aqua"),
    ("ZAMM!",        "cyan"),
    ("ZAMMM!",       "blue"),
    ("ZAP!",         "cyan"),
    ("ZAP-ETH",      "aqua"),
    ("ZGRUPPP!",     "violet"),
    ("ZLONK!",       "blue"),
    ("ZLOPP!",       "teal"),
    ("ZLOTT!",       "aqua"),
    ("ZOK!",         "teal"),
    ("ZOWIE!",       "violet"),
    ("ZWAPP!",       "aqua"),
    ("ZZWAP!",       "cyan"),
    ("ZZZZWAP!",     "violet"),
    ("ZZZZZWAP!",    "orchid"),
]


def slug(text):
    """Filename slug: lowercase alnum, hyphen as underscore (keeps Z-ZWAP! apart from ZZWAP!)."""
    out = ""
    for ch in text.lower():
        if ch.isalnum():
            out += ch
        elif ch == "-":
            out += "_"
    return out


def make_word(text, fill):
    return render(text, fill, stroke=WORD_STROKE,
                  band_h=WORD_BAND_H, max_pt=WORD_MAX_PT)


def save_centered(img, path):
    """Saves a PNG with a grAb chunk at the canvas centre, spliced in before IDAT."""
    buf = io.BytesIO()
    img.save(buf, "PNG")
    data = buf.getvalue()

    ihdr_end = 8 + 12 + struct.unpack_from(">I", data, 8)[0]
    payload = struct.pack(">ii", img.width // 2, img.height // 2)
    chunk = (struct.pack(">I", 8) + b"grAb" + payload +
             struct.pack(">I", zlib.crc32(b"grAb" + payload) & 0xFFFFFFFF))

    with open(path, "wb") as f:
        f.write(data[:ihdr_end] + chunk + data[ihdr_end:])


# Game sets

SETS = mc.SETS
SET_RING = {"hexen": 3.6, "bloom": 3.4}   # outline, final pixels
SET_SHADOW = 2.5                          # shadow offset, final pixels
# A word too long for the band's shape is narrowed to this much of its width, so it keeps more height.
CONDENSE = 0.85
def condensed(maskf):
    """A game set's mask function whose word is narrowed, at most to CONDENSE, towards the band's shape."""
    def mask(T, text, rng):
        im, lines = maskf(T, text, rng)
        sx = max(CONDENSE, min(1.0, mc.BAND_W / WORD_BAND_H * im.height / im.width))
        return im.resize((max(1, round(im.width * sx)), im.height), Image.LANCZOS), lines
    return mask


# One word in this many, picked by a hash of its name, burns at high intensity.
PHOSPHOR_HIGH = 5


def render_set(T, game, text, fill, name):
    """make_callouts.render_game on the comic band, with the set's comic outline and shadow; GHOST is
    make_callouts.render_ghost with its GHOST_COMIC build."""
    if game == "ghost":
        return mc.render_ghost(T, "comic/" + name, mc.set_text(game, name, text), fill,
                               band_h=WORD_BAND_H, spec=mc.GHOST_COMIC)
    if game == "phosphor":
        tone = "high" if zlib.crc32(name.encode()) % PHOSPHOR_HIGH == 0 else "normal"
        return T.render_word("comic/" + name, mc.set_text(game, name, text), WORD_BAND_H, T.COMIC, tone)
    saved = mc.BAND_H, mc.GAMES[game]
    mask, paint, _ring, ring_col, _sh = saved[1]
    mc.BAND_H = WORD_BAND_H
    mc.GAMES[game] = (condensed(mask), paint, SET_RING[game], ring_col, SET_SHADOW)
    try:
        return mc.render_game(T, game, "comic/" + name, mc.set_text(game, name, text), fill)
    finally:
        mc.BAND_H, mc.GAMES[game] = saved


def write_set(game):
    P = mc.TP.load(mc.ROOT, game)
    T = None if P else mc._ghost() if game == "ghost" else mc._phosphor() if game == "phosphor" else mc._themes()
    out = os.path.join(os.path.normpath(GFX), game)
    os.makedirs(out, exist_ok=True)
    clipped, over = [], []
    for text, fillname in WORDS:
        name = "csh_comic_%s" % slug(text)
        img = P.comic(sys.modules[__name__], text, PALETTE[fillname], name) if P else render_set(T, game, text, PALETTE[fillname], name)
        save_centered(img, os.path.join(out, name + ".png"))
        bb = img.getbbox()
        if not bb or bb[0] < 2 or bb[1] < 2 or bb[2] > mc.CANVAS - 2 or bb[3] > mc.CANVAS - 2:
            clipped.append(text)
        elif bb[2] - bb[0] > mc.BAND_W + 2 or bb[3] - bb[1] > WORD_BAND_H + 2:
            over.append(text)
    print("%d %s words written to %s%s%s" % (len(WORDS), game, out,
          "; CLIPPED: " + ", ".join(clipped) if clipped else "",
          "; OVER BAND: " + ", ".join(over) if over else ""))
    return out


def sheet(folder, path):
    """Each word's band at 1x over mid-grey and over a dark noisy ground, and at 0.65x over the ground,
    three words to a row."""
    import numpy as np
    cw, ch, cols = mc.CANVAS, WORD_BAND_H + 16, 3
    cellw = cw * 2 + 136
    rows = (len(WORDS) + cols - 1) // cols
    W, H = cellw * cols, rows * ch
    rng = np.random.default_rng(7)
    lo = np.asarray(Image.fromarray((rng.random((H // 6 + 2, W // 6 + 2)) * 255).astype(np.uint8))
                    .resize((W, H), Image.BICUBIC)).astype(float)
    fine = rng.random((H, W)) * 40
    dark = Image.fromarray(np.clip(np.dstack([lo * 0.16 + fine, lo * 0.10 + fine * 0.8,
                                              lo * 0.08 + fine * 0.7]) + 4, 0, 255).astype(np.uint8), "RGB")
    sh = Image.new("RGB", (W, H), (128, 128, 128))
    d = ImageDraw.Draw(sh)
    for i, (text, _fill) in enumerate(WORDS):
        x0, y0 = (i % cols) * cellw, (i // cols) * ch
        im = Image.open(os.path.join(folder, "csh_comic_%s.png" % slug(text))).convert("RGBA")
        band = im.crop((0, 100 - ch // 2, cw, 100 + ch // 2))
        sh.paste(dark.crop((x0 + cw, y0, x0 + cellw, y0 + ch)), (x0 + cw, y0))
        sh.paste(band, (x0, y0), band)
        sh.paste(band, (x0 + cw, y0), band)
        small = band.resize((int(band.width * 0.65), int(band.height * 0.65)), Image.LANCZOS)
        sh.paste(small, (x0 + cw * 2 + 3, y0 + (ch - small.height) // 2), small)
        d.line([(x0 + cellw - 1, y0), (x0 + cellw - 1, y0 + ch)], fill=(70, 70, 70))
        d.line([(x0, y0 + ch - 1), (x0 + cellw, y0 + ch - 1)], fill=(70, 70, 70))
    sh.save(path)
    print("sheet", path)


def write_table():
    """Writes the ZScript word table as a switch; static functions cannot read static const arrays."""
    lines = [
        "// GENERATED by tools/make_comic.py - do not edit.",
        "//",
        "// The comic-card word set. A switch rather than a static const array,",
        "// because ZScript will not read one of those from inside a static",
        "// function, and every caller of this is static.",
        "//",
        "// Edit WORDS in tools/make_comic.py and rerun it; the art and this",
        "// table are written in the same pass, so a word can never exist in",
        "// one and not the other.",
        "",
        "class CSH_ComicWords",
        "{",
        "\tconst COUNT = %d;" % len(WORDS),
        "",
        "\tclearscope static String Art(int i)",
        "\t{",
        "\t\tswitch(i)",
        "\t\t{",
    ]
    for i, (text, _fill) in enumerate(WORDS):
        lines.append('\t\t\tcase %d: return "Graphics/comic/csh_comic_%s.png";'
                     '\t// %s' % (i, slug(text), text))
    lines += [
        "\t\t}",
        '\t\treturn "";',
        "\t}",
        "}",
        "",
    ]

    with open(os.path.normpath(ZS), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))

    return len(lines)


def main():
    global GFX
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", help="also write graphics/comic/<set>/: hexen, bloom, ghost, phosphor, a renderer "
                    "under --root's tools/themes/, or all")
    ap.add_argument("--sheet", metavar="DIR", help="write comic_sheet_<set>.png into DIR")
    ap.add_argument("--root", metavar="DIR", help="mod tree to write into (default: the arcade); a theme module such as ../arcade_themes")
    args = ap.parse_args()
    mc.ROOT = args.root
    if args.root:
        GFX = os.path.join(args.root, "graphics", "comic")
        folders = {g: write_set(g) for g in mc.TP.sets(args.root, args.set)}
        if args.sheet:
            for s, folder in folders.items():
                sheet(folder, os.path.join(args.sheet, "comic_sheet_%s.png" % s))
        return

    os.makedirs(os.path.normpath(GFX), exist_ok=True)

    # Duplicate slugs would make two switch cases share one PNG.
    seen = {}
    for text, _fill in WORDS:
        s = slug(text)
        if s in seen:
            raise SystemExit("slug %r is both %r and %r"
                             % (s, seen[s], text))
        seen[s] = text

    widest = 0
    for text, fillname in WORDS:
        fill = PALETTE.get(fillname)
        if not fill:
            raise SystemExit("%r names fill %r, which is not in PALETTE"
                             % (text, fillname))

        img = make_word(text, fill)
        save_centered(img, os.path.join(GFX, "csh_comic_%s.png" % slug(text)))
        bb = img.getbbox()
        widest = max(widest, bb[2] - bb[0])
        print("%-14s %-10s %s" % (text, fillname, bb))

    n = write_table()
    print()
    print("%d words in %d colours written to %s"
          % (len(WORDS), len(set(f for _t, f in WORDS)),
             os.path.normpath(GFX)))
    print("widest word %dpx of a %dpx band" % (widest, 186))
    print("%d lines written to %s" % (n, os.path.normpath(ZS)))

    games = mc.TP.sets(None, args.set)
    folders = {"default": os.path.normpath(GFX)}
    for g in games:
        folders[g] = write_set(g)

    if args.sheet:
        for s, folder in folders.items():
            sheet(folder, os.path.join(args.sheet, "comic_sheet_%s.png" % s))


if __name__ == "__main__":
    main()
