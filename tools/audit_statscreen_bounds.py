"""Checks that every results-screen and PDA element fits the screen at 12 resolutions.

Run: python tools/audit_statscreen_bounds.py. Exit 0 = all fit, 1 = overflow.
"""
import glob
import os
import re
import sys

# E:/tmp/pylibs is a fallback only; placed first it shadows a working Pillow.
try:
    from PIL import Image
except ImportError:
    sys.path.insert(0, "E:/tmp/pylibs")
    from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
GLYPHS = os.path.join(ROOT, "graphics", "cshfont")
FONTDEFS = os.path.join(ROOT, "fontdefs.txt")
# Geometry is read from the layout sources in Addons/CUSTOM/pda:
#   layout.txt      design space and content width (PDA_Layout)
#   grid.txt        cell size
#   tabs/base.txt   cell content (integrations/arcade)
PDA = os.path.join(ROOT, "..", "pda", "pda_classes")
ARC = os.path.join(PDA, "integrations", "arcade")
LAYOUTSRC = os.path.join(PDA, "widgets", "layout.txt")
GRIDSRC = os.path.join(PDA, "widgets", "grid.txt")
TABSRC = os.path.join(PDA, "widgets", "tabs.txt")
SAVESRC = os.path.join(PDA, "screens", "savepanel.txt")
# Title bar height, which sets the content region's top.
CHROMESRC = os.path.join(PDA, "widgets", "chrome.txt")
CELLSRC = os.path.join(ARC, "tabs", "base.txt")
ARMORYSRC = os.path.join(ARC, "tabs", "armory.txt")
# CSH_Tab's two-column card constants, shared by ARMORY and EQUIPMENT.
TABBASESRC = os.path.join(ARC, "tabs", "base.txt")
NEWGAMESRC = os.path.join(PDA, "screens", "tabnewgame.txt")
PAGESRC = os.path.join(PDA, "shell", "page.txt")
GRANTSRC = os.path.join(PDA, "shell", "newgamegrants.txt")


def font_height():
    """Font.GetHeight() for CSHARCADE: the tallest glyph PNG."""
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
    """Rail destinations: PDA_Tab declarations with a non-empty Label(), as PDA_Page discovers them."""
    srcs = sorted(glob.glob(os.path.join(ARC, "tabs", "*.txt")))

    # Framework PDA_SharedTabs (tab*.txt) appear on every rail.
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
    """Pull `l.name = VALUE;` out of a source file (PDA_Layout field defaults)."""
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

# Grid cell size from the shared widget, cell content from the arcade tab.
CELL_W = const_from_source("CELL_W", GRIDSRC)
CELL_H = const_from_source("CELL_H", GRIDSRC)
BAR_W = const_from_source("BAR_W", GRIDSRC)
CELL_ART_H = const_from_source("CELL_ART_H", CELLSRC)
CELL_NAME_SCL = const_from_source("CELL_NAME_SCL", CELLSRC)
CELL_COUNT_SCL = const_from_source("CELL_COUNT_SCL", CELLSRC)

# NEW GAME worst case, measured in engine on the PB stack. CSHARCADE has no
# lowercase glyphs.
NG_NAME = "I'M TOO YOUNG TO DIE!"
NG_LINE = "THE TRUE PROJECT BRUTALITY EXPERIENCE FOR SKILLED PLAYERS."

# Heading scales (CSH_Tab.DrawHeading); the ARMORY view chip shares the title row.
TITLE_SCL = const_from_source("TITLE_SCL", PAGESRC)
TOTAL_SCL = const_from_source("TOTAL_SCL", TABBASESRC)
SUB_SCL = const_from_source("SUB_SCL", TABBASESRC)

# Minimum species-card art height, in design units.
MIN_ART = 90.0


def sw(s):
    """Font.StringWidth, in font units."""
    missing = [c for c in s if c not in ADV]
    if missing:
        raise SystemExit("no glyph for %r - the sample strings are stale"
                         % "".join(missing))
    return sum(ADV[c] for c in s)


# Widest plausible content per row.
SAMPLES = {
    "heading":   "MAP31",
    "score":     "15435940",
    "grade":     "GRADE SLAYER   PAR 26410   CLEARED 100%",
    "context":   "SET FC9B - 113 MAPS",
    "tallyname": "FRESH HORRORSPAWN",       # 18 chars, the cap in TallyNameFor
}


def report(w, h):
    # Fit-scale, mirroring DrawPage.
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

    rows.append(("scrollbar", right - barW, right - barW + 11 * u + 3 * u))

    centred("heading", SAMPLES["heading"], TITLE_SCL)
    centred("score", SAMPLES["score"], TOTAL_SCL)
    centred("grade", SAMPLES["grade"], SUB_SCL)
    from_left("context", SAMPLES["context"], 0.26)

    # Killed grid: cells tile from the column split to the right margin less
    # the gutter; the name is centred in its cell.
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

    # Card height as DrawSpecies computes it; 300*u is a pessimistic heading.
    bad += bestiary_card(u, max(120 * u, (h - 150 * u) - 300 * u))
    bad += newgame_split(u, left, right, h)
    print()

    return bad


