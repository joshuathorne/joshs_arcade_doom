"""A theme module's renderer: <root>/tools/themes/<set>.py, loaded by the four art generators when a run names
--root and a set they do not draw themselves. Every hook takes G, the calling generator module, for its
constants and helpers (CANVAS, BAND_W, BAND_H, noise, dilate, rgba, _themes).

    WORDS = {"csh_knife": "BLADE!"}             callout words the theme renames (optional)
    BANGS = 2                                     "!" count on a word that has one (optional, default 2)
    def callout(G, name, word, col)            -> RGBA image, G.CANVAS square, the word inside the band
    def comic(G, text, fill, name)             -> RGBA image, G.mc.CANVAS square, the word inside the band (G: make_comic;
                                                  G.mc is make_callouts, G.WORD_BAND_H the band height)
    FACE = ("FONTNAME", "PFX4"); SPACE = 30       FONTDEFS face and its 4-letter lump prefix; space width
    def glyph(G, ch)                           -> (L, A) numpy arrays: luminance and alpha, 65 pixels tall
    def icon(G, fa, name, cp, fill, hot)       -> RGBA image of an element icon (fa: Font Awesome geometry)
    def hit(G)                                 -> RGBA image, G.HIT square
    def plate(G, name, w, h, ins, scale)       -> RGBA image of a nine-slice plate with insets `ins`
"""
import importlib.util
import os

BUILTIN = ("hexen", "bloom", "ghost", "phosphor")


def load(root, name):
    """The renderer module for set `name` under `root`, or None."""
    if not root or name in BUILTIN:
        return None
    path = os.path.join(root, "tools", "themes", name + ".py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("arcade_theme_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def names(root):
    """Every set a root's tools/themes/ offers."""
    d = os.path.join(root or "", "tools", "themes")
    if not root or not os.path.isdir(d):
        return ()
    return tuple(sorted(f[:-3] for f in os.listdir(d) if f.endswith(".py") and not f.startswith("_")))


def need(root, name):
    """Exit with a message when `name` is neither built in nor a renderer under `root`."""
    if name in BUILTIN or name == "all" or load(root, name):
        return
    raise SystemExit("no set %r: not built in, and no %s" % (
        name, os.path.join(root or "<--root>", "tools", "themes", name + ".py")))


# The sets the arcade's own tree carries; Ghost and Phosphor are drawn here but live in ../arcade_themes.
ARCADE_SETS = ("hexen", "bloom")
MODULE_SETS = ("ghost", "phosphor")


def sets(root, choice):
    """The sets a run writes: one by name, or for "all" the arcade's own (no --root) or a module's
    (--root: Ghost and Phosphor when it is arcade_themes, then every renderer under its tools/themes/)."""
    if not choice:
        return ()
    if choice != "all":
        need(root, choice)
        return (choice,)
    if not root:
        return ARCADE_SETS
    own = MODULE_SETS if os.path.basename(os.path.normpath(root)) == "arcade_themes" else ()
    return own + names(root)
