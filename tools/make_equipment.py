"""
Generate csh_equipment.txt - PB's equipment roster, as data.

WHY THIS IS A BUILD STEP AND NOT A RUNTIME WALK
-----------------------------------------------
PB registers equipment by declaring `equipmentCard` subclasses, and
`gb_equipmentmenu.Load()` walks AllClasses for them and calls each one's
`InfoFiller(out tags, tokens, ownedtokens, ammotypes, img, sx, sy)`.

A mod can DETECT that registry at runtime for free - `is` takes a class
VARIABLE, so `(class<Object>)('equipmentCard')` enumerates the subclasses
without naming a PB type in a cast. But it cannot READ one: calling
InfoFiller needs `equipmentCard(obj)`, a cast type is a literal, and a literal
binds at compile time - which would make PB a hard dependency of this whole
archive. ZScript has no reflection. Measured and settled; see the project
notes on PB's PDA data.

So the rows are parsed here and validated at runtime. Everything InfoFiller
pushes is a STRING, and every one of them is resolvable from a string with no
binding at all:

    tag        "$PB_FRAGGRENADE_TAG"          StringTable.Localize
    owned      "PB_GrenadeToken"              Actor.CountInv(Name)
    ammo       "PB_GrenadeAmmo"               Actor.CountInv(Name)
    icon       "graphics/pywheel/Equip_Frag.png"  TexMan.CheckForTexture

That is the whole reason this works: the generated file carries no PB CODE,
only names PB happens to use, and a row whose names do not resolve is dropped
at load. With PB absent every row drops and the tab falls back to the
engine-native ammo roster.

    python tools/make_equipment.py [path/to/project_brutality*.pk3]

With no argument it searches Mods/Project Brutality for the newest staging
pk3, so the usual case is no argument.
"""
import glob
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "csh_equipment.txt")

# Where PB keeps the cards. Both are scanned rather than one being assumed:
# the declarations sat in EquipmentMenu.zs and in gearbox/pb/tokens.zs on the
# build this was written against, and which file holds them is not a contract.
SCAN_EXT = (".zs", ".zsc", ".zc", ".dec", ".txt")

# `tags.push("...")` and friends, in whatever order a card writes them, with
# the array names PB actually uses. Captured per class block.
PUSH = re.compile(r'(\w+)\s*\.\s*push\s*\(\s*"([^"]*)"\s*\)', re.I)

# A class block: `class X : equipmentCard` through to the next class or EOF.
# Non-greedy to the next `class` at column-ish start, which is how these files
# are written.
BLOCK = re.compile(
    r'(?is)\bclass\s+(\w+)\s*:\s*equipmentCard\b(.*?)(?=\bclass\s+\w+\s*:|\Z)')

# InfoFiller's parameters are named differently from the fields they fill, and
# a card pushes to the PARAMETER names. Map both spellings onto one column so
# this does not break when PB renames a parameter.
COLUMN = {
    "tags": "TAG",
    "tag": "TAG",
    "tokens": "TOKEN",
    "token": "TOKEN",
    "ownedtokens": "OWNED",
    "ownedtoken": "OWNED",
    "ammotypes": "AMMO",
    "ammotype": "AMMO",
    "img": "ICON",
    "icon": "ICON",
}

HEADER = "CLASS;TAG;TOKEN;OWNED;AMMO;ICON"

# ---------------------------------------------------------------------------
# THE SECOND SECTION: ammo art.
#
# PB's ammo pools have NO sprite in their Spawn state - measured, 0 of 30 -
# which is why a walk of state chains finds nothing and why the equipment
# shelf drew a gauge and no picture. The art is real; it is just assigned at
# RUNTIME.
#
# `PB_Ammo.PB_SetAmmoSprite()` runs in PostBeginPlay and switches on the
# class's own `ammotype` property to pick a four-character sprite base:
#
#     case 'lowcal': s = "MBLK"; break;
#
# and the POOL CLASSES THEMSELVES declare that property -
# `PB_LowCalMag : PB_Ammo` with `PB_Ammo.ammotype 'lowcal'`. So pool -> sprite
# is a join of two tables that are both plain text, and neither of them is
# reachable from ZScript: a custom property cannot be read without casting to
# the PB type that declares it, and a switch inside a method body cannot be
# read at all.
AMMO_SECTION = "@ammoart"
AMMO_HEADER = "CLASS;SPRITE"

# `case 'lowcal': s = "MBLK";` - the switch arm.
CASE = re.compile(r"""case\s*['"](\w+)['"]\s*:\s*s\s*=\s*"(\w{1,4})"
                   """, re.I | re.X)

# `PB_Ammo.ammotype 'lowcal'`, which the pool classes declare on themselves.
#
# A class header. The BODY is taken as the slice up to the next header rather
# than by a bounded lazy match, because a class with no ammotype would
# otherwise swallow the next class's property and shift every row after it by
# one - measured in AmmoExplosive.zsc, where PB_GrenadeToken came out as
# 'nadestun' (PB_StunGrenadeToken's) and the stun token as 'proxmine'. The
# equipmentCard parser above already slices this way; this one did not.
CLSHEAD = re.compile(r"(?i)\bclass\s+(\w+)\s*:\s*(\w+)")

AMMOTYPE = re.compile(r"(?i)PB_Ammo\.ammotype\s+['\"]?(\w+)['\"]?")


