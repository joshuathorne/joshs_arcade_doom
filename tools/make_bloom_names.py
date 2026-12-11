"""Generate csh_classes/names_bloom.txt: one display name per BlooM monster class, shared by its family.
Reads every DECORATE actor in Bloom.pk3 (root DECORATE.txt and its #includes) and prints a review table.
Usage: python tools/make_bloom_names.py ["E:/M.Doom/Mods/Bloom/Map/Bloom.pk3"]"""
import os
import re
import sys
import zipfile

PK3 = "E:/M.Doom/Mods/Bloom/Map/Bloom.pk3"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "csh_classes", "names_bloom.txt")

# Doom's own monsters: native parents count as monsters, and BlooM's "_" copies take these names.
DOOM = {
    "zombieman": "ZOMBIEMAN",
    "shotgunguy": "SHOTGUN GUY",
    "chaingunguy": "CHAINGUNNER",
    "doomimp": "IMP",
    "demon": "DEMON",
    "spectre": "SPECTRE",
    "lostsoul": "LOST SOUL",
    "cacodemon": "CACODEMON",
    "painelemental": "PAIN ELEMENTAL",
    "revenant": "REVENANT",
    "fatso": "MANCUBUS",
    "arachnotron": "ARACHNOTRON",
    "hellknight": "HELL KNIGHT",
    "baronofhell": "BARON OF HELL",
    "archvile": "ARCH-VILE",
    "cyberdemon": "CYBERDEMON",
    "spidermastermind": "SPIDER MASTERMIND",
    "wolfensteinss": "WOLFENSTEIN SS",
    "commanderkeen": "COMMANDER KEEN",
}
DOOM_COPIES = "actors/doom_monsters.txt"

# Robe colour is the cultist's rank; BlooM's obituaries (OB_BROCUL, OB_GREYCUL, ...) name each one.
CLASS_NAMES = {
    "browncultist": "CULTIST",
    "greycultist": "FANATIC",
    "redcultist": "PRIEST",
    "greencultist": "ACOLYTE",
    "bluecultist": "ZEALOT",
    # The pre-BlooM Blood spider is the red one.
    "spiderred": "RED SPIDER",
}

# Shootable monsters that only exist as remains of a friendly one.
SKIP = {"morons_legs"}

# Words that mark a variant of the same creature.
VARIANT_WORDS = {"ALT", "VARIANT", "BURIED", "FAST", "TERRAIN", "SHIELDED"}

# Qualifiers after a comma ("Blood Rat, Black") that name a variant; any other qualifier joins the name.
VARIANT_QUALIFIERS = {"BROWN", "BLACK", "GREY", "GRAY", "WHITE", "BURIED", "ARMOURED", "ARMORED",
                      "NO", "ARMOR", "ARMOUR", "WALKING", "FRIENDLY", "SHOOTABLE"}

# A trailing colour in a class name ("HellroseBrambleRed") marks a recolour of the same creature.
COLOURS = {"RED", "GREEN", "BLUE", "YELLOW", "PURPLE", "CYAN", "BLACK", "WHITE", "GREY", "GRAY", "BROWN"}

# CamelCase splits that break one word.
JOIN = {"WERE WOLF": "WEREWOLF", "ZOMB IMP": "ZOMBIMP", "ROMERO TRON": "ROMEROTRON",
        "HELL FISH": "HELLFISH"}


def lumps(z):
    return {n.lower(): n for n in z.namelist() if not n.endswith("/")}


def mask(text):
    """Blank comments to spaces (newlines kept, offsets kept); collect //$Title comments by offset."""
    out = list(text)
    titles = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"' or c == "\n":
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            i += 1
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            m = re.match(r"//\$title\b(.*)", text[i:j], re.I)
            if m:
                titles.append((i, m.group(1).strip().strip('"').strip()))
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        i += 1
    return "".join(out), titles


