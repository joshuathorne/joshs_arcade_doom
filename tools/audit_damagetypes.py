"""
Cross-checks this mod's damage-type handling against what Project Brutality
actually deals.

Compiling proves the mod loads; it proves nothing about coverage. This answers
a question the compiler cannot: for every damage type PB produces, does
CSH_Elements.Classify recognise it, and does the DamNums colour in language.txt
agree with the element pip that will be floating over the same monster?

Both tables are PARSED OUT OF THE REAL FILES - the Name switch and the
substring stems are read from csh_classes/elements.txt and the colours from
language.txt - so this cannot drift from the code the way a restatement would.

PB's vocabulary is gathered from three places, because a damage type reaches
the game by more than one route:
  - DamageType properties in DECORATE and ZScript
  - Death.<Type> / XDeath.<Type> state labels, which is how PB routes on them
  - literal arguments to DamageMobj() and A_Die()

Run:  python tools/audit_damagetypes.py [path-to-Project_Brutality]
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


# --------------------------------------------------------------- PB vocabulary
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
            for rx in (prop, state, call):
                for m in rx.finditer(text):
                    found.add(m.group(1).lower())

    found.discard("none")
    return sorted(found)


# ------------------------------------------------------- the mod's own tables
def parse_classify(path):
    """Read the Name switch and the substring stems out of CSH_Elements.Classify.

    Returns (exact, stems) where exact maps a lowercased type name to an
    element, and stems is an ordered list of (element, [needles], [exacts])
    mirroring the fall-through chain.
    """
    text = open(path, encoding="utf-8").read()

    body = text.split("clearscope static int Classify(Name damageType)", 1)
    if len(body) < 2:
        raise SystemExit("Classify not found in %s" % path)
    body = body[1].split("// Does this damage type count", 1)[0]

    # the Name switch: case labels accumulate until a return names the element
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

    # the substring fall-through, in source order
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


def parse_colours(path):
    out = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r'\s*DAMNUM_TYPECOLOR_([A-Za-z_]+)\s*=\s*"([^"]+)"', line)
        if m:
            out[m.group(1).lower()] = m.group(2)
    return out


def parse_pip_colours(path):
    """CSH_Elements.GetColor, as the DamNums translation each Font.CR_ means."""
    text = open(path, encoding="utf-8").read()
    parts = text.split("clearscope static int GetColor(int e)", 1)
    if len(parts) < 2:
        raise SystemExit("GetColor not found")
    # Stop at the next member, so ComboColor's cases cannot leak in.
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

    # A silent miss here would mark every element a mismatch, which is exactly
    # the failure this script exists to catch.
    if len(out) < 2:
        raise SystemExit("GetColor parsed %d entries - the shape of it changed"
                         % len(out))
    return out


# -------------------------------------------------------------------- report
def main():
    pb = sys.argv[1] if len(sys.argv) > 1 else PB_DEFAULT
    if not os.path.isdir(pb):
        raise SystemExit("Project Brutality not found at %s" % pb)

    types = pb_damage_types(pb)
    exact, stems = parse_classify(ELEMENTS)
    colours = parse_colours(LANGUAGE)
    pips = parse_pip_colours(ELEMENTS)

    rows = []
    for d in types:
        el = classify(d, exact, stems)
        rows.append({
            "type": d,
            "el": el,
            "colour": colours.get(d),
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

    bad = [r for r in rows if r["el"] and r["colour"] and r["colour"] != r["pip"]]
    table("MISMATCH - the damage number will not match the element pip", bad,
          ("type", "el", "colour", "pip"))

    uncoloured = [r for r in rows if r["el"] and not r["colour"]]
    table("CLASSIFIED AS AN ELEMENT BUT LEFT UNCOLOURED", uncoloured,
          ("type", "el", "pip"))

    slow = [r for r in rows if r["el"] and not r["exact"]]
    table("MATCHED ONLY BY THE SUBSTRING FALLBACK (the slow path)", slow,
          ("type", "el", "colour"))

    print("\n%s\nTOTALS\n%s" % ("=" * 76, "=" * 76))
    print("  PB damage-type spellings found        : %d" % len(rows))
    print("  classified as an element              : %d"
          % sum(1 for r in rows if r["el"]))
    print("    of those, matched on the fast path  : %d"
          % sum(1 for r in rows if r["el"] and r["exact"]))
    print("  carrying a colour from language.txt   : %d"
          % sum(1 for r in rows if r["colour"]))
    print("  element / colour mismatches           : %d" % len(bad))
    print("  elements left uncoloured              : %d" % len(uncoloured))

    return 1 if (bad or uncoloured) else 0


if __name__ == "__main__":
    sys.exit(main())