def find_pk3():
    pats = [
        os.path.join(ROOT, "..", "..", "..", "Mods", "Project Brutality",
                     "*.pk3"),
        os.path.join(ROOT, "..", "..", "..", "Mods", "**", "*.pk3"),
    ]
    found = []
    for p in pats:
        found += glob.glob(p, recursive=True)

    # Prefer a staging build, then newest mtime.
    staging = [f for f in found if "staging" in os.path.basename(f).lower()]
    pool = staging or found
    if not pool:
        return None
    return max(pool, key=os.path.getmtime)


def cards_from(pk3):
    """Every equipmentCard subclass in the archive, as column dicts."""
    z = zipfile.ZipFile(pk3)
    out = []

    for name in z.namelist():
        if not name.lower().endswith(SCAN_EXT):
            continue
        try:
            src = z.read(name).decode("latin-1")
        except Exception:
            continue
        if "equipmentCard" not in src:
            continue

        for m in BLOCK.finditer(src):
            cls, body = m.group(1), m.group(2)

            # The base class itself declares the signature, not a row.
            if "InfoFiller" not in body:
                continue

            row = {"CLASS": cls}
            for arr, val in PUSH.findall(body):
                col = COLUMN.get(arr.lower())
                # First push wins: a card pushes each array exactly once, and
                # taking the first keeps a stray push in a comment-ish tail
                # from overwriting a real value.
                if col and col not in row:
                    row[col] = val

            # A row is only useful if it can be looked up AND drawn. TOKEN is
            # the wheel's select token and this tab never sends one, so it is
            # carried but not required.
            if row.get("AMMO") and row.get("TAG"):
                row.setdefault("TOKEN", "")
                row.setdefault("OWNED", "")
                row.setdefault("ICON", "")
                out.append((name, row))

    return out


def ammo_art(pk3):
    """pool class -> sprite base, by joining the switch to the properties."""
    z = zipfile.ZipFile(pk3)

    sprite_of = {}      # ammotype -> sprite base
    type_of = {}        # class -> ammotype

    for name in z.namelist():
        if not name.lower().endswith(SCAN_EXT):
            continue
        try:
            src = z.read(name).decode("latin-1")
        except Exception:
            continue

        for at, spr in CASE.findall(src):
            sprite_of.setdefault(at.lower(), spr.upper())

        # Slice at class headers, then look inside one block only.
        heads = list(CLSHEAD.finditer(src))

        for i, h in enumerate(heads):
            start = h.end()
            end = heads[i + 1].start() if i + 1 < len(heads) else len(src)

            at = AMMOTYPE.search(src, start, end)
            if at:
                type_of.setdefault(h.group(1), at.group(1).lower())

    rows = []

    for cls, at in sorted(type_of.items()):
        spr = sprite_of.get(at)
        if spr:
            rows.append((cls, spr))

    return rows, len(sprite_of), len(type_of)


def main():
    pk3 = sys.argv[1] if len(sys.argv) > 1 else find_pk3()

    if not pk3 or not os.path.exists(pk3):
        raise SystemExit("no Project Brutality pk3 found - pass one as argv[1]")

    found = cards_from(pk3)

    if not found:
        raise SystemExit(
            "found no equipmentCard subclasses in %s - the declaration shape "
            "changed, and a silently empty roster is worse than this error"
            % os.path.basename(pk3))

    rows = []
    seen = set()

    for _src, row in found:
        if row["CLASS"] in seen:
            continue
        seen.add(row["CLASS"])
        rows.append(row)

    rows.sort(key=lambda r: r["CLASS"])

    art, ncases, ntypes = ammo_art(pk3)

    if not art:
        raise SystemExit(
            "parsed no ammo art - PB_SetAmmoSprite's switch or the "
            "PB_Ammo.ammotype property changed shape")

    cols = HEADER.split(";")

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("# GENERATED by tools/make_equipment.py - DO NOT EDIT.\n")
        f.write("#\n")
        f.write("# PB's equipment roster, read out of its equipmentCard\n")
        f.write("# declarations. Every field is a NAME PB uses, not PB code,\n")
        f.write("# so CSH_Kit resolves each one at runtime and drops the row\n")
        f.write("# if it does not resolve - which is what makes PB optional.\n")
        f.write("#\n")
        f.write("# Source: %s\n" % os.path.basename(pk3))
        f.write("#\n")
        f.write("# %s\n" % HEADER)

        for r in rows:
            f.write(";".join(r.get(c, "") for c in cols) + "\n")

        f.write("\n")
        f.write("# The ammo pools' own floor art, which PB assigns at RUNTIME\n")
        f.write("# from PB_SetAmmoSprite rather than in a Spawn state - so a\n")
        f.write("# walk of state chains finds nothing and this join is the\n")
        f.write("# only way to it. SPRITE is a four-character base; the frame\n")
        f.write("# a reader wants is <SPRITE>A0.\n")
        f.write("%s\n" % AMMO_SECTION)
        f.write("# %s\n" % AMMO_HEADER)

        for cls, spr in art:
            f.write("%s;%s\n" % (cls, spr))

    print("wrote %s" % OUT)
    print("  source:  %s" % os.path.basename(pk3))
    print("  cards:   %d" % len(rows))
    for r in rows:
        print("    %-16s %-28s %s" % (r["CLASS"], r["TAG"], r["AMMO"]))

    print("  ammo art: %d rows (%d sprite cases, %d classes with an ammotype)"
          % (len(art), ncases, ntypes))


if __name__ == "__main__":
    main()