def actors_in(path, masked, titles, actors):
    """Add every top-level ACTOR block of one masked lump to actors."""
    depth = 0
    i, n = 0, len(masked)
    in_str = False
    while i < n:
        c = masked[i]
        if in_str:
            if c == '"' or c == "\n":
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth = max(0, depth - 1)
        elif depth == 0 and masked[i:i + 5].lower() == "actor" and \
                (i == 0 or not (masked[i - 1].isalnum() or masked[i - 1] == "_")) and \
                i + 5 < n and masked[i + 5].isspace():
            ob = masked.find("{", i)
            if ob < 0:
                return
            header = masked[i + 5:ob].replace(":", " : ").split()
            end = ob + 1
            d = 1
            s = False
            while end < n and d:
                ch = masked[end]
                if s:
                    s = not (ch == '"' or ch == "\n")
                elif ch == '"':
                    s = True
                elif ch == "{":
                    d += 1
                elif ch == "}":
                    d -= 1
                end += 1
            add_actor(path, header, masked[ob + 1:end - 1],
                      [t for (o, t) in titles if ob < o < end],
                      masked.count("\n", 0, i) + 1, actors)
            i = end
            continue
        i += 1


def add_actor(path, header, body, titles, line, actors):
    if not header:
        return
    name = header[0].strip('"')
    parent = None
    rest = header[1:]
    if len(rest) >= 2 and rest[0] == ":":
        parent = rest[1].strip('"')
    key = name.lower()
    if key in actors:
        return

    st = re.search(r"\bstates\s*\{", body, re.I)
    props = body[:st.start()] if st else body
    skip = re.search(r"(?<![\w.])skip_super(?![\w.])", props, re.I) is not None
    tag = re.search(r'(?<![\w.])tag\s+"([^"]*)"', props, re.I)
    bare = re.sub(r'"[^"\n]*"', '""', props)

    flags = []
    if re.search(r"(?<![\w.+-])monster(?![\w.])", bare, re.I):
        flags.append(("ISMONSTER", True))
    for m in re.finditer(r"([+-])\s*([A-Za-z_][\w.]*)", bare):
        flags.append((m.group(2).upper(), m.group(1) == "+"))

    actors[key] = {
        "name": name, "parent": parent.lower() if parent else None, "file": path, "line": line,
        "skip_super": skip,
        "title": titles[0] if titles else None, "tag": tag.group(1) if tag else None,
        "flags": flags,
        "fights": re.search(r"^\s*(see|melee|missile)\s*:", body[st.start():] if st else "",
                            re.I | re.M) is not None,
    }


def load(z, index, lump, actors, seen):
    real = index.get(lump.lower())
    if real is None or real.lower() in seen:
        return
    seen.add(real.lower())
    text = z.read(real).decode("latin-1").replace("\r\n", "\n")
    masked, titles = mask(text)
    for m in re.finditer(r"^[ \t]*#include\s+\"?([^\"\s]+)\"?", masked, re.I | re.M):
        load(z, index, m.group(1), actors, seen)
    actors_in(real, masked, titles, actors)


def ancestors(actors, key):
    """Self first, up to the last DECORATE ancestor; Skip_Super ends the chain."""
    chain = []
    while key in actors and key not in chain:
        chain.append(key)
        if actors[key]["skip_super"]:
            return chain, None
        key = actors[key]["parent"]
    return chain, key


def flag(actors, key, which):
    """Effective flag after inheritance; native Doom monsters start with ISMONSTER and COUNTKILL."""
    chain, native = ancestors(actors, key)
    value = native in DOOM and which in ("ISMONSTER", "COUNTKILL")
    for a in reversed(chain):
        for f, on in actors[a]["flags"]:
            if f == which or (which == "COUNTKILL" and f == "ISMONSTER" and on):
                value = on
    return value


def monster_line(actors, key):
    """True when any ancestor is a monster."""
    chain, native = ancestors(actors, key)
    return native in DOOM or any(flag(actors, k, "ISMONSTER") for k in chain[1:])


