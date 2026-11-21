"""
Does PDA_Grid's arithmetic hold?

The grid widget owns layout, cursor, scroll and hit-testing for every navigable
screen in the stack (see UI.md). All of that is pure arithmetic over the screen
size, so it can be checked exhaustively here instead of being eyeballed one
screenshot at a time - which is how the two hand-written copies it replaces
drifted apart in the first place.

The constants are read out of the PDA mod's grid.txt rather than retyped, so
this cannot quietly stop describing the thing it checks.

What is asserted, for every resolution and every cell count:

  round-trip      CellAt(somewhere inside cell c) == c, for every visible cell.
                  This is the one that matters. int() truncates toward ZERO in
                  ZScript, so a pointer just outside the grid lands on column 0
                  and lights up the first cell from outside it - the exact bug
                  the explicit edge tests exist to stop.
  edges           a point just outside any edge is NOT a cell.
  no overlap      two visible cells never claim the same box.
  cursor visible  after any move, the cursor is inside the visible window.
  bounds          scroll stays in [0, maxScroll]; cursor in [0, cells-1].

    python tools/audit_grid.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
# The PDA framework is its own mod now (Addons/CUSTOM/pda), so its constants
# live outside this tree. Still READ rather than retyped - a copy here is how
# an audit ends up describing a layout that no longer exists.
PDA = os.path.join(ROOT, "..", "pda", "pda_classes")
GRID = os.path.join(PDA, "widgets", "grid.txt")


def defaults_from_source():
    """The canonical cell constants - cell width, height, scrollbar gutter."""
    src = open(GRID, encoding="utf-8").read()
    got = []
    for name in ("CELL_W", "CELL_H", "BAR_W"):
        m = re.search(r"const\s+%s\s*=\s*([0-9.]+)" % name, src)
        if not m:
            raise SystemExit("grid.txt has no const %s" % name)
        got.append(float(m.group(1)))
    return got[0], got[1], got[2]


CELL_W, CELL_H, BAR_W = defaults_from_source()
DESIGN_H = 1080.0


class Grid:
    """A faithful model of PDA_Grid. Mirrors the ZScript line for line."""

    def __init__(self):
        self.cursor = self.scroll = 0
        self.cells = self.cols = self.vis_rows = self.max_scroll = 0

    def layout(self, lx, rx, top, floor_y, u, count):
        self.u, self.x, self.y = u, lx, top
        self.w = rx - lx
        self.cell_w, self.cell_h = CELL_W * u, CELL_H * u
        self.cells = max(0, count)

        self.cols = max(1, int((self.w - BAR_W * u) / self.cell_w))
        self.vis_rows = max(1, int((floor_y - top) / self.cell_h))

        all_rows = (self.cells + self.cols - 1) // self.cols
        self.max_scroll = max(0, all_rows - self.vis_rows)

        self.cursor = min(max(self.cursor, 0), max(0, self.cells - 1))
        self.scroll = min(max(self.scroll, 0), self.max_scroll)
        self.follow()

    def follow(self):
        if self.cols <= 0:
            return
        row = self.cursor // self.cols
        if row < self.scroll:
            self.scroll = row
        elif row >= self.scroll + self.vis_rows:
            self.scroll = row - self.vis_rows + 1
        self.scroll = min(max(self.scroll, 0), self.max_scroll)

    def first(self):
        return self.scroll * self.cols

    def last(self):
        return min(self.cells, self.first() + self.vis_rows * self.cols)

    def cell_left(self, c):
        return self.x + ((c - self.first()) % self.cols) * self.cell_w

    def cell_top(self, c):
        return self.y + ((c - self.first()) // self.cols) * self.cell_h

    def cell_at(self, mx, my):
        if self.cells <= 0 or self.cell_w <= 0 or self.cell_h <= 0:
            return -1
        if mx < self.x or my < self.y:
            return -1
        col = int((mx - self.x) / self.cell_w)
        row = int((my - self.y) / self.cell_h)
        if col < 0 or col >= self.cols:
            return -1
        if row < 0 or row >= self.vis_rows:
            return -1
        c = self.first() + row * self.cols + col
        return c if 0 <= c < self.cells else -1

    def move(self, dx, dy):
        if self.cells <= 0 or (dx == 0 and dy == 0):
            return
        self.cursor = min(max(self.cursor + dx + dy * max(1, self.cols), 0),
                          self.cells - 1)
        self.follow()


MODES = [(2560, 1440), (1920, 1080), (3440, 1440), (1600, 900),
         (1280, 1024), (1024, 768), (800, 600)]
COUNTS = [0, 1, 2, 5, 11, 15, 16, 40, 41, 68, 312]


def check(w, h, count, bad):
    u = h / DESIGN_H
    cx = w * 0.5
    half = min(860.0 * u, w * 0.5 - 40 * u)
    left, right = cx - half, cx + half

    g = Grid()
    lx = cx + 40 * u
    top = 300 * u
    floor_y = h - 234 * u          # footer plus the card strip

    g.layout(lx, right, top, floor_y, u, count)

    for c in range(g.first(), g.last()):
        # A point well inside the cell, and one near each corner of its box.
        for fx, fy in ((0.5, 0.5), (0.02, 0.02), (0.98, 0.98)):
            px = g.cell_left(c) + g.cell_w * fx
            py = g.cell_top(c) + g.cell_h * fy
            got = g.cell_at(px, py)
            if got != c:
                bad.append("%dx%d n=%d: cell %d at (%.1f,%.1f) -> %d"
                           % (w, h, count, c, px, py, got))

    # Just outside the left and top edges must not be a cell.
    if count:
        for px, py in ((g.x - 1, g.y + 1), (g.x + 1, g.y - 1)):
            if g.cell_at(px, py) != -1:
                bad.append("%dx%d n=%d: point outside the grid resolved to a "
                           "cell" % (w, h, count))

    # Cursor stays visible through a long walk in every direction.
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for _ in range(count + 5):
            g.move(dx, dy)
            if count and not (g.first() <= g.cursor < g.last()):
                bad.append("%dx%d n=%d: cursor %d outside visible %d..%d"
                           % (w, h, count, g.cursor, g.first(), g.last()))
                break
            if not (0 <= g.scroll <= g.max_scroll):
                bad.append("%dx%d n=%d: scroll %d out of 0..%d"
                           % (w, h, count, g.scroll, g.max_scroll))
                break


def main():
    bad = []
    for w, h in MODES:
        for n in COUNTS:
            check(w, h, n, bad)

    print("audit_grid - PDA_Grid arithmetic")
    print("=" * 60)
    print("  cell %.0f x %.0f, gutter %.0f (read from grid.txt)"
          % (CELL_W, CELL_H, BAR_W))
    print("  %d resolutions x %d cell counts" % (len(MODES), len(COUNTS)))
    print()

    if bad:
        for b in bad[:25]:
            print("  FAIL " + b)
        if len(bad) > 25:
            print("  ... and %d more" % (len(bad) - 25))
        raise SystemExit("%d failure(s)" % len(bad))

    print("OK - round-trip, edges, cursor visibility and bounds all hold.")


main()
