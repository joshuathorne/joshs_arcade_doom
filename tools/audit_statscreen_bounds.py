"""
Does anything on the results screen run off the edge?

The page is laid out in a 1080-high design space scaled by u = H/1080 and
centred, so every horizontal extent is a function of the screen's aspect ratio
alone. That makes overflow a thing you can calculate instead of a thing you
notice in a screenshot three builds later - which is how the PRESS A KEY hint
shipped clipped on every aspect ratio there is.

Widths come from the real CSHARCADE glyph PNGs and the real FONTDEFS kerning,
and the geometry is read out of the files that drive the layout rather than
retyped, so this cannot quietly drift from what it is auditing.

    python tools/audit_statscreen_bounds.py
"""
import glob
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
# Every number this audit uses is READ from the file that drives the layout,
# never retyped - a local copy is how a bounds check ends up passing a layout
# it has stopped describing, which is exactly what happened to the cell name
# scale (0.22 here against a different value in the source).
#
# The PDA framework is its own mod now (Addons/CUSTOM/pda), so the geometry
# lives outside this tree and the split follows the code's own:
#
#   layout.txt  the DESIGN SPACE and the content width - PDA_Layout owns every
#               region now, and resultspage.txt, which used to hold these, is
#               down to policy overrides.
#   grid.txt    cell SIZE, which is the shared widget's
#   tabs/base.txt   cell CONTENT, which is this mod's - what it draws inside a
#               cell, which the widget has no business knowing about.
#
# THIS MOD'S DESTINATIONS LIVE IN THE PDA ARCHIVE, under integrations/arcade/,
# because a PDA_Tab subclass binds that framework at compile time and this mod
# has to load without it. The check stays here: the geometry is still this
# stack's, and this is where the bounds harness lives.
PDA = os.path.join(ROOT, "..", "pda", "pda_classes")
ARC = os.path.join(PDA, "integrations", "arcade")
LAYOUTSRC = os.path.join(PDA, "widgets", "layout.txt")
GRIDSRC = os.path.join(PDA, "widgets", "grid.txt")
TABSRC = os.path.join(PDA, "widgets", "tabs.txt")
SAVESRC = os.path.join(PDA, "screens", "savepanel.txt")
# The title bar's height, which decides where the content region starts.
CHROMESRC = os.path.join(PDA, "widgets", "chrome.txt")
CELLSRC = os.path.join(ARC, "tabs", "base.txt")
ARMORYSRC = os.path.join(ARC, "tabs", "armory.txt")
# The two-column card constants are CSH_Tab's, so ARMORY and EQUIPMENT
# cannot drift into different proportions.
TABBASESRC = os.path.join(ARC, "tabs", "base.txt")
# NEW GAME is the FRAMEWORK'S screen now, so its geometry is read from
# there. The check stays here because this is where the bounds harness
# lives and the screen is still one this stack draws.
NEWGAMESRC = os.path.join(PDA, "screens", "tabnewgame.txt")


def font_height():
    """Font.GetHeight() for CSHARCADE.

    GZDoom sets FontHeight to the tallest glyph in the font, so the PNGs are
    the authority. Needed because the grid cell now stacks two text lines under
    the art and the only thing that decides whether they fit is their height.
    """
    tallest = 0
    for name in os.listdir(GLYPHS):
        if name.lower().endswith(".png"):
            tallest = max(tallest, Image.open(os.path.join(GLYPHS, name)).height)

    if tallest == 0:
        raise SystemExit("no glyph PNGs in %s" % GLYPHS)

    return tallest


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


