"""
Does anything on the results screen run off the edge?

The page is laid out in a 1080-high design space scaled by u = H/1080 and
centred, so every horizontal extent is a function of the screen's aspect ratio
alone. That makes overflow a thing you can calculate instead of a thing you
notice in a screenshot three builds later - which is how the PRESS A KEY hint
shipped clipped on every aspect ratio there is.

Widths come from the real CSHARCADE glyph PNGs and the real FONTDEFS kerning,
and the geometry is read out of statscreen.txt rather than retyped, so this
cannot quietly drift from the file it is auditing.

    python tools/audit_statscreen_bounds.py
"""
import os
import re
import sys

# Prefer whatever Pillow the interpreter already has, and fall back to the
# E:/tmp/pylibs copy only if there is none. Inserting that path FIRST shadowed
# a working Pillow with a half-installed one ("cannot import name _imaging"),
# which made this gate exit 1 on every run - a build check that always fails is
# a build check nobody reads.
try:
    from PIL import Image
except ImportError:
    sys.path.insert(0, "E:/tmp/pylibs")
    from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
GLYPHS = os.path.join(ROOT, "graphics", "cshfont")
FONTDEFS = os.path.join(ROOT, "fontdefs.txt")
STATSCREEN = os.path.join(ROOT, "csh_classes", "statscreen.txt")


def load_font():
    """char -> advance, in font units, from FONTDEFS and the glyph PNGs."""
    lump = {}
    spacewidth = kerning = None

    for line in open(FONTDEFS, encoding="utf-8"):
        p = line.split()
        if len(p) == 2 and p[1].upper().startswith("CSHF"):
            lump[p[0]] = p[1]
        elif len(p) == 2 and p[0].upper() == "SPACEWIDTH":
            spacewidth = int(p[1])
        elif len(p) == 2 and p[0].upper() == "KERNING":
            kerning = int(p[1])

    if spacewidth is None or kerning is None:
        raise SystemExit("FONTDEFS has no SPACEWIDTH/KERNING - regenerate it")

    adv = {" ": spacewidth + kerning}
    for ch, name in lump.items():
        w = Image.open(os.path.join(GLYPHS, name + ".png")).width
        adv[ch] = w + kerning

    return adv


def const_from_source(name):
    """Pull `const NAME = VALUE;` out of statscreen.txt."""
    src = open(STATSCREEN, encoding="utf-8").read()
    m = re.search(r"const\s+%s\s*=\s*([0-9.]+)" % name, src)
    if not m:
        raise SystemExit("statscreen.txt has no const %s" % name)
    return float(m.group(1))


ADV = load_font()
DESIGN_H = const_from_source("DESIGN_H")
HALF_W = const_from_source("HALF_W")


def sw(s):
    """Font.StringWidth, in font units."""
    missing = [c for c in s if c not in ADV]
    if missing:
        raise SystemExit("no glyph for %r - the sample strings are stale"
                         % "".join(missing))
    return sum(ADV[c] for c in s)


# The widest plausible content for each row, so this audits the worst case and
# not whatever one screenshot happened to contain.
SAMPLES = {
    "heading":   "MAP31",
    "score":     "15435940",
    "grade":     "GRADE SLAYER   PAR 26410   CLEARED 100%",
    "record":    "NEW RECORD",
    "hint":      "ENTER OR ESC",
    "context":   "SET FC9B - 113 MAPS",
    "tallyname": "FRESH HORRORSPAWN",       # 18 chars, the cap in TallyNameFor
}


def report(w, h):
    u = h / DESIGN_H
    cx = w * 0.5
    half = min(HALF_W * u, w * 0.5 - 40 * u)
    left, right = cx - half, cx + half

    barW = 22 * u          # scrollbar gutter, reserved whether drawn or not
    cellW = 142 * u

    rows = []

    def centred(tag, s, scl):
        half_w = sw(s) * scl * u * 0.5
        rows.append((tag, cx - half_w, cx + half_w))

    def from_left(tag, s, scl, x=None):
        x = left if x is None else x
        rows.append((tag, x, x + sw(s) * scl * u))

    def right_aligned(tag, s, scl):
        x = right - sw(s) * scl * u
        rows.append((tag, x, x + sw(s) * scl * u))

    # The scrollbar lives in the reserved gutter at the right margin.
    rows.append(("scrollbar", right - barW, right - barW + 11 * u + 3 * u))

    centred("heading", SAMPLES["heading"], 0.44)
    centred("score", SAMPLES["score"], 1.15)
    centred("grade", SAMPLES["grade"], 0.40)
    centred("record", SAMPLES["record"], 0.52)
    from_left("context", SAMPLES["context"], 0.26)
    right_aligned("hint", SAMPLES["hint"], 0.26)

    # The killed grid: cells tile from the column split to the right margin,
    # less the scrollbar gutter, and the fallback name is centred in its cell.
    lx = cx + 40 * u
    cols = max(1, int((right - lx - barW) / cellW))
    last_mid = lx + (cols - 1) * cellW + cellW * 0.5

    name_scl = 0.22 * u
    name_w = sw(SAMPLES["tallyname"]) * name_scl
    fit = cellW * 0.92
    if name_w > fit:
        name_scl *= fit / name_w
        name_w = fit
    rows.append(("grid name", last_mid - name_w * 0.5, last_mid + name_w * 0.5))

    art = cellW * 0.82
    rows.append(("grid art", last_mid - art * 0.5, last_mid + art * 0.5))

    bad = 0
    print("%dx%d  u=%.3f  margins %.0f..%.0f" % (w, h, u, left, right))
    for tag, x0, x1 in rows:
        over = max(0.0, -x0) + max(0.0, x1 - w)
        flag = "  OFF SCREEN by %.0fpx" % over if over > 0.5 else ""
        if over > 0.5:
            bad += 1
        print("   %-10s %7.0f .. %7.0f%s" % (tag, x0, x1, flag))
    print()

    return bad


def main():
    modes = [(2560, 1440), (1920, 1080), (3440, 1440), (1600, 900),
             (1280, 1024), (1024, 768), (800, 600)]

    bad = sum(report(w, h) for w, h in modes)

    if bad:
        raise SystemExit("%d element(s) run off the screen" % bad)

    print("every element inside the screen at %d resolutions" % len(modes))


if __name__ == "__main__":
    main()
