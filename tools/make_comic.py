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
# comes out fat and FLRBBBBB! comes out wide - the same thing the show's cards
# do, and the reason this is not forced to one uniform size.
WORD_BAND_H = 96
WORD_MAX_PT = 170
WORD_STROKE = 8

# PhraseArt packs (phrase, index) into one switch as p * PHRASE_MAX + i, so
# this is the hard ceiling on words in a phrase. Asserted in main().
PHRASE_MAX = 16



# ---------------------------------------------------------------- the words
#
# The show's own fight-card vocabulary, plus the three invented ones this was
# asked for (BLOPRPH, ZIFF, SLAMMO). Fills are the saturated comic primaries
# and secondaries; every one of them survives against any wall behind it
# because the keyline underneath is heavier than the fill, which is the same
# weighting the callout set uses and the same reason it works there.
#
# Order is the draw order of nothing - the picker is uniform - so words may be
# appended or removed freely. Nothing downstream indexes this by position; the
# generated switch is rebuilt whole.
WORDS = [
    ("pow",      "POW!",        (255, 222, 0)),
    ("bam",      "BAM!",        (255, 70, 40)),
    ("zap",      "ZAP!",        (90, 220, 255)),
    ("biff",     "BIFF!",       (255, 140, 0)),
    ("sock",     "SOCK!",       (255, 90, 190)),
    ("kapow",    "KAPOW!",      (255, 232, 60)),
    ("zowie",    "ZOWIE!",      (170, 120, 255)),
    ("thwack",   "THWACK!",     (120, 255, 90)),
    ("whamm",    "WHAMM!",      (255, 60, 60)),
    ("klonk",    "KLONK!",      (200, 220, 240)),
    ("zlonk",    "ZLONK!",      (80, 170, 255)),
    ("boff",     "BOFF!",       (255, 180, 40)),
    ("crunch",   "CRUNCH!",     (255, 110, 30)),
    ("ooooff",   "OOOOFF!",     (255, 200, 120)),
    ("urkk",     "URKK!",       (150, 255, 140)),
    ("splatt",   "SPLATT!",     (255, 50, 110)),
    ("zwapp",    "ZWAPP!",      (120, 230, 255)),
    ("thunk",    "THUNK!",      (190, 200, 215)),
    ("clunk",    "CLUNK!",      (170, 190, 210)),
    ("vronk",    "VRONK!",      (210, 140, 255)),
    ("krunch",   "KRUNCH!",     (255, 150, 50)),
    ("powie",    "POWIE!",      (255, 240, 90)),
    ("rakkk",    "RAKKK!",      (255, 80, 80)),
    ("zok",      "ZOK!",        (100, 255, 220)),
    ("awk",      "AWK!",        (255, 215, 150)),
    ("glipp",    "GLIPP!",      (140, 255, 180)),
    ("eeeyow",   "EEE-YOW!",    (255, 120, 220)),
    ("flrbbbbb", "FLRBBBBB!",   (190, 255, 60)),

    # Invented, and kept together so they are easy to find and change.
    ("bloprph",  "BLOPRPH!",    (255, 100, 160)),
    ("ziff",     "ZIFF!",       (130, 255, 250)),
    ("slammo",   "SLAMMO!",     (255, 190, 0)),
]


# -------------------------------------------------------------- the phrases
#
# A phrase is spelled out one word per punch, so a sustained beating says
# something instead of shouting unrelated noises. Each carries ONE fill colour
# for all of its words - that is what makes a run of punches read as a
# sequence rather than as several singles that happened in a row.
#
# Keep them short. The throttle is csh_comic_guard (12 tics), so a six-word
# phrase is about two seconds of continuous punching and anything longer is a
# phrase nobody ever sees the end of. PhraseArt packs its switch as p * 16 + i,
# so 16 words is the hard ceiling.
#
# Slugs are ASCII; the lettering is not restricted to it - the apostrophes and
# question marks come out of Impact like everything else.
PHRASES = [
    ("ohhimark",     (255, 222, 0),   ["OH", "HI", "MARK!"]),
    ("timewarp",     (235, 120, 255), ["LET'S", "DO", "THE", "TIME",
                                       "WARP", "AGAIN!"]),
    ("ripandtear",   (255, 40, 40),   ["RIP", "AND", "TEAR!"]),
    ("leaveamark",   (255, 150, 50),  ["THAT'S", "GONNA", "LEAVE",
                                       "A MARK!"]),
    ("howdoyou",     (90, 220, 255),  ["HOW", "DO", "YOU", "LIKE", "THAT?"]),
    ("getoffmylawn", (255, 180, 40),  ["GET", "OFF", "MY", "LAWN!"]),
    ("onetwothree",  (255, 90, 190),  ["ONE", "TWO", "THREE", "K.O.!"]),
    ("knockknock",   (190, 200, 215), ["KNOCK", "KNOCK!"]),
]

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
    for i, (slug, _text, _fill) in enumerate(WORDS):
        lines.append('\t\t\tcase %d: return "Graphics/comic/csh_comic_%s.png";'
                     % (i, slug))
    lines += [
        "\t\t}",
        '\t\treturn "";',
        "\t}",
        "",
        "\t// ------------------------------------------------------- phrases",
        "\t//",
        "\t// Spelled out one word per punch. Length is asked for first, so a",
        "\t// caller can walk a phrase without requesting art it will not use.",
        "\tconst PHRASES = %d;" % len(PHRASES),
        "",
        "\tclearscope static int PhraseLen(int p)",
        "\t{",
        "\t\tswitch(p)",
        "\t\t{",
    ]
    for i, (slug, _fill, words) in enumerate(PHRASES):
        lines.append("\t\t\tcase %d: return %d;\t// %s"
                     % (i, len(words), " ".join(words)))

    lines += [
        "\t\t}",
        "\t\treturn 0;",
        "\t}",
        "",
        "\t// Packed p * %d + i, so one switch covers both indices." % PHRASE_MAX,
        "\tclearscope static String PhraseArt(int p, int i)",
        "\t{",
        "\t\tswitch(p * %d + i)" % PHRASE_MAX,
        "\t\t{",
    ]
    for pi, (slug, _fill, words) in enumerate(PHRASES):
        for wi in range(len(words)):
            lines.append(
                '\t\t\tcase %d: return "Graphics/comic/csh_ph_%s_%d.png";'
                % (pi * PHRASE_MAX + wi, slug, wi))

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

    widest = 0
    for slug, text, fill in WORDS:
        img = make_word(text, fill)
        save_centered(img, os.path.join(GFX, "csh_comic_%s.png" % slug))
        bb = img.getbbox()
        widest = max(widest, bb[2] - bb[0])
        print("%-26s %-12s %s" % (slug, text, bb))

    for slug, fill, words in PHRASES:
        if len(words) > PHRASE_MAX:
            raise SystemExit("phrase %r has %d words, ceiling is %d"
                             % (slug, len(words), PHRASE_MAX))
        for i, text in enumerate(words):
            img = make_word(text, fill)
            save_centered(img,
                          os.path.join(GFX, "csh_ph_%s_%d.png" % (slug, i)))
        print("%-26s %s" % (slug, " ".join(words)))

    n = write_table()
    print()
    print("%d singles + %d phrases (%d words) written to %s"
          % (len(WORDS), len(PHRASES),
             sum(len(w) for _, _, w in PHRASES), os.path.normpath(GFX)))
    print("widest word %dpx of a %dpx band" % (widest, 186))
    print("%d lines written to %s" % (n, os.path.normpath(ZS)))


if __name__ == "__main__":
    main()