def count_tabs():
    """How many destinations the rail will actually have.

    DISCOVERED, not listed: PDA_Page walks AllClasses for PDA_Tab subclasses
    with a non-empty Label(), so there is no list in the source to count any
    more - this used to count `tabs.Push(` calls in the page. Counting the
    declarations the same way the engine does is the only way this stays true
    when a destination is added as a file, which is the whole point of the
    design.

    An EMPTY label is what marks a shared base rather than a destination, so
    the test here has to be the same test: a label with something in it.
    """
    srcs = sorted(glob.glob(os.path.join(ARC, "tabs", "*.txt")))

    # The framework's own PDA_SharedTabs land on every rail, so they count
    # toward the stack height too - SAVE and LOAD from tabsave.txt, SETTINGS
    # from tabsettings.txt.
    #
    # GLOBBED, not listed. This named tabsave.txt alone, and by the time the
    # count was asserted against a cap it was reporting 11 where the engine
    # reported 12 - tabsettings.txt had been added to the framework and this
    # list had not followed. The whole argument of the docstring above is that
    # a destination is found by being declared; a hand list here contradicts
    # it, so the framework's tabs are discovered the same way the mod's are.
    srcs += sorted(glob.glob(os.path.join(PDA, "**", "tab*.txt"),
                             recursive=True))

    n = 0
    for path in srcs:
        src = open(path, encoding="utf-8").read()
        n += len(re.findall(r'String\s+Label\(\)\s*\{\s*return\s+"[^"]+"', src))

    if n == 0:
        raise SystemExit("found no labelled tabs - the Label() form changed")

    return n


def const_from_source(name, path=None):
    """Pull `const NAME = VALUE;` out of a source file."""
    path = path or LAYOUTSRC
    src = open(path, encoding="utf-8").read()
    m = re.search(r"const\s+%s\s*=\s*([0-9.]+)" % name, src)
    if not m:
        raise SystemExit("%s has no const %s" % (os.path.basename(path), name))
    return float(m.group(1))


def field_from_source(name, path=None):
    """Pull `l.name = VALUE;` out of a source file.

    PDA_Layout's gaps are FIELDS, not consts - a consumer is meant to be able
    to hand the device a different canvas - so the defaults live in Default()
    as assignments. Read rather than retyped, for the same reason as every
    other number in this file.
    """
    path = path or LAYOUTSRC
    src = open(path, encoding="utf-8").read()
    m = re.search(r"\bl\.%s\s*=\s*([0-9.]+)" % name, src)
    if not m:
        raise SystemExit("%s has no field %s" % (os.path.basename(path), name))
    return float(m.group(1))


ADV = load_font()
FONT_H = font_height()
DESIGN_H = const_from_source("DESIGN_H")
DESIGN_W = const_from_source("DESIGN_W")
HALF_W = const_from_source("HALF_W")

# The killed grid's cell geometry, read from the file rather than retyped here.
# These used to be local copies, and the name scale had already drifted from
# 0.22 to a different value in statscreen.txt without this audit noticing -
# which is the failure mode where a bounds check keeps passing a layout it has
# stopped describing.
# Cell SIZE from the shared widget, cell CONTENT from the screen - the same
# split the code makes, so this audit cannot be reading one file while the
# layout is driven by another.
CELL_W = const_from_source("CELL_W", GRIDSRC)
CELL_H = const_from_source("CELL_H", GRIDSRC)
BAR_W = const_from_source("BAR_W", GRIDSRC)
CELL_ART_H = const_from_source("CELL_ART_H", CELLSRC)
CELL_NAME_SCL = const_from_source("CELL_NAME_SCL", CELLSRC)
CELL_COUNT_SCL = const_from_source("CELL_COUNT_SCL", CELLSRC)

# The worst case NEW GAME has to fit, measured in engine on the PB stack:
# the longest skill name and the longest line of MAPINFO description.
# Uppercase because CSHARCADE has no lowercase glyphs.
NG_NAME = "I'M TOO YOUNG TO DIE!"
NG_LINE = "THE TRUE PROJECT BRUTALITY EXPERIENCE FOR SKILLED PLAYERS."

# ARMORY's heading scale, which the view chip shares a row with.
HEAD_S = const_from_source("HEAD_S", TABBASESRC)

# The least art height a species card may give the monster, in design
# units. Below this the preview is a smear and the card would be
# better off saying nothing.
MIN_ART = 90.0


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
    "context":   "SET FC9B - 113 MAPS",
    "tallyname": "FRESH HORRORSPAWN",       # 18 chars, the cap in TallyNameFor
}


