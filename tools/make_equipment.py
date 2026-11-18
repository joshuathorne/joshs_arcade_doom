"""
Generate csh_equipment.txt - PB's equipment roster and ammo art, as data.

A BUILD STEP BECAUSE ZSCRIPT CANNOT READ EITHER TABLE. PB registers equipment
as `equipmentCard` subclasses; that registry can be ENUMERATED at runtime for
free (`is` takes a class variable) but not READ - calling `InfoFiller` needs
`equipmentCard(obj)`, a cast type is a literal, and a literal binds at compile
time, which would make PB mandatory for this whole archive.

Everything InfoFiller pushes is a STRING, though, and each resolves at runtime
with no binding:

    tag    "$PB_FRAGGRENADE_TAG"             StringTable.Localize
    owned  "PB_GrenadeToken"                 Actor.CountInv(Name)
    ammo   "PB_GrenadeAmmo"                  Actor.CountInv(Name)
    icon   "graphics/pywheel/Equip_Frag.png" TexMan.CheckForTexture

So the file carries PB NAMES and no PB code, and CSH_Kit drops any row that
fails to resolve - PB absent empties the category rather than breaking.

    python tools/make_equipment.py [path/to/project_brutality*.pk3]

With no argument it finds the newest staging pk3 under Mods/.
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
# PB's ammo pools have no sprite in their Spawn state (0 of 30), so a state
# walk finds nothing. The art is assigned at RUNTIME:
# `PB_Ammo.PB_SetAmmoSprite()` switches on the class's own `ammotype` property
# in PostBeginPlay - `case 'lowcal': s = "MBLK";` - and the pool classes
# declare that property themselves. Pool -> sprite is therefore a join of two
# plain-text tables, neither readable from ZScript.
AMMO_SECTION = "@ammoart"
AMMO_HEADER = "CLASS;SPRITE"

# ---------------------------------------------------------------------------
# THE THIRD SECTION: fire modes.
#
# A weapon names a wheel with `PB_WeaponBase.WheelInfo <Container>`, and the
# container's GetSpecials() pushes one PB_SpecialWheel_Mode per mode with an
# icon path, a localizable Alias and a token. 10 weapons, 43 modes.
#
# Some modes are GATED: the pump shotgun's Dragon's Breath sits inside
# `if(requester.FindInventory("DragonBreathUpgrade"))`, with a "Not Available"
# entry in the else. The gate is a class NAME, so it resolves at runtime with
# CountInv and the tab can draw an unfound mode as locked instead of hiding it.
MODE_SECTION = "@weaponmodes"
# FACTS is the fifth and is EMPTY: PB publishes no prose about what a mode
# does - PB_SpecialWheel_Mode carries img, Alias, tokentogive and two scales,
# and its language lumps hold names only. The column exists so a hand-written
# table can fill it without touching the reader.
MODE_HEADER = "WEAPON;ALIAS;ICON;GATE;FACTS"

# `PB_WeaponBase.WheelInfo PB_PumpShotgunWheel`, inside a weapon's Default.
WHEELINFO = re.compile(r'(?i)PB_WeaponBase\.WheelInfo\s+"?(\w+)"?')

# ---------------------------------------------------------------------------
# THE FOURTH SECTION: upgrades.
#
# PB ships eight `PB_UpgradeItem` subclasses. Each is a floor pickup that
# turns a weapon you already hold into a different one - the minigun's
# tri-barrel, the DMR's heavy receiver, the flamethrower's three-tank rig -
# and the ARMORY had no idea any of them existed.
#
# EVERY FIELD IS DERIVED FROM THE PICKUP STATE, which matters because
# make_weapon_models.py's header claims the weapon link is "only DERIVABLE
# for two of them" and that is what kept this out. It is derivable for all
# eight: the Pickup state names its weapon outright.
#
#   WEAPON   the first `A_GiveInventory("PB_x")` whose name is in the
#            player class's own WeaponSlot roster. Matching against the
#            roster rather than taking the first PB_ name is what stops
#            PB_ShotgunMag - an ammo class - being read as the weapon.
#
#   TOKEN    the inventory flag that says the upgrade is HELD, taken as the
#            FIRST name its refusal guard tests that it also grants. Every
#            one of these opens with `if(!FindInventory(<flag>) || ...)` or
#            the same test in TryPickup, because a pickup has to refuse
#            itself once you have it - so the flag it sets is the first
#            thing it asks about. Transient markers like DrumMagNotInserted
#            are granted and never tested and drop out on their own.
#
#            Source order is what disambiguates. PB_SGMagazine tests three
#            things it also grants - DragonBreathUpgrade, PB_ShotgunMag and
#            PumpshotgunMagazine - and only the order says which is the
#            upgrade. A grant of MORE THAN ONE is a pool rather than a flag
#            and is dropped before the order is consulted.
#
#   TAG      the second argument of A_SetWeaponTag, which PB uses to rename
#            the weapon in place. Four of the eight carry one.
#
#   SPRITE   the editor's own `//$Sprite`, else the first DRAWABLE frame of
#            the Spawn state. Zero-tic frames are skipped for the reason the
#            engine never shows one: PB opens these with a `VGUN A 0` voxel
#            handoff that has no picture.
UPGRADE_SECTION = "@upgrades"
UPGRADE_HEADER = "WEAPON;UPGRADE;TOKEN;TAG;SPRITE"

UPGRADE_BLOCK = re.compile(
    r'(?is)(?:^|\n)\s*(?:class|actor)\s+(\w+)\s*:\s*PB_UpgradeItem\b'
    r'(.*?)(?=(?:\n\s*(?:class|actor)\s+\w+\s*:)|\Z)')

GRANTS = re.compile(r'(?i)A_(?:Give|Set)Inventory\s*\(\s*"(\w+)"\s*(?:,\s*(\d+))?')
GUARDS = re.compile(r'(?i)(?:FindInventory|CountInv)\s*\(\s*"(\w+)"')
SETTAG = re.compile(r'(?i)A_SetWeaponTag\s*\(\s*"\w+"\s*,\s*"([^"]+)"')
EDSPRITE = re.compile(r'(?i)//\s*\$Sprite\s+(\w+)')

# `SPRT A 10 ...` - a state line with a real duration. The 0-tic ones are
# skipped by the same test the engine uses.
FRAMELINE = re.compile(r'(?im)^\s*([A-Z0-9_]{4})\s+([A-Z])\s+(-?\d+)')

# An actor or class header, at the start of a line. Used to SLICE, never to
# search backwards from a match: the weapon's property sits in a file that
# also declares its tokens, and "nearest preceding header" picks up a token.
ACTORHEAD = re.compile(r'(?im)^[ \t]*(?:actor|class)\s+(\w+)')

# ONE FACE PER ALLOCATION. What ties a face's fields together is the `new`
# that opens it, NOT the local's name - PB writes the two branches of a toggle
# with the same local, so keying on the name loses one of them. See
# _mode_rows.
ALLOC = re.compile(r'(?i)new\s*\(\s*"PB_SpecialWheel_Mode"\s*\)')
ALIAS = re.compile(r'(?i)\.\s*Alias\s*=\s*"([^"]*)"')
IMG = re.compile(r'(?i)\.\s*img\s*=\s*"([^"]*)"')
TOKTOGIVE = re.compile(r'(?i)\.\s*tokentogive\s*=\s*"(\w*)"')

# A face that is the ABSENCE of a capability. Dropped only when its toggle
# has another face to fall back on, so a weapon whose only mode is named
# this way keeps it. There is no structural signal for this - PB writes
# `if(!akimboMode)` for "single vs akimbo" and `if(!burstFire)` for "burst
# vs full auto" in exactly the same shape - so it is a named list on
# purpose, and a short one.
ABSENCE = ("_WHEEL_SINGLE", "_SUPPRESSOFF")

# `if(requester.FindInventory("DragonBreathUpgrade"))` - the unlock gate.
GATE = re.compile(r'(?i)FindInventory\s*\(\s*"(\w+)"')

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


def _mode_rows(body):
    """Modes of one container, as (alias, icon, gate), in declaration order.

    ONE FACE PER ALLOCATION. A wheel entry is a toggle, written as an
    `if(!weapon.someMode) ... else ...` with a `new ("PB_SpecialWheel_Mode")`
    in each branch - and PB REUSES THE VARIABLE NAME across the two, so
    `smg_dualwield` is assigned in both. An index keyed by variable silently
    keeps whichever branch is written second: measured, that lost 5 of the 53
    faces, on three wheels, and left the carbine advertising SINGLE CARBINE
    with no akimbo row at all. Splitting at the allocation is the fix, and it
    is exact - 53 allocations against 53 Alias assignments.

    `gate` survives only if the matching else holds the NOTAVAILABLE
    placeholder.
    """
    rows = []

    gates = {m.start(): m for m in GATE.finditer(body)}

    # Which conditional region each position falls in.
    regions = []         # (start, end, gate, is_else)

    for pos, g in sorted(gates.items()):
        open_brace = body.find("{", g.end())
        if open_brace < 0:
            continue

        d, j = 0, open_brace
        while j < len(body):
            if body[j] == "{":
                d += 1
            elif body[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1

        regions.append((open_brace, j, g.group(1), False))

        tail = body[j:j + 40]
        em = re.search(r'(?is)^\s*\}?\s*else\s*\{', tail)
        if em:
            eo = j + em.end() - 1
            d2, k = 0, eo
            while k < len(body):
                if body[k] == "{":
                    d2 += 1
                elif body[k] == "}":
                    d2 -= 1
                    if d2 == 0:
                        break
                k += 1
            regions.append((eo, k, g.group(1), True))

    def region_of(pos):
        for a, b, gate, is_else in regions:
            if a < pos < b:
                return gate, is_else
        return "", False

    # A gate is an UNLOCK only when its else-branch is the placeholder.
    unlock = set()

    for a, b, gate, is_else in regions:
        if not is_else:
            continue
        chunk = body[a:b]
        if "NOTAVAILABLE" in chunk.upper():
            unlock.add(gate)

    starts = [m.start() for m in ALLOC.finditer(body)]

    for i, at in enumerate(starts):
        chunk = body[at:starts[i + 1] if i + 1 < len(starts) else len(body)]

        al = ALIAS.search(chunk)
        if not al:
            continue

        alias = al.group(1)

        # PB's stand-in for a mode you have not unlocked. We draw the real
        # mode silhouetted instead, so this row would be a duplicate of
        # nothing.
        if "NOTAVAILABLE" in alias.upper():
            continue

        # THE LAST img, which is the unsuppressed one. A face carries two
        # when the weapon has a silencer that reskins it - `if(hasSilencer)
        # SMG_DUAL_SUPPRESSED else SMG_DUAL` - and the plain picture is what
        # a reference card wants. The suppressed variants are PB's only
        # cross-axis art and nothing here draws them.
        imgs = IMG.findall(chunk)
        tk = TOKTOGIVE.search(chunk)

        gate, is_else = region_of(at)

        # Only an unlock survives, and only on the branch that needs it.
        if gate and (is_else or gate not in unlock):
            gate = ""

        rows.append((alias, imgs[-1] if imgs else "", gate,
                     tk.group(1) if tk else ""))

    # ONE ROW PER CAPABILITY, not per face.
    #
    # Both faces of a toggle share a `tokentogive`, so they group by it. A
    # toggle whose faces are two real modes keeps both - BURST and FULL AUTO
    # are different things the gun does. A toggle whose second face is the
    # ABSENCE of the first keeps only the capability: "Single Pistol" is the
    # pistol not being akimbo, and "Detach Suppressor" is an instruction to
    # somebody who already has one. Seven rows, and the ARMORY is a
    # reference rather than a control - it says what a weapon can do, where
    # PB's wheel says what you may switch to from where you are standing.
    faces = {}

    for r in rows:
        faces.setdefault(r[3], []).append(r)

    return [r[:3] for r in rows
            if not (r[3] and len(faces[r[3]]) > 1
                    and r[0].upper().endswith(ABSENCE))]


def weapon_modes(pk3):
    """weapon class -> [(alias, icon, gate), ...] in wheel order."""
    z = zipfile.ZipFile(pk3)

    wheel_of = {}
    modes_of = {}

    for name in z.namelist():
        if not name.lower().endswith(SCAN_EXT):
            continue
        try:
            src = z.read(name).decode("latin-1")
        except Exception:
            continue

        heads = list(ACTORHEAD.finditer(src))

        for i, h in enumerate(heads):
            start = h.end()
            end = heads[i + 1].start() if i + 1 < len(heads) else len(src)
            body = src[start:end]

            w = WHEELINFO.search(body)
            if w:
                wheel_of[h.group(1)] = w.group(1)

            if "GetSpecials" not in body:
                continue

            rows = _mode_rows(body)
            if rows:
                modes_of[h.group(1)] = rows

    out = []

    for weap in sorted(wheel_of):
        for alias, icon, gate in modes_of.get(wheel_of[weap], []):
            out.append((weap, alias, icon, gate))

    return out, len(wheel_of), len(modes_of)


def weapon_roster(z):
    """The player class's own WeaponSlot list - the same source the ARMORY
    builds its rack from, so an upgrade can only claim a weapon the rack
    actually shows. Keyed by the FOLDED name onto PB's own spelling."""
    out = {}

    for n in z.namelist():
        if not n.lower().endswith(("zsplayer.zsc", "zsplayer.zs")):
            continue

        t = z.read(n).decode("latin-1")

        for m in re.finditer(r"Player\.WeaponSlot\s+\d+\s*,([^;]*);", t, re.I):
            for w in re.findall(r'"([^"]+)"', m.group(1)):
                out[w.lower()] = w

    return out


