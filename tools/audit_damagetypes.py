"""Checks every PB damage type (DamageType props, Death.* labels, DamageMobj/A_Die args) against CSH_Elements.Classify and language.txt DamNums colors.
Run: python tools/audit_damagetypes.py [path-to-Project_Brutality]
Exit 0 when clean, 1 on a color mismatch or an uncolored element.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))
PB_DEFAULT = r"E:/M.Doom/Repos/Project_Brutality"

ELEMENTS = os.path.join(MOD, "csh_classes", "elements.txt")
LANGUAGE = os.path.join(MOD, "language.txt")

SRC_EXT = (".txt", ".zs", ".zsc", ".dec", ".zc")


# PB vocabulary
def pb_damage_types(root):
    """Every damage-type spelling Project Brutality produces or routes on."""
    prop = re.compile(r'damagetype\s+"?([A-Za-z_]+)"?', re.I)
    state = re.compile(r'\b[xX]?[dD]eath\.([A-Za-z_]+)')
    call = re.compile(r'(?:damagemobj|A_Die)\s*\([^)]*?["\']([A-Za-z_]+)["\']\s*\)', re.I)

    found = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for fn in filenames:
            if not fn.lower().endswith(SRC_EXT):
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                continue
            # Commented-out code produces nothing (PBX's ShoulderCannon.zs keeps a `// DamageType GloryFire;`).
            text = re.sub(r"(?s)/\*.*?\*/", "", re.sub(r"//[^\n]*", "", text))
            for rx in (prop, state, call):
                for m in rx.finditer(text):
                    found.add(m.group(1).lower())

    found.discard("none")
    return sorted(found)


# The mod's tables, parsed from csh_classes/elements.txt and language.txt
def parse_classify(path):
    """Returns (exact: lowercased name -> element, stems: ordered [(element, needles, exacts)]) from CSH_Elements.Classify."""
    text = open(path, encoding="utf-8").read()

    body = text.split("clearscope static int Classify(Name damageType)", 1)
    if len(body) < 2:
        raise SystemExit("Classify not found in %s" % path)
    # The method ends at the first brace at the class's member indent; the switch and ifs close deeper. Read past
    # it and the needles of the members below (IsConcussive's heavy blows) attach to a later return.
    body = re.split(r"\n\t\}[ \t]*\r?\n", body[1], maxsplit=1)[0]
    if "return -1;" not in body.split("String d = String.Format", 1)[-1]:
        raise SystemExit("Classify's end not found - the shape of it changed")

    # Name switch: case labels accumulate until a return names the element.
    exact = {}
    pending = []
    for line in body.splitlines():
        for m in re.finditer(r"case '([A-Za-z_]+)'", line):
            pending.append(m.group(1).lower())
        m = re.search(r"return (CSH_EL_[A-Z]+);", line)
        if m and pending:
            for name in pending:
                exact[name] = m.group(1)
            pending = []
        if "String d = String.Format" in line:
            break

    # Substring fall-through, in source order.
    tail = body.split("String d = String.Format", 1)[1]
    stems = []
    needles, exacts = [], []
    for line in tail.splitlines():
        needles += re.findall(r'd\.IndexOf\("([a-z]+)"\)', line)
        exacts += re.findall(r'd == "([a-z]+)"', line)
        m = re.search(r"return (CSH_EL_[A-Z]+);", line)
        if m and (needles or exacts):
            stems.append((m.group(1), needles, exacts))
            needles, exacts = [], []

    if not exact or not stems:
        raise SystemExit("failed to parse Classify - the shape of it changed")
    return exact, stems


def classify(d, exact, stems):
    if d in exact:
        return exact[d]
    for element, needles, exacts in stems:
        if d in exacts or any(n in d for n in needles):
            return element
    return None


def parse_colors(path):
    out = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r'\s*DAMNUM_TYPECOLOR_([A-Za-z_]+)\s*=\s*"([^"]+)"', line)
        if m:
            out[m.group(1).lower()] = m.group(2)
    return out


def parse_pip_colors(path):
    """CSH_Elements.GetColor mapped to DamNums translation names."""
    text = open(path, encoding="utf-8").read()
    parts = text.split("clearscope static int GetColor(int e)", 1)
    if len(parts) < 2:
        raise SystemExit("GetColor not found")
    # Stop at the next member so ComboColor's cases are excluded.
    body = re.split(r"clearscope static", parts[1], maxsplit=1)[0]

    cr_to_dam = {
        "CR_ORANGE": "DamOrange", "CR_CYAN": "DamCyan", "CR_YELLOW": "DamYellow",
        "CR_GREEN": "DamGreen", "CR_BRICK": "DamBrick", "CR_GOLD": "DamGold",
        "CR_RED": "DamRed", "CR_WHITE": "DamWhite", "CR_TAN": "DamTan",
        "CR_PURPLE": "DamPurple", "CR_FIRE": "DamOrange",
    }
    out = {}
    for m in re.finditer(r"case (CSH_EL_[A-Z]+):\s*return Font\.(CR_[A-Z]+);", body):
        out[m.group(1)] = cr_to_dam.get(m.group(2), m.group(2))

    # A failed parse would report every element as a mismatch.
    if len(out) < 2:
        raise SystemExit("GetColor parsed %d entries - the shape of it changed"
                         % len(out))
    return out


# Report
def main():
    pb = sys.argv[1] if len(sys.argv) > 1 else PB_DEFAULT
    if not os.path.isdir(pb):
        raise SystemExit("Project Brutality not found at %s" % pb)

    types = pb_damage_types(pb)
    exact, stems = parse_classify(ELEMENTS)
    colors = parse_colors(LANGUAGE)
    pips = parse_pip_colors(ELEMENTS)

    rows = []
    for d in types:
        el = classify(d, exact, stems)
        rows.append({
            "type": d,
            "el": el,
            "color": colors.get(d),
            "pip": pips.get(el) if el else None,
            "exact": d in exact,
        })

    def table(title, sel, cols):
        print("\n%s\n%s  (%d)\n%s" % ("=" * 76, title, len(sel), "=" * 76))
        if not sel:
            print("  (none)")
            return
        w = {c: max(len(c), max(len(str(r[c] or "-")) for r in sel)) for c in cols}
        print("  " + "  ".join(c.upper().ljust(w[c]) for c in cols))
        for r in sel:
            print("  " + "  ".join(
                str(r[c] if r[c] not in (None, False) else "-").ljust(w[c])
                for c in cols))

    bad = [r for r in rows if r["el"] and r["color"] and r["color"] != r["pip"]]
    table("MISMATCH - the damage number will not match the element pip", bad,
          ("type", "el", "color", "pip"))

    uncolored = [r for r in rows if r["el"] and not r["color"]]
    table("CLASSIFIED AS AN ELEMENT BUT LEFT UNCOLORED", uncolored,
          ("type", "el", "pip"))

    slow = [r for r in rows if r["el"] and not r["exact"]]
    table("MATCHED ONLY BY THE SUBSTRING FALLBACK (the slow path)", slow,
          ("type", "el", "color"))

    print("\n%s\nTOTALS\n%s" % ("=" * 76, "=" * 76))
    print("  PB damage-type spellings found        : %d" % len(rows))
    print("  classified as an element              : %d"
          % sum(1 for r in rows if r["el"]))
    print("    of those, matched on the fast path  : %d"
          % sum(1 for r in rows if r["el"] and r["exact"]))
    print("  carrying a color from language.txt   : %d"
          % sum(1 for r in rows if r["color"]))
    print("  element / color mismatches           : %d" % len(bad))
    print("  elements left uncolored              : %d" % len(uncolored))

    return 1 if (bad or uncolored) else 0


if __name__ == "__main__":
    sys.exit(main())
