"""Render the element icons (graphics/cshicon, plain + "H" hot frames) from Font Awesome 6 Free Solid.
Run: python tools/make_icons.py (Pillow and fontawesomefree in E:/tmp/pylibs).
The table and the renderer are pda/tools/make_icons.py (ELEMENTS, element_frames).
Font Awesome Free is CC BY 4.0 / SIL OFL 1.1; attribution is in credits.txt.
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "graphics", "cshicon")
RENDERER = os.path.join(HERE, "..", "..", "pda", "tools", "make_icons.py")


def main():
    spec = importlib.util.spec_from_file_location("pda_make_icons", RENDERER)
    icons = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(icons)

    if not os.path.isfile(icons.FA):
        raise SystemExit("Font Awesome OTF not found at %s - "
                         "pip install --target E:/tmp/pylibs fontawesomefree" % icons.FA)
    os.makedirs(OUT, exist_ok=True)
    icons.element_frames(OUT)


if __name__ == "__main__":
    main()
