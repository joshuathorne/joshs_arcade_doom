"""Print the map distances at which an element pip's number and stack bar pass their pixel thresholds.
Constants are parsed from csh_classes/feedback.txt and the generated art.
Run: python tools/audit_pip_legibility.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))
FEEDBACK = os.path.join(MOD, "csh_classes", "feedback.txt")

BASE_H = 1080.0          # statscr_base_height, SBS/sbs_base.zsc:2
TEXT_OF_ICON = 0.6       # of the icon's scale, in CSH_Effect_ElemPip.Draw


def consts():
    text = open(FEEDBACK, encoding="utf-8", errors="replace").read()
    out = {}
    for name in ("PIP_NUM_MINPX", "PIP_BAR_MINPX", "BAR_THICKNESS"):
        m = re.search(r"const\s+%s\s*=\s*([\d.]+)" % name, text)
        if not m:
            raise SystemExit("%s not found in feedback.txt" % name)
        out[name] = float(m.group(1))

    m = re.search(r"clamp\(300\.0\s*/\s*dist,\s*([\d.]+),\s*([\d.]+)\)", text)
    if not m:
        raise SystemExit("the pip scale curve changed shape - re-read Draw")
    out["SCALE_FLOOR"] = float(m.group(1))
    out["SCALE_CEIL"] = float(m.group(2))
    return out


def art_sizes():
    """Real pixel sizes of the generated icon and a digit glyph."""
    sys.path.insert(0, "E:/tmp/pylibs")
    try:
        from PIL import Image
    except ImportError:
        print("  (Pillow not importable - falling back to the shipped sizes)")
        return 72.0, 65.0
    icon = Image.open(os.path.join(MOD, "graphics", "cshicon",
                                   "csh_el_fire.png")).size[1]
    glyph = Image.open(os.path.join(MOD, "graphics", "cshfont",
                                    "CSHFN0.png")).size[1]
    return float(icon), float(glyph)


def main():
    c = consts()
    icon_px, glyph_px = art_sizes()

    def drawn(dist, pipscale, screen_h=BASE_H):
        scl = min(max(300.0 / dist, c["SCALE_FLOOR"]), c["SCALE_CEIL"]) * pipscale
        icon = icon_px * scl * (screen_h / BASE_H)
        num = glyph_px * scl * TEXT_OF_ICON * (screen_h / BASE_H)
        bar = icon * c["BAR_THICKNESS"]
        return icon, num, bar

    print("parsed from source:")
    for k in ("PIP_NUM_MINPX", "PIP_BAR_MINPX", "BAR_THICKNESS",
              "SCALE_FLOOR", "SCALE_CEIL"):
        print("    %-16s %s" % (k, c[k]))
    print("    icon art         %dpx square" % icon_px)
    print("    digit glyph      %dpx tall" % glyph_px)

    for ps in (0.5, 1.0):
        print("\ncsh_elem_pipscale = %.1f   (at 1920x1080)" % ps)
        print("    dist   icon_px  number_px  bar_px   drawn")
        for d in (200, 300, 432, 541, 650, 800, 1014, 1536):
            icon, num, bar = drawn(d, ps)
            shows = "icon"
            if num >= c["PIP_NUM_MINPX"]:
                shows += " + number"
            if bar >= c["PIP_BAR_MINPX"]:
                shows += " + bar"
            print("    %5d  %7.1f  %9.1f  %6.1f   %s" % (d, icon, num, bar, shows))

    print("\nreach by icon size - turning the icons up extends the detail,")
    print("and below ~0.35 the bar is sub-pixel and correctly never drawn:")
    print("    pipscale    bar to   number to")
    for ps in (0.3, 0.4, 0.5, 0.8, 1.0, 1.5):
        nd = bd = 0
        for d in range(100, 4097, 2):
            _, num, bar = drawn(d, ps)
            if num >= c["PIP_NUM_MINPX"]:
                nd = d
            if bar >= c["PIP_BAR_MINPX"]:
                bd = d
        print("    %8.1f  %6s  %10s"
              % (ps, bd or "never", nd or "never"))

    return 0


if __name__ == "__main__":
    sys.exit(main())