def spawn_sprite(body):
    """The first frame of the Spawn state that the engine would actually
    show. See UPGRADE_SECTION on why a zero-tic frame is not a picture."""
    i = re.search(r"(?im)^\s*Spawn\s*:", body)
    if not i:
        return ""

    for m in FRAMELINE.finditer(body, i.end()):
        spr, frame, tics = m.group(1), m.group(2), int(m.group(3))

        if spr.upper() == "TNT1" or tics == 0:
            continue

        return "%s%s0" % (spr.upper(), frame.upper())

    return ""


def weapon_upgrades(pk3):
    """Every PB_UpgradeItem, joined to the weapon it upgrades.

    Returns (rows, skipped) where a skipped entry carries its own reason -
    an upgrade that cannot be resolved is REPORTED rather than guessed at,
    because a wrong join here puts the wrong gun on the card.
    """
    z = zipfile.ZipFile(pk3)
    roster = weapon_roster(z)
    rows, skipped = [], []

    for n in z.namelist():
        if not n.lower().endswith(SCAN_EXT):
            continue

        try:
            t = z.read(n).decode("latin-1")
        except Exception:
            continue

        if "PB_UpgradeItem" not in t:
            continue

        for m in UPGRADE_BLOCK.finditer(t):
            cls, body = m.group(1), m.group(2)

            # ZScript class names are CASE-INSENSITIVE, and PB spells this
            # one both ways: the slot roster says PB_AutoShotgun and the
            # upgrade gives PB_Autoshotgun. Fold both sides or the join
            # silently loses a weapon.
            granted = GRANTS.findall(body)

            # ZScript class names are CASE-INSENSITIVE, and PB spells this
            # one both ways: the slot roster says PB_AutoShotgun and the
            # upgrade gives PB_Autoshotgun. Fold both sides or the join
            # silently loses a weapon.
            weapon = next((roster[g.lower()] for g, _n in granted
                           if g.lower() in roster), "")

            if not weapon:
                skipped.append((cls, "grants no weapon in the slot roster"))
                continue

            flags = {g.lower() for g, n in granted
                     if not (n and int(n) > 1)}

            token = ""

            for g in GUARDS.findall(body):
                if g.lower() not in flags: continue
                if g.lower() == weapon.lower(): continue
                if g.lower() in roster: continue

                token = g
                break

            tag = SETTAG.search(body)
            spr = EDSPRITE.search(body)

            rows.append((weapon, cls, token,
                         tag.group(1) if tag else "",
                         spr.group(1).upper() if spr else spawn_sprite(body)))

    rows.sort()

    return rows, skipped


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

    modes, nweap, nwheel = weapon_modes(pk3)

    upgrades, upskipped = weapon_upgrades(pk3)

    if not upgrades:
        raise SystemExit(
            "parsed no upgrades - PB ships eight PB_UpgradeItem subclasses, "
            "so an empty table means the declaration shape changed")

    if not modes:
        raise SystemExit(
            "parsed no weapon modes - PB_WeaponBase.WheelInfo or "
            "GetSpecials changed shape")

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

        f.write("\n")
        f.write("# Fire modes, per weapon, in wheel order. GATE is an\n")
        f.write("# inventory class that must be held for the mode to be\n")
        f.write("# available - empty when the mode always is.\n")
        f.write("%s\n" % MODE_SECTION)
        f.write("# %s\n" % MODE_HEADER)

        for weap, alias, icon, gate in modes:
            f.write("%s;%s;%s;%s;%s\n" % (weap, alias, icon, gate, ""))

        f.write("\n")
        f.write("# Upgrades: a floor pickup that turns a weapon you already\n")
        f.write("# hold into a different one. TOKEN is in the player's\n")
        f.write("# inventory once it has been taken, so the card can ask.\n")
        f.write("# TAG is the name PB renames the weapon to, SPRITE the\n")
        f.write("# pickup's own floor frame. Every field is parsed out of\n")
        f.write("# the Pickup state - see the header.\n")
        f.write("%s\n" % UPGRADE_SECTION)
        f.write("# %s\n" % UPGRADE_HEADER)

        for row in upgrades:
            f.write(";".join(row) + "\n")

    print("wrote %s" % OUT)
    print("  source:  %s" % os.path.basename(pk3))
    print("  cards:   %d" % len(rows))
    for r in rows:
        print("    %-16s %-28s %s" % (r["CLASS"], r["TAG"], r["AMMO"]))

    print("  ammo art: %d rows (%d sprite cases, %d classes with an ammotype)"
          % (len(art), ncases, ntypes))
    print("  modes:    %d rows (%d weapons name a wheel, %d wheels parsed)"
          % (len(modes), nweap, nwheel))

    print("  upgrades: %d" % len(upgrades))
    for weap, cls, token, tag, spr in upgrades:
        print("    %-18s <- %-24s %-26s %-9s %s"
              % (weap, cls, token or "(grants the weapon)", spr or "-", tag))

    for cls, why in upskipped:
        print("    SKIPPED %-24s %s" % (cls, why))


if __name__ == "__main__":
    main()