def report(w, h):
    # Fit-scale, mirroring DrawPage - see the comment on `u` there.
    u = min(h / DESIGN_H, w / DESIGN_W)
    cx = w * 0.5
    half = min(HALF_W * u, w * 0.5 - 40 * u)
    left, right = cx - half, cx + half

    barW = BAR_W * u       # scrollbar gutter, reserved whether drawn or not
    cellW = CELL_W * u

    rows = []

    def centred(tag, s, scl):
        half_w = sw(s) * scl * u * 0.5
        rows.append((tag, cx - half_w, cx + half_w))

    def from_left(tag, s, scl, x=None):
        x = left if x is None else x
        rows.append((tag, x, x + sw(s) * scl * u))

    # The scrollbar lives in the reserved gutter at the right margin.
    rows.append(("scrollbar", right - barW, right - barW + 11 * u + 3 * u))

    centred("heading", SAMPLES["heading"], 0.44)
    centred("score", SAMPLES["score"], 1.15)
    centred("grade", SAMPLES["grade"], 0.40)
    from_left("context", SAMPLES["context"], 0.26)

    # The killed grid: cells tile from the column split to the right margin,
    # less the scrollbar gutter, and the fallback name is centred in its cell.
    lx = cx + 40 * u
    cols = max(1, int((right - lx - barW) / cellW))
    last_mid = lx + (cols - 1) * cellW + cellW * 0.5

    name_scl = CELL_NAME_SCL * u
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

    bad += cell_stack(u)
    bad += continue_panel(w, h, u, right)
    bad += tab_rail(u, left, right)
    bad += save_panel(u, h, left, right)
    bad += figure_column(u, w, left, right)
    bad += progress_card(u, left, right)
    bad += armory_chip(u, left, right)

    # The card's own height, as DrawSpecies computes it: the content
    # floor less where the heading left off. 300*u is a generous
    # heading; the real one is shorter, so this is the pessimistic
    # case.
    bad += bestiary_card(u, max(120 * u, (h - 150 * u) - 300 * u))
    bad += newgame_split(u, left, right, h)
    print()

    return bad


def figure_column(u, w, left, right):
    """Is there still room for the LABEL + VALUE column beside the grid?

    Overflow is not the only way a layout dies. This page is two columns -
    figures left, monster grid right - and that split assumes a landscape
    screen. Nothing runs off the edge in portrait; the figure column simply
    collapses to less than the width of its own widest row, and the labels
    draw straight through the values.

    So this measures what the column NEEDS against what it has. The need is
    the widest label plus the widest value, because the values are
    right-aligned to colSplit and the labels start at left.
    """
    # Mirrors DrawPage: the values are right-aligned on this line.
    cx = w * 0.5
    col_split = cx - 40 * u
    scl = 0.34 * u          # rowScl before leftFit squeezes it

    label = sw("DAMAGE DENIED") * scl
    value = sw("556X45MM 199") * scl
    need = label + value + 20 * u

    have = col_split - left
    short = max(0.0, need - have)

    flag = "  COLUMN COLLAPSED - needs %.0f, has %.0f" % (need, have)         if short > 0.5 else ""

    print("   %-10s need %5.0f  have %5.0f%s" % ("figures", need, have, flag))

    return 1 if short > 0.5 else 0


