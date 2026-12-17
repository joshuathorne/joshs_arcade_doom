"""A theme's renderer: a module with the hooks below, which the four art generators draw every set through. The
arcade's own sets (BUILTIN) have theirs in tools/themes/ beside this file and write into the arcade, or into --root
when a run names one; a theme module's sets have theirs in <root>/tools/themes/<set>.py and write into <root>. Every
hook takes G, the calling generator module, for its constants and helpers: CANVAS, BAND_W, BAND_H (make_callouts);
mc, the make_callouts module, and WORD_BAND_H (make_comic); SUFFIX, char -> lump suffix (make_font); signed, cover,
nine_ready (make_themeart).

    WORDS = {"csh_knife": "BLADE!"}             callout words the theme renames (optional); the set's Service names
                                                  the same in its words role (check_words)
    BANGS = 2                                     "!" count on a word that has one (optional, default 2)
    def callout(G, name, word, col)            -> RGBA image, G.CANVAS square, the word inside the band
    def comic(G, text, fill, name)             -> RGBA image, G.mc.CANVAS square, the word inside the band
    FACE = ("FONTNAME", "PFX4"); SPACE = 30       FONTDEFS face and its 4-letter lump prefix; space width
    KERNING = 0; CURSOR = False                   FONTDEFS kerning; CURSOR adds "_", the decode=type cursor (optional)
    INKS = ("RangeA", "RangeB")                   textcolo.txt ranges the font sheet also draws in (optional)
    def glyph(G, ch)                           -> (L, A) numpy arrays: luminance and alpha, 65 pixels tall
    def icon(G, fa, name, cp, fill, hot)       -> RGBA image of an element icon (fa: Font Awesome geometry)
    def plate(G, name, w, h, ins, scale)       -> RGBA image of a nine-slice plate with insets `ins`
"""
import importlib.util
import io
import os
import re

# The arcade's own sets, drawn by the renderers in OWN.
BUILTIN = ("facet", "ghost", "praetor")
OWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "themes")
SERVICES = os.path.join(os.path.dirname(os.path.dirname(OWN)), "csh_classes", "themeservice.txt")


def service_words(root, name):
    """The words role of the Service whose roles name set=`name`, as {callout: WORD}; {} without one. The arcade's
    own Services are in csh_classes/themeservice.txt, a module's under <root>/zscript/."""
    if name in BUILTIN:
        files = [SERVICES]
    else:
        files = [os.path.join(d, f) for d, _, fs in os.walk(os.path.join(root or "", "zscript")) for f in sorted(fs)]
    for path in files:
        for block in re.split(r"(?m)^class\s", io.open(path, encoding="utf-8", errors="replace").read()):
            if re.search(r"set=%s[|\"]" % re.escape(name), block):
                m = re.search(r"words=([^|\"]*)", block)
                return dict(p.split(":", 1) for p in m.group(1).split(",")) if m else {}
    return {}


def check_words(root, name, P):
    """Exit when renderer P's WORDS and its Service's words role differ: the art draws WORDS, and the arcade's SKILLS
    pages name each callout by the role (CSH_Theme.Word)."""
    drawn = {k: v.rstrip("!") for k, v in getattr(P, "WORDS", {}).items()}
    said = service_words(root, name)
    if drawn != said:
        raise SystemExit("set %s: the renderer's WORDS draw %s, its Service's words role says %s" % (name, drawn, said))


def load(root, name):
    """The renderer module for set `name`: the arcade's own, or one under `root`; None when there is none."""
    if name in BUILTIN:
        path = os.path.join(OWN, name + ".py")
    elif root:
        path = os.path.join(root, "tools", "themes", name + ".py")
    else:
        return None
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
    """Exit with a message when `name` is neither the arcade's own nor a renderer under `root`."""
    if name == "all" or load(root, name):
        return
    raise SystemExit("no set %r: not one of %s, and no %s" % (
        name, ", ".join(BUILTIN), os.path.join(root or "<--root>", "tools", "themes", name + ".py")))


def sets(root, choice):
    """The sets a run writes: one by name, or for "all" the arcade's own (no --root) or every renderer
    under --root's tools/themes/."""
    if not choice:
        return ()
    if choice != "all":
        need(root, choice)
        return (choice,)
    return names(root) if root else BUILTIN
