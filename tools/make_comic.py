"""
Generates the comic-card art for the fist punch effect.

A fist landing puts one big onomatopoeia over the monster it hit. The words are
rendered through make_callouts.py's face rather than a second copy of it - the
whole mod gets its lettering from one generator pair (that file and
make_font.py) and a private copy of Impact-sheared-with-a-black-keyline here
would drift from it. The parameters differ: these are bigger and the keyline is
heavier, because a comic word is the whole card rather than a label on a popup.

There used to be a ray burst behind the word - a bright field with a
transparent core, so the monster showed through it and stood against the
colour. It was built, photographed working, and cut: a ring around every
punched monster read as a targeting reticle more than a comic panel, and the
word alone is what the effect is actually for.

Each PNG carries a grAb chunk putting its origin at the canvas centre. The word
is drawn as a world sprite BEHIND the monster, and a sprite with no offsets
hangs down and to one side of its position - centring it in the engine would
mean fighting VisualThinker.Offset and the billboard matrix. Offsets in the art
are the Doom-native way to say "this graphic is centred on its actor", and they
cost nothing here because this art has no other consumer.

Also writes csh_classes/comic_words.txt - the ZScript word table. The table has
to be a switch (ZScript will not read a static const array from inside a static
function) and generating it means the word list exists in exactly one place.

Run from E:\M.Doom:
    PYTHONPATH=E:/tmp/pylibs python Addons/CUSTOM/joshs_arcade_doom/tools/make_comic.py
"""
import io
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_callouts import render  # noqa: E402  - same face, one generator

HERE = os.path.dirname(os.path.abspath(__file__))
GFX = os.path.join(HERE, "..", "graphics", "comic")
ZS = os.path.join(HERE, "..", "csh_classes", "comic_words.txt")

# Word geometry. make_callouts renders into a 200px canvas with a 186px band;
# these ride the same canvas so the two sets scale alike, but the band is twice
# as tall and the keyline is 8px instead of 5. A short word therefore grows
# until it hits the band height rather than the band width, which is why POW!
# comes out fat and KER-SPLOOSH! comes out wide - the same thing the show's
# cards do, and the reason this is not forced to one uniform size.
WORD_BAND_H = 96
WORD_MAX_PT = 170
WORD_STROKE = 8


# ---------------------------------------------------------------- the fills
#
# The saturated comic primaries and secondaries. Named rather than written as
# triples at each word, because there are far more words than colours and a
# list of 83 inline RGB tuples hides which ones are actually the same colour.
#
# Every one of them survives against any wall behind it because the keyline
# underneath is heavier than the fill, which is the same weighting the callout
# set uses and the same reason it works there.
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


# ---------------------------------------------------------------- the words
#
# The 1966 series' own fight-card vocabulary, the whole of it, spelled as the
# cards spell it - OW-ETH and ZAP-ETH carry no exclamation mark because the
# cards do not give them one.
#
# The colour follows the SOUND rather than the word's place in the list: metal
# hits are silver and grey, wet ones blue and aqua, the electric Z words cyan
# and violet, and a cry of pain is warm. A punch that clanks and a punch that
# splooshes should not come up the same colour on consecutive hits, and with 83
# words the only way to keep that true is to decide it here.
#
# Order is the draw order of nothing - the picker is uniform - so words may be
# appended or removed freely. Nothing downstream indexes this by position; the
# generated switch is rebuilt whole.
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
    """Filename slug for a word: lowercase, hyphens kept as underscores.

    The hyphen has to survive as SOMETHING. Z-ZWAP! and ZZWAP! are two
    different cards, and dropping the hyphen collapses both onto `zzwap` -
    one PNG overwriting the other and two switch cases pointing at it. The
    duplicate check in main() is what holds that; the underscore is what
    makes it pass.
    """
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
    """Save with a grAb chunk whose origin is the canvas centre.

    grAb must precede IDAT, which is why this splices rather than using
    Pillow's chunk support. Same eight bytes SLADE writes.
    """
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
    """Emit the ZScript word table.

    A switch, not an array: ZScript reports `Unknown identifier` for a
    static const array read from inside a static function, and every caller
    here is static.
    """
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

    # Two words landing on one slug would silently ship as one word, with the
    # loser's switch case pointing at the winner's art.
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