def save_panel(u, h, left, right):
    """Does the save screen's list still hold a row, beside its preview?

    Two columns like the results page, and the same failure mode: nothing runs
    off the edge, the LIST collapses. The preview is clamped between a floor
    and a ceiling, so on a narrow screen it takes its floor and the list pays
    for it - which is the case worth measuring.

    Geometry mirrors PDA_SavePanel.Layout.
    """
    pic_w = const_from_source("PIC_W", SAVESRC) * u
    pic_min = const_from_source("PIC_MIN", SAVESRC) * u
    list_w = const_from_source("LIST_W", SAVESRC) * u
    row_h = const_from_source("ROW_H", SAVESRC) * u

    gap = 30 * u
    pw = min(max((right - left) * 0.32, pic_min), pic_w)
    px = right - pw
    lw = min(max(px - gap - left, 120 * u), list_w)

    # A row is NewConsoleFont at 22 design units, inset by the panel pad.
    #
    # Measured by CHARACTER COUNT, not by sw(): that sweeps CSHARCADE, which
    # has no lowercase at all - it returned "no glyph for 'utosave'" and the
    # whole measurement with it. NewConsoleFont is monospaced, so a count is
    # the right measurement anyway. The advance was read off a capture:
    # "Autosave 2026-11-14 17:41:02", 28 characters, spanned 353px at u=1.03
    # with a 22-unit cell, which is 12.2 design units each.
    CHAR_W = 12.2
    need = len("Autosave 2026-11-14 17:41:02") * CHAR_W * u + 32 * u

    # The list's own floor, which the notice line under it has to clear too.
    lh = (h - 170 * u) - 0

    bad = 0
    flag = ""
    if lw < need:
        flag += "  LIST SHORT by %.0fpx" % (need - lw)
        bad = 1
    if lh < row_h * 3:
        flag += "  LIST TOO SHALLOW (%.0fpx, %.0f per row)" % (lh, row_h)
        bad = 1

    print("   %-10s list %4.0f (needs %4.0f)  preview %4.0f%s"
          % ("save", lw, need, pw, flag))

    return bad