def raw_name(actors, key):
    """The unnormalised name and where it came from. A Tag is inherited, as in the engine, and outranks titles."""
    chain = ancestors(actors, key)[0]
    tag = next(((actors[k]["tag"], k) for k in chain if actors[k]["tag"]), None)
    for k in chain:
        a = actors[k]
        own = "" if k == key else " of " + a["name"]
        if k in CLASS_NAMES:
            return CLASS_NAMES[k], "override" + own
        if a["file"].lower() == DOOM_COPIES and k.endswith("_") and k[:-1] in DOOM:
            return DOOM[k[:-1]], "doom" + own
        if tag:
            return tag[0], "tag" + ("" if tag[1] == key else " of " + actors[tag[1]]["name"])
        if a["title"]:
            return a["title"], "title" + own
    return actors[key]["name"], "class"


def split_camel(s):
    s = s.replace("_", " ")
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s)
    return re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)


def normalise(raw, source):
    s = re.sub(r"\([^)]*\)", " ", raw)
    s = re.sub(r"\bwith\b.*$", " ", s, flags=re.I)
    if "," in s:
        base, qual = s.split(",", 1)
        words = [w for w in re.split(r"[\s,]+", qual.upper()) if w and not w.isdigit()]
        kept = [w for w in words if w not in VARIANT_QUALIFIERS]
        s = " ".join(kept + [base]) if kept else base
    words = []
    for w in split_camel(s).upper().split():
        w = re.sub(r"\d+$", "", w)
        if w and w not in VARIANT_WORDS:
            words.append(w)
    if source == "class" and len(words) > 1 and words[-1] in COLOURS:
        words.pop()
    s = " ".join(words)
    for a, b in JOIN.items():
        s = re.sub(r"\b%s\b" % a, b, s)
    s = s.replace(";", "").replace("|", "")
    return " ".join(s.split())


def main():
    pk3 = sys.argv[1] if len(sys.argv) > 1 else PK3
    if not os.path.isfile(pk3):
        sys.exit("Bloom.pk3 not found at " + pk3)

    z = zipfile.ZipFile(pk3)
    index = lumps(z)
    actors = {}
    root = next((n for n in ("decorate.txt", "decorate") if n in index), None)
    if root is None:
        sys.exit("no root DECORATE lump in " + pk3)
    load(z, index, root, actors, set())

    rows = []
    for key, a in actors.items():
        # A monster's descendant that clears ISMONSTER stays in when it fights in states of its own
        # (ChokingHand); without them it is a spawner (Zombarons, GhoulsZombies).
        if not (flag(actors, key, "ISMONSTER") or (a["fights"] and monster_line(actors, key))):
            continue
        # Cast actors live only in the cast call; bases are never spawned; friendly ones never fight;
        # NOINTERACTION ones are effects (BlooM's lens flares carry +ISMONSTER).
        if (key.endswith("_cast") or key.endswith("_base") or key in SKIP
                or flag(actors, key, "FRIENDLY") or flag(actors, key, "NOINTERACTION")):
            continue
        raw, source = raw_name(actors, key)
        name = normalise(raw, source)
        if not name:
            sys.exit("empty name for " + a["name"])
        ck = "" if flag(actors, key, "COUNTKILL") else " nocount"
        rows.append((name, a["name"], source + ck, raw))

    rows.sort(key=lambda r: (r[0], r[1].lower()))
    w = max(len(r[1]) for r in rows)
    for name, cls, source, raw in rows:
        print("%-*s -> %-28s [%s: %s]" % (w, cls, name, source, raw))
    names = sorted({r[0] for r in rows})
    print("\n%d classes, %d distinct names" % (len(rows), len(names)))

    out = [
        "// Generated by tools/make_bloom_names.py from Bloom.pk3; rerun it, never edit this file.",
        "// BlooM's monsters, by class, with the name its family shares. BlooM gives almost none a Tag.",
        "class CSH_BloomNames",
        "{",
        "\tclearscope static String Of(Name cls)",
        "\t{",
        "\t\tswitch(cls)",
        "\t\t{",
    ]
    for name, cls, _, _ in rows:
        out.append("\t\t\tcase '%s': return \"%s\";" % (cls, name))
    out += ["\t\t}", "\t\treturn \"\";", "\t}", "}", ""]
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    print("wrote " + OUT)


if __name__ == "__main__":
    main()
