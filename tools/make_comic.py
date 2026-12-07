"""Writes the punch comic-word PNGs (graphics/comic/, centred grAb) and csh_classes/comic_words.txt.
Run from E:/M.Doom: PYTHONPATH=E:/tmp/pylibs python Addons/CUSTOM/joshs_arcade_doom/tools/make_comic.py
"""
import io
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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


if __name__ == "__main__":
    main()