def figure_column(u, w, left, right):
    """Checks the figure column holds its widest label plus value beside the grid."""
    # Values right-align on colSplit, as in DrawPage.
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
    """Checks the save list holds a row beside its preview (mirrors PDA_SavePanel.Layout)."""
    pic_w = const_from_source("PIC_W", SAVESRC) * u
    pic_min = const_from_source("PIC_MIN", SAVESRC) * u
    list_w = const_from_source("LIST_W", SAVESRC) * u
    row_h = const_from_source("ROW_H", SAVESRC) * u

    gap = 30 * u
    pw = min(max((right - left) * 0.32, pic_min), pic_w)
    px = right - pw
    lw = min(max(px - gap - left, 120 * u), list_w)

    # Rows use monospaced NewConsoleFont at 22 units, so width is a character
    # count. 12.2 design units per char, measured from a capture (28 chars = 353px at u=1.03).
    CHAR_W = 12.2
    need = len("Autosave 2026-11-14 17:41:02") * CHAR_W * u + 32 * u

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
    """Checks the vertical rail leaves content width and fits n * TAB_H <= DESIGN_H."""
    tab_w = const_from_source("TAB_W", TABSRC) * u
    tab_h = const_from_source("TAB_H", TABSRC) * u
    n = count_tabs()

    span = n * tab_h
    left_over = (right - left) - tab_w

    bad = 0
    flag = ""
    if left_over < 300 * u:
        flag += "  CONTENT SQUEEZED to %.0fpx" % left_over
        bad = 1

    # REG_RAIL starts at y=0 with full height, so the cap is in design units.
    room = const_from_source("DESIGN_H")
    cap = int(room // const_from_source("TAB_H", TABSRC))

    if n * const_from_source("TAB_H", TABSRC) > room:
        flag += "  RAIL OFF THE BOTTOM (%d tabs, cap %d)" % (n, cap)
        bad = 1

    print("   %-10s w %4.0f  stack %4.0f   (%d of %d tabs, %.0f for content)%s"
          % ("tab rail", tab_w, span, n, cap, left_over, flag))

    return bad


def continue_panel(w, h, u, right):
    """Checks the CONTINUE panel (REG_FOOTER, PDA_Layout.Resolve + SetFooterWidth) is on screen."""
    scl = 0.30 * u

    pw = sw("CONTINUE") * scl + 56 * u
    ph = const_from_source("FOOT_H", LAYOUTSRC) * u

    # Anchored to the content's right edge.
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
    """Checks art, name and count fit vertically in a grid cell (mirrors DrawKilled; limit CELL_H - 10)."""
    art_h = CELL_ART_H * u
    cell_h = CELL_H * u

    # Name scale after the fit clamp.
    name_scl = CELL_NAME_SCL * u
    fit = CELL_W * u * 0.92
    name_w = sw(SAMPLES["tallyname"]) * name_scl
    if name_w > fit:
        name_scl *= fit / name_w

    name_top = art_h + 4 * u
    name_bot = name_top + FONT_H * name_scl
    count_top = name_bot + 2 * u
    count_bot = count_top + FONT_H * CELL_COUNT_SCL * u

    # DrawKilled draws the cursor frame at cellY - 2, height CELL_H - 8.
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
    """Checks ARMORY's view chip stays inside the content and clear of the heading (mirrors DrawSourceChip)."""
    label = "S  DAMAGE SOURCES"

    scl = 0.26 * u
    w = 18 * u + 7 * u + sw(label) * scl
    x0 = right - w

    head_half = sw("ARMORY") * TITLE_SCL * u * 0.5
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

    # Key hint, drawn from `left` at 0.26 without fit scaling.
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
    """Checks the species card leaves MIN_ART for the monster (mirrors CSH_TabBestiary.DrawSpecies)."""
    pad = 16 * u
    scl = 0.26 * u
    lh = FONT_H * scl + 7 * u

    facts = lh + lh * 3 + lh * 0.4 + FONT_H * scl * 0.85

    # Name plus the ENVIRONMENTAL line.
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


def ng_const(name):
    return const_from_source(name, NEWGAMESRC)


def ng_col_h(rows, u):
    """PDA_TabNewGame.ColHeight: heading, rule, rows, and the +2 the grid needs."""
    return (ng_const("HEAD_H") + 8 + rows * ng_const("ROW_H") + 2) * u


def newgame_split(u, left, right, h):
    """Checks NEW GAME names and description lines fit their columns unclamped (mirrors PDA_TabNewGame)."""
    content = right - left
    side = content * ng_const("SIDE_FRAC")

    # DrawLists: EPISODE, MAP and DIFFICULTY share the rest; DrawColumn and
    # DrawRows each take their margin.
    col_w = (content - side) / NG_LIST_COLS
    name_room = col_w - 12 * u - 16 * u

    # DrawSide insets 12; START WITH rows take DrawColumn's and DrawRows' margins.
    side_in = side - 12 * u
    grant_room = side_in - 12 * u - 16 * u

    # DrawDescription wraps at the panel less its 14-unit insets.
    line_room = side_in - 28 * u

    nscale = ng_const("NAME_SCL") * u
    nw = sw(NG_NAME) * nscale
    gw = sw(NG_GRANT) * nscale
    lw = sw(NG_LINE) * 0.24 * u

    bad = 0
    flag = ""

    if nw > name_room:
        flag += "  NAME CLAMPED (%.0f into %.0f)" % (nw, name_room)
        bad += 1

    if gw > grant_room:
        flag += "  GRANT CLAMPED (%.0f into %.0f)" % (gw, grant_room)
        bad += 1

    if lw > line_room:
        flag += "  DESCRIPTION WRAPS (%.0f into %.0f)" % (lw, line_room)
        bad += 1

    print("   %-10s list %4.0f (name %4.0f)  grants %4.0f (row %4.0f)  panel %4.0f (line %4.0f)%s"
          % ("new game", name_room, nw, grant_room, gw, line_room, lw, flag))

    bad += newgame_column(u, left, right, h)

    return bad


# Worst PB description (NIGHTMARE, zmapinfo.txt via BuildBody): full lines,
# blank lines, "---" rules.
NG_BODY = (10, 2, 2)

# Worst loadout description: builtin + strip + HARDCORE, PANEL_ITEMS tags, "+ N more".
NG_LOADOUT_BODY = (12, 1, 1)

# Skills on the PB stack.
NG_SKILLS = 5

# List columns when the stack has several episodes: EPISODE, MAP, DIFFICULTY.
NG_LIST_COLS = 3

# Widest START WITH row label.
NG_GRANT = "PB WEAPON UPGRADES   OFF"


def newgame_column(u, left, right, h):
    """Checks both columns plus the LAUNCH band fit the content box (mirrors PDA_TabNewGame.Draw)."""
    # REG_CONTENT top; PDA_Page.HeaderHeight is (HEADER_BAR + 3) * u.
    header = const_from_source("HEADER_BAR", CHROMESRC) + 3
    top = (header + field_from_source("headerGap")
           + field_from_source("bandGap")) * u

    # Heading block, line for line with Draw(); the crumb at full scale.
    y = top
    y += FONT_H * const_from_source("TITLE_SCL", PAGESRC) * u + 10 * u
    y += FONT_H * ng_const("CRUMB_SCL") * u + 14 * u
    y += 18 * u

    box_h = max(0.0, (h - 150 * u) - y)
    band = (ng_const("BTN_H") + ng_const("BTN_GAP")) * u
    body_h = box_h - band

    # DIFFICULTY in full, then LOADOUT with at least one row.
    lists = (ng_col_h(NG_SKILLS, u) + ng_const("SIDE_GAP") * u
             + ng_col_h(1, u))

    # Worst description, as DrawDescription measures it; its panel caps at 0.62.
    lh = FONT_H * 0.24 * u + 5 * u
    head = FONT_H * 0.34 * u + 10 * u
    rule_h = ng_const("RULE_H") * u

    def panel(body):
        full, blank, rules = body
        return (ng_const("PANEL_T") * u + head + full * lh + blank * lh * 0.5
                + rules * rule_h + ng_const("PANEL_B") * u)

    desc = max(panel(NG_BODY), panel(NG_LOADOUT_BODY))
    cap = body_h * 0.62

    grants = (const_from_source("G_COUNT", GRANTSRC)
              + const_from_source("R_COUNT", GRANTSRC))
    side = min(desc, cap) + 14 * u + ng_col_h(grants, u)

    btn = min(right - left, ng_const("BTN_W") * u)

    bad = 0
    flag = ""

    if body_h < 0:
        flag += "  LAUNCH OFF THE BOX by %.0fpx" % -body_h
        bad += 1

    if lists > body_h:
        flag += "  LISTS CLIPPED by %.0fpx" % (lists - body_h)
        bad += 1

    if desc > cap:
        flag += "  DESCRIPTION CAPPED (%.0f into %.0f)" % (desc, cap)
        bad += 1

    if side > body_h:
        flag += "  START WITH CLIPPED by %.0fpx" % (side - body_h)
        bad += 1

    print("   %-10s body %4.0f  lists %4.0f  desc %4.0f (cap %4.0f)  side %4.0f"
          "  launch %3.0f x %3.0f%s"
          % ("ng column", body_h, lists, desc, cap, side, btn, band, flag))

    return bad


def progress_card(u, left, right):
    """Checks PROGRESS card columns fit and the grid holds one cell plus gutter (mirrors CSH_TabProgress)."""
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
        cw = min(full, 900 * u)

        if cw > full + 0.5:
            flag += "  CARD OVERRUNS by %.0fpx" % (cw - full)
            bad += 1

        print("   %-10s card %4.0f  (stacked, full %4.0f)%s"
              % ("prog card", cw, full, flag))

    return bad


def main():
    # Portrait modes stress a height-scaled design space.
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