def tab_rail(u, left, right):
    """Does the rail leave enough room for the content beside it?

    It used to run horizontally across the top, and seven destinations did not
    fit - this check measured the overrun at 57px on 1280x1024, which is why it
    is vertical now. A vertical rail eats width rather than running out of it,
    so the first question is "is there still a page next to it".

    BUT IT CAN RUN OFF THE BOTTOM, and the docstring here used to claim it
    could not "no matter how many destinations it grows". That is wrong and the
    arithmetic says where: PDA_Layout puts REG_RAIL at y=0 with the full screen
    height, so the stack is n * TAB_H * u against H, and u is at most H/1080.
    The rail therefore fits exactly while n * TAB_H <= 1080 - seventeen
    labelled destinations - and the eighteenth falls off the bottom at every
    resolution at once. Twelve today.
    """
    tab_w = const_from_source("TAB_W", TABSRC) * u
    tab_h = const_from_source("TAB_H", TABSRC) * u
    n = count_tabs()

    # Vertical now, so WIDTH is one tab and HEIGHT is all of them. The rail
    # eats into the content, so what matters is that enough is left over for
    # the figure column beside it.
    span = n * tab_h
    left_over = (right - left) - tab_w

    bad = 0
    flag = ""
    if left_over < 300 * u:
        flag += "  CONTENT SQUEEZED to %.0fpx" % left_over
        bad = 1

    # The rail starts at y=0 (PDA_Layout REG_RAIL), so the whole screen height
    # is the budget. Expressed in DESIGN units rather than pixels because the
    # limit is a property of the design space, not of one resolution.
    room = const_from_source("DESIGN_H")
    cap = int(room // const_from_source("TAB_H", TABSRC))

    if n * const_from_source("TAB_H", TABSRC) > room:
        flag += "  RAIL OFF THE BOTTOM (%d tabs, cap %d)" % (n, cap)
        bad = 1

    print("   %-10s w %4.0f  stack %4.0f   (%d of %d tabs, %.0f for content)%s"
          % ("tab rail", tab_w, span, n, cap, left_over, flag))

    return bad


def continue_panel(w, h, u, right):
    """Does the CONTINUE panel fit on screen?

    It is the one way out of the results page, so it running off the bottom or
    the right is not a cosmetic fault - it is a page the player cannot leave
    with the mouse. Anchored up from the bottom edge and sized from the font,
    so like everything else here its extent is a function of the screen alone.

    Geometry mirrors PDA_Layout.Resolve plus SetFooterWidth, which is where it
    lives now - the panel is REG_FOOTER, a named region like every other, and
    its width is the one a component hands back because it depends on a string
    the layout cannot measure.
    """
    scl = 0.30 * u

    pw = sw("CONTINUE") * scl + 56 * u
    ph = const_from_source("FOOT_H", LAYOUTSRC) * u

    # Against the CONTENT's right edge rather than the screen's, so it moves
    # with the rail and with the content width.
    x0 = right - pw
    y0 = h - const_from_source("FOOT_INSET", LAYOUTSRC) * u - ph

    bad = 0
    over_r = max(0.0, (x0 + pw) - w)
    over_b = max(0.0, (y0 + ph) - h)
    flag = ""
    if over_r > 0.5:
        flag += "  OFF RIGHT by %.0fpx" % over_r
    if over_b > 0.5:
        flag += "  OFF BOTTOM by %.0fpx" % over_b
    if flag:
        bad += 1

    print("   %-10s %7.0f .. %7.0f   y %.0f .. %.0f (screen %d)%s"
          % ("continue", x0, x0 + pw, y0, y0 + ph, h, flag))

    return bad


def cell_stack(u):
    """Do the art, name and count fit INSIDE one grid cell, vertically?

    Horizontal overflow was the only thing this audit ever modelled, which left
    the whole vertical axis of a cell unchecked - and the cell is where two text
    lines now have to share whatever the art slot does not take. A name line
    that overruns does not go off screen; it goes through the count, or through
    the top of the cell below, which is the collision class that shipped once
    already (SET AVERAGE drawn over HIT ZONES).

    Geometry mirrors DrawKilled: art occupies CELL_ART_H from the cell top and
    is anchored centre-bottom at that line, the name sits 4 units below it, and
    the count sits 2 units below the name. The cursor frame is drawn at
    cellY - 2 with height CELL_H - 8, so the last thing a cell may paint is
    CELL_H - 10 from its own top.
    """
    art_h = CELL_ART_H * u
    cell_h = CELL_H * u

    # The name scale after the fit clamp, which is what actually gets drawn.
    name_scl = CELL_NAME_SCL * u
    fit = CELL_W * u * 0.92
    name_w = sw(SAMPLES["tallyname"]) * name_scl
    if name_w > fit:
        name_scl *= fit / name_w

    name_top = art_h + 4 * u
    name_bot = name_top + FONT_H * name_scl
    count_top = name_bot + 2 * u
    count_bot = count_top + FONT_H * CELL_COUNT_SCL * u

    frame_bot = cell_h - 10 * u

    bad = 0
    for tag, y0, y1 in (("cell name", name_top, name_bot),
                        ("cell count", count_top, count_bot)):
        over = max(0.0, y1 - frame_bot)
        flag = "  OVERRUNS CELL by %.0fpx" % over if over > 0.5 else ""
        if over > 0.5:
            bad += 1
        print("   %-10s %7.0f .. %7.0f  (cell %.0f, frame %.0f)%s"
              % (tag, y0, y1, cell_h, frame_bot, flag))

    return bad


def armory_chip(u, left, right):
    """Does ARMORY's view chip fit beside its heading?

    Geometry mirrors CSH_TabArmory.DrawSourceChip and the heading above it:

        srcW = 18*u + 7*u + sw(label)*0.26*u
        srcX = right - srcW

    Two ways it can go wrong, and the chip is the only control that reaches
    SOURCES, so both of them are the view becoming unreachable rather than
    merely untidy:

        it runs past the content's left edge on a narrow screen, or
        it runs under the CENTRED heading, which is drawn second and wins.

    The heading is "ARMORY" at HEAD_S, read from the source.
    """
    label = "S  DAMAGE SOURCES"

    scl = 0.26 * u
    w = 18 * u + 7 * u + sw(label) * scl
    x0 = right - w

    head_half = sw("ARMORY") * HEAD_S * u * 0.5
    cx = (left + right) * 0.5

    bad = 0
    flag = ""

    if x0 < left - 0.5:
        flag += "  CHIP OVERRUNS CONTENT by %.0fpx" % (left - x0)
        bad += 1

    if x0 < cx + head_half + 0.5:
        flag += "  CHIP UNDER HEADING by %.0fpx" % (cx + head_half - x0)
        bad += 1

    print("   %-10s %7.0f .. %7.0f  (heading ends %.0f)%s"
          % ("arm chip", x0, right, cx + head_half, flag))

    # The key hint on the same destination, which grew when the wheel moved
    # to the shelf and V took over the view strip. Drawn from `left` at
    # 0.26, unscaled - it does not shrink to fit, so if it does not fit it
    # is simply cut off.
    hint = ("ARROWS WHEEL OR CLICK  PICK A WEAPON"
            "     V  VIEW     S  DAMAGE SOURCES")

    hw = sw(hint) * 0.26 * u
    flag = ""

    if left + hw > right + 0.5:
        flag = "  HINT OVERRUNS by %.0fpx" % (left + hw - right)
        bad += 1

    print("   %-10s %7.0f .. %7.0f%s" % ("arm hint", left, left + hw, flag))

    return bad


def bestiary_card(u, h):
    """Does the species card leave the monster any room?

    Mirrors CSH_TabBestiary.DrawSpecies:

        scl     = 0.26*u                lh = FONT_H*scl + 7*u
        factsH  = lh + 3*lh + lh*0.4 + FONT_H*scl*0.85     (a full row)
        nameH   = FONT_H*0.34*u + 4*u   (+ an ENVIRONMENTAL line)
        availH  = (h - pad - factsH) - pad - 8*u

    `h` is the card's own height, which DrawSpecies takes as
    max(120*u, floorY - y). The floor is the worst case and the one worth
    checking, because a tall heading is what makes a card short.
    """
    pad = 16 * u
    scl = 0.26 * u
    lh = FONT_H * scl + 7 * u

    facts = lh + lh * 3 + lh * 0.4 + FONT_H * scl * 0.85

    # The name, plus the ENVIRONMENTAL line a hazard adds - the taller case.
    name = FONT_H * 0.34 * u + 4 * u + FONT_H * 0.20 * u + 4 * u

    avail = (h - pad - facts) - pad - 8 * u
    art = avail - name

    bad = 0
    flag = ""

    if art < MIN_ART * u:
        flag = "  MONSTER SQUEEZED to %.0fpx (wants %.0f)" % (art, MIN_ART * u)
        bad = 1

    print("   %-10s h %4.0f  facts %4.0f  name %3.0f  art %4.0f%s"
          % ("bestiary", h, facts, name, art, flag))

    return bad


def newgame_split(u, left, right, h):
    """Do the difficulty options, their description and the launch block fit?

    Mirrors CSH_TabNewGame: the column splits LIST_FRAC to the options and the
    rest to the description, neither side wraps, and the description column
    now gives its bottom strip to the readout and the LAUNCH button.

    Both text samples are MEASURED IN ENGINE, not invented: on the PB stack
    the longest skill name is 21 characters and the longest MustConfirmText
    line is 59. Uppercase because CSHARCADE has no lowercase glyphs.

    Two failures this catches. The list clamping its own text back down -
    which is what "make them larger" was asked to fix, and would undo itself
    silently if the fraction or the scale moved. And the description no longer
    fitting above the launch block: it hugs its content, so growing the button
    does not make it look cramped, it makes it CLIP.
    """
    frac = const_from_source("LIST_FRAC", NEWGAMESRC)
    nscale = const_from_source("NAME_SCL", NEWGAMESRC)

    content = right - left
    listw = content * frac - 16 * u
    panelw = content * (1 - frac) - 28 * u

    nw = sw(NG_NAME) * nscale * u
    lw = sw(NG_LINE) * 0.24 * u

    bad = 0
    flag = ""

    if nw > listw:
        flag += "  NAME CLAMPED (%.0f into %.0f)" % (nw, listw)
        bad += 1

    if lw > panelw:
        flag += "  DESCRIPTION OVERRUNS by %.0fpx" % (lw - panelw)
        bad += 1

    print("   %-10s list %4.0f (name %4.0f)  panel %4.0f (line %4.0f)%s"
          % ("new game", listw, nw, panelw, lw, flag))

    bad += newgame_column(u, left, right, h)

    return bad


# The worst description on the PB stack, as (full lines, blanks, rules) -
# measured 2026-11-17 against zmapinfo.txt by walking BuildBody: NIGHTMARE is
# 10 full lines (8 of blurb, 2 figures), 2 blank lines and 2 "---" rules.
# I'm Too Young To Die! is the runner-up at 9/3/2, and it is the longest only
# in line COUNT, not height, because a blank costs half a line.
NG_BODY = (10, 2, 2)

# The NOTES over the button, at their worst: the episode's own name and an
# author line. Neither is drawn on stock Doom 2 - the episode is dropped when
# the pack name already contains it, and DOOM2.WAD declares no author - and
# the pack and the start map are the title bar's, so this is the squeeze
# rather than the usual case.
NG_TGT_ROWS = 2

# Skills on the PB stack, measured: baby, easy, normal, hard, HELL.
NG_SKILLS = 5

# The header's own worst case: the pack line, drawn at PACK_SCL across the
# whole content width. Measured on the live stack - the IWAD's own title out
# of iwadinfo.txt - and uppercase because CSHARCADE has no lowercase glyphs.
NG_PACK = "DOOM 2: HELL ON EARTH" 


def newgame_column(u, left, right, h):
    """Do the two columns and the launch block under them all fit?

    CSH_TabNewGame stops its columns at the taller of the WORST description
    and the whole skill list - never at the current one - so the button
    underneath cannot move when the cursor does. The content box's budget is
    therefore

        max(tallest panel, ROW_H * skills) + BTN_GAP + (notes + gap + button)

    and the failure is not a cramped screen: the panel hugs its content
    (DrawPanel takes min(PanelH, box.h)), so running out of room cuts the
    description off mid-sentence at the bottom of the box.

    Everything here is read from the files that drive it: the content region's
    top out of PDA_Layout and PDA_Chrome, the block's parts out of the tab.
    """
    rule_h = const_from_source("RULE_H", NEWGAMESRC)
    panel_t = const_from_source("PANEL_T", NEWGAMESRC)
    panel_b = const_from_source("PANEL_B", NEWGAMESRC)
    btn_h = const_from_source("BTN_H", NEWGAMESRC)
    btn_w = const_from_source("BTN_W", NEWGAMESRC)
    btn_gap = const_from_source("BTN_GAP", NEWGAMESRC)
    tgt_line = const_from_source("TGT_LINE", NEWGAMESRC)
    frac = const_from_source("LIST_FRAC", NEWGAMESRC)

    # REG_CONTENT's top: the title bar, the air under it, and the band gap.
    # PDA_Page.HeaderHeight is (HEADER_BAR + 3) * u.
    header = const_from_source("HEADER_BAR", CHROMESRC) + 3
    top = (header + field_from_source("headerGap")
           + field_from_source("bandGap")) * u

    # The tab's own heading block, line for line with Draw().
    y = top
    title_scl = const_from_source("TITLE_SCL", NEWGAMESRC)
    pack_scl = const_from_source("PACK_SCL", NEWGAMESRC)
    map_scl = const_from_source("TGT_MAP_SCL", NEWGAMESRC)
    instruct_scl = const_from_source("INSTRUCT_SCL", NEWGAMESRC)

    y += FONT_H * title_scl * u + 10 * u      # NEW GAME
    y += FONT_H * pack_scl * u + 4 * u        # the pack
    y += FONT_H * map_scl * u + 4 * u         # the start map
    y += 8 * u                                # DrawTarget's tail
    y += FONT_H * instruct_scl * u + 14 * u   # CHOOSE A DIFFICULTY
    y += 18 * u                              # the rule, and the air under it

    box_h = max(0.0, (h - 150 * u) - y)
    panel_w = (right - left) * (1 - frac) - 16 * u

    # The launch block, as ActionH builds it.
    act = NG_TGT_ROWS * (FONT_H * tgt_line * u + 4 * u)
    act += btn_gap * u + btn_h * u

    # What the worst description wants, as PanelH measures it.
    full, blank, rules = NG_BODY
    lh = FONT_H * 0.24 * u + 5 * u
    body = full * lh + blank * lh * 0.5 + rules * rule_h * u
    want = panel_t * u + body + panel_b * u

    # The list beside it: five skills on the PB stack, measured.
    rows = const_from_source("ROW_H", NEWGAMESRC) * NG_SKILLS * u

    need = max(want, rows) + btn_gap * u + act

    # The pack line is centred across the content and clamps rather than
    # overruns, so what this checks is whether it had to.
    pack_w = sw(NG_PACK) * pack_scl * u
    pack_fit = right - left

    bad = 0
    flag = ""

    if pack_w > pack_fit:
        flag += "  PACK CLAMPED (%.0f into %.0f)" % (pack_w, pack_fit)
        bad += 1

    if need > box_h:
        flag += "  COLUMNS CLIPPED by %.0fpx" % (need - box_h)
        bad += 1

    print("   %-10s box %4.0f  worst desc %4.0f  list %4.0f  launch %4.0f"
          "  need %4.0f  button %4.0f%s"
          % ("ng column", box_h, want, rows, act, need,
             min(panel_w, btn_w * u), flag))

    return bad


def progress_card(u, left, right):
    """Do the PROGRESS card's two columns fit inside the content rect?

    Geometry mirrors CSH_TabProgress.DrawCardBody and Killed():

        full   = right - left
        twoCol = full >= 1500*u
        cw     = min(full*0.52, 900*u)   when two columns
        x0     = left
        gx     = x0 + cw + 24*u
        gr     = right

    A grid column narrower than one cell plus the scrollbar gutter cannot
    draw a single monster, which is the failure that looks like "the grid is
    missing" rather than like a layout fault.
    """
    full = right - left
    two_col = full >= 1500 * u

    bad = 0
    flag = ""

    if two_col:
        cw = min(full * 0.52, 900 * u)
        gx = left + cw + 24 * u
        gw = right - gx

        need = CELL_W * u + BAR_W * u

        if gx + gw > right + 0.5:
            flag += "  COLUMNS OVERRUN by %.0fpx" % (gx + gw - right)
            bad += 1

        if gw < need:
            flag += "  GRID COLUMN TOO NARROW (%.0f, needs %.0f)" % (gw, need)
            bad += 1

        cols = int(gw / (CELL_W * u)) if CELL_W * u > 0 else 0

        print("   %-10s card %4.0f  grid %4.0f (%d cols)%s"
              % ("prog card", cw, gw, cols, flag))
    else:
        # Stacked. The only way to overrun is a card wider than the content.
        cw = min(full, 900 * u)

        if cw > full + 0.5:
            flag += "  CARD OVERRUNS by %.0fpx" % (cw - full)
            bad += 1

        print("   %-10s card %4.0f  (stacked, full %4.0f)%s"
              % ("prog card", cw, full, flag))

    return bad


def main():
    # The shapes people actually run Doom in, not just the polite ones.
    # Touchscreen ports and handhelds are real, and PORTRAIT is the case that
    # breaks a design space scaled by HEIGHT: u grows while the width stays
    # small, so everything is drawn BIG on a narrow screen.
    modes = [
        (2560, 1440), (1920, 1080), (1600, 900), (1280, 720),
        (1280, 1024), (1024, 768), (800, 600), (640, 480),
        (3440, 1440),        # ultrawide
        (2560, 1080),        # 21:9
        (1080, 1920),        # phone, portrait
        (1200, 1920),        # tablet, portrait
    ]

    bad = sum(report(w, h) for w, h in modes)

    if bad:
        raise SystemExit("%d element(s) run off the screen" % bad)

    print("every element inside the screen at %d resolutions" % len(modes))


if __name__ == "__main__":
    main()
