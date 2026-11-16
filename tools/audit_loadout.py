"""Check the GEAR table against the Project Brutality source it describes.

Two things rot silently and this catches both.

1. A ROW THAT IS NOT A LATCH. PB's weapon wheel hands out `Select*` tokens
   which the weapon consumes and then zeroes - `SelectShotgun_Slugshot` is set
   to 0 in four places and to 1 in none, because the real mode lives in the
   weapon's own `actmode` field. A row for a token like that compiles, loads,
   resolves to a real class and then never matches, which is the defect class
   this tree pays the most for: a feature that is present and inert.

   The test: a latch is SET TO 1 somewhere and READ somewhere. A token that is
   only ever cleared is a request, not a state.

2. THE WEAPON NAME RULE. CSH_Loadout.WeaponWord reduces a weapon's Tag to the
   word a callout line can carry, by taking the last word and falling back to
   the last two when that word is a category several weapons share. The rule
   was derived from PB's 31 weapon tags; a PB update that renames a weapon can
   break it, and nothing in the engine would say so. This prints the rule's
   output for every tag so the table can be read.

Run from E:\\M.Doom:
    python Addons/CUSTOM/joshs_arcade_doom/tools/audit_loadout.py
"""
import io
import os
import re
import sys

import os as _os

# Resolved from this file, not from the caller's directory. These used to be
# relative to E:\M.Doom while audit_strings wanted the mod directory, so
# running the suite from either place produced failures that were invocation
# errors rather than findings - which teaches the reader to ignore red.
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_MOD = _os.path.dirname(_HERE)
_TREE = _os.path.dirname(_os.path.dirname(_os.path.dirname(_MOD)))


ROOT = _MOD
PB = _os.path.join(_TREE, "Repos", "Project_Brutality")

# Keep in step with CSH_Loadout.Generic. A last word that names a category
# instead of a weapon.
GENERIC = {"GUN", "RIFLE", "LAUNCHER", "CANNON", "WEAPON", "HANDS"}


def read(path):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return io.open(path, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    return ""


def rows():
    """The GEAR table, read out of loadout.txt rather than restated here."""
    src = read(os.path.join(ROOT, "csh_classes", "loadout.txt"))

    tokens = dict(
        (int(n), t)
        for n, t in re.findall(r"case (\d+):\s*return '([A-Za-z0-9_]+)';", src)
    )
    words = dict(
        (int(n), w)
        for n, w in re.findall(r'case (\d+):\s*return "([^"]*)";', src)
    )
    declared = re.search(r"const GEAR_COUNT = (\d+);", src)

    return tokens, words, int(declared.group(1)) if declared else -1


def pb_counts(token):
    """How PB treats one token: writes that SET it, writes that CLEAR it, reads.

    A_SetInventory is not the only way a token gets set, and assuming it was
    gave this audit a false negative worth recording: PB's weapon wheel hands
    its mode tokens over with GiveInventory, so a wheel token showed "never
    set to 1" when the truth is "set by a path this regex did not look at".
    The verdict came out right by luck - those tokens really are unusable -
    but for the wrong reason, which is how a tool starts lying.
    """
    pat_set = re.compile(r'A_Set[Ii]nventory\s*\(\s*"%s"\s*,\s*1\s*\)' % token)
    pat_give = re.compile(r'A_?Give[Ii]nventory\s*\(\s*"?%s"?' % token)
    pat_start = re.compile(r'StartItem\s+"%s"' % token)
    pat_clr = re.compile(r'A_Set[Ii]nventory\s*\(\s*"%s"\s*,\s*0\s*\)' % token)
    pat_take = re.compile(r'A_?Take[Ii]nventory\s*\(\s*"?%s"?' % token)
    pat_rd = re.compile(
        r'(?:CountInv|FindInventory|JumpIfInventory|CheckInventory)'
        r'\s*\(\s*"%s"' % token)

    n_set = n_clr = n_rd = 0

    for base in (os.path.join(PB, "actors"), os.path.join(PB, "zscript")):
        for dirpath, _, names in os.walk(base):
            for nm in names:
                body = read(os.path.join(dirpath, nm))
                if token.lower() not in body.lower():
                    continue
                n_set += (len(pat_set.findall(body))
                          + len(pat_give.findall(body))
                          + len(pat_start.findall(body)))
                n_clr += len(pat_clr.findall(body)) + len(pat_take.findall(body))
                n_rd += len(pat_rd.findall(body))

    return n_set, n_clr, n_rd


def wheel_coverage():
    """Which weapons' fire modes are readable from outside PB, and which are not.

    PB's weapon wheel is its own catalogue of "modes this weapon offers", and
    every token in it is a REQUEST: the weapon reads it, writes the real mode
    into a field on itself, and clears the token. Measured over all 38 of them,
    exactly one survives being read.

    So the readable modes are never the wheel's tokens - they are the
    downstream latches some weapons happen to keep on the PLAYER. This lists
    both sides, because "which weapons can arcade name a mode for" is the
    question the GEAR table exists to answer and the answer changes with PB.
    """
    wheel = read(os.path.join(PB, "zscript", "gearbox", "pb", "tokens.zs"))

    containers = {}
    cur = None
    for ln in wheel.splitlines():
        m = re.match(r"\s*Class\s+(\w+)\s*:\s*wheelinfocontainer", ln, re.I)
        if m:
            cur = m.group(1)
            containers[cur] = []
        m = re.search(r'tokentogive\s*=\s*"(\w+)"', ln)
        if m and cur:
            containers[cur].append(m.group(1))

    owners = {}
    for base in (os.path.join(PB, "actors"), os.path.join(PB, "zscript")):
        for dirpath, _, names in os.walk(base):
            for nm in names:
                body = read(os.path.join(dirpath, nm))
                for m in re.finditer(r'WheelInfo\s+"?(\w+)"?', body, re.I):
                    head = body[:m.start()]
                    cls = None
                    for cm in re.finditer(
                            r"^\s*(?:class|ACTOR|Actor)\s+(\w+)",
                            head, re.M):
                        cls = cm.group(1)
                    if cls:
                        owners[cls] = m.group(1)

    return containers, owners


def weapon_word(tag):
    """CSH_Loadout.WeaponWord, in Python."""
    words = [w for w in tag.split(" ") if w]
    if not words:
        return ""

    last = words[-1].upper()
    generic = last in GENERIC or last[0].isdigit()

    if len(words) > 1 and generic:
        return words[-2].upper() + " " + last

    return last


def main():
    if not os.path.isdir(ROOT):
        raise SystemExit("run this from E:\\M.Doom")

    tokens, words, declared = rows()
    fails = []

    print("audit_loadout - the GEAR table against PB's source")
    print("=" * 66)

    if declared != len(tokens):
        fails.append("GEAR_COUNT is %d but %d token rows were found"
                     % (declared, len(tokens)))

    missing_word = sorted(i for i in tokens if not words.get(i))
    if missing_word:
        fails.append("rows with a token and no word: %s" % missing_word)

    have_pb = os.path.isdir(PB)

    if not have_pb:
        print("  Project Brutality is not in Repos/, so the latch test is")
        print("  skipped. The HELD rows below are engine classes and need no")
        print("  parent mod.")
    else:
        print("  %-28s %5s %5s %5s" % ("token", "set1", "set0", "reads"))

        for i in sorted(tokens):
            token = tokens[i]

            # The carried powerups are ENGINE classes - PowerStrength and the
            # rest - so PB neither sets nor reads them and the latch test does
            # not apply. They are matched with subclass:true against whatever
            # the stack derives from them.
            if token.lower().startswith("power"):
                print("  %-28s %5s %5s %5s   engine class"
                      % (token, "-", "-", "-"))
                continue

            n_set, n_clr, n_rd = pb_counts(token)
            note = ""

            if n_set == 0:
                note = "NOT A LATCH - never set to 1"
                fails.append("%s is never set to 1 in PB, so the row can "
                             "never match" % token)
            elif n_rd == 0:
                note = "set but never read - PB may have abandoned it"
                fails.append("%s is set but never read in PB" % token)

            print("  %-28s %5d %5d %5d   %s"
                  % (token, n_set, n_clr, n_rd, note))

    # ------------------------------------------------------------- coverage
    if have_pb:
        containers, owners = wheel_coverage()

        if owners:
            print()
            print("  PB weapons that offer modes, and whether the CURRENT one")
            print("  can be read from outside PB")
            print("  " + "-" * 62)

            # A weapon is covered when some row in the table is gated to it.
            # Both halves gate on the same shape of fragment: the GEAR table
            # for modes PB leaves on the player, and the ACS table for the
            # ones it keeps in a field on the weapon.
            gated = set()
            for f in ("loadout.txt", "acsmodes.txt"):
                src = read(os.path.join(ROOT, "csh_classes", f))
                for frag in re.findall(r'return "([a-z0-9_]+)";\s*//', src):
                    gated.add(frag)
                for frag in re.findall(r'case \d+:(?:\s*case \d+:)*\s*'
                                       r'return "([a-z0-9_]+)";', src):
                    gated.add(frag)

            cov = ncov = 0
            for w in sorted(owners):
                n = len(set(containers.get(owners[w], [])))
                if n == 0:
                    continue

                hit = [g for g in gated if g and g in w.lower()]
                if hit:
                    cov += 1
                    print("  %-24s %d wheel modes   readable via '%s'"
                          % (w, n, hit[0]))
                else:
                    ncov += 1
                    print("  %-24s %d wheel modes   HELD IN A WEAPON FIELD"
                          % (w, n))

            print("  %d of %d wheeled weapons have a readable mode"
                  % (cov, cov + ncov))

    # ------------------------------------------------- the ACS field names
    #
    # THE ROT RISK THIS AUDIT EXISTS FOR. The ACS library names PB's fields as
    # plain strings, which is exactly what keeps arcade unlinked - and it means
    # a field PB renames reads as 0 forever, silently, with the mode simply
    # never appearing. Nothing in the engine would say so.
    #
    # GetUserVariable also only handles int, float, bool, String and Name
    # (p_acs.cpp:4886-4894), so a field whose type PB changes to a struct or a
    # class pointer goes the same way.
    if have_pb:
        acs = read(os.path.join(ROOT, "tools", "acs", "csh_modes.acs"))
        fields = sorted(set(re.findall(r'GetUserVariable\s*\(\s*0\s*,\s*'
                                       r'"(\w+)"\s*\)', acs)))

        if fields:
            print()
            print("  fields the ACS library reads, against PB's source")
            print("  " + "-" * 62)

            ok_types = ("int", "bool", "string", "float", "double", "name")

            for f in fields:
                decl = None
                for base in (os.path.join(PB, "actors"),
                             os.path.join(PB, "zscript")):
                    for dirpath, _, names in os.walk(base):
                        for nm in names:
                            body = read(os.path.join(dirpath, nm))
                            m = re.search(r"(?m)^\s*([A-Za-z_][\w<>]*)\s+%s\s*[;,]"
                                          % f, body)
                            if m:
                                decl = (m.group(1), nm)
                                break
                        if decl:
                            break
                    if decl:
                        break

                if not decl:
                    print("  %-22s NOT DECLARED IN PB - reads 0 forever" % f)
                    fails.append("the ACS library reads '%s', which PB no "
                                 "longer declares" % f)
                    continue

                t, where = decl
                bad = t.lower() not in ok_types
                print("  %-22s %-8s %-28s %s"
                      % (f, t, where, "TYPE UNREADABLE BY ACS" if bad else ""))

                if bad:
                    fails.append("'%s' is a %s, which GetUserVariable cannot "
                                 "return" % (f, t))

    # --------------------------------------------- the owner gate's class names
    #
    # The gate is an EXACT class-name match now, which is what stops
    # `pb_autoshotgun` matching the pump shotgun's row. Exactness only helps if
    # the names are real: a typo, or a class PB renames, silently gates the row
    # off forever and the mode just never appears.
    if have_pb:
        owner_names = set()
        for f in ("loadout.txt", "acsmodes.txt"):
            src = read(os.path.join(ROOT, "csh_classes", f))
            for blob in re.findall(r'return "((?:pb_|[a-z])[a-z0-9_ ]*)";', src):
                for nm in blob.split():
                    if nm.startswith("pb_"):
                        owner_names.add(nm)

        if owner_names:
            print()
            print("  owner class names, against PB's source")
            print("  " + "-" * 62)

            declared = set()
            for base in (os.path.join(PB, "actors"), os.path.join(PB, "zscript")):
                for dirpath, _, names in os.walk(base):
                    for nm in names:
                        body = read(os.path.join(dirpath, nm))
                        for m in re.finditer(
                                r"(?im)^\s*(?:class|actor)\s+(\w+)\s*:", body):
                            declared.add(m.group(1).lower())

            for nm in sorted(owner_names):
                ok = nm in declared
                print("  %-26s %s" % (nm, "" if ok else "NOT A CLASS IN PB"))
                if not ok:
                    fails.append("the owner gate names '%s', which is not a "
                                 "class in PB - that row can never match" % nm)

    # ---------------------------------------------------- the weapon-name rule
    print()
    print("  weapon tags through CSH_Loadout.WeaponWord")
    print("  " + "-" * 62)

    lang = ""
    for nm in ("language.enu", "LANGUAGE.txt", "language.txt"):
        p = os.path.join(PB, nm)
        if os.path.isfile(p):
            lang = read(p)
            break

    tags = re.findall(r'^\s*(PB_[A-Z0-9_]+_TAG)\s*=\s*"([^"]+)"',
                      lang, re.M)

    # Weapon tags only. The ammo, armour and powerup tags share the naming
    # convention and are not what WeaponWord is ever handed.
    skip = ("HEALTH", "STIM", "MEDIKIT", "SPHERE", "ARMOR", "INVULN",
            "RADSUIT", "BLUR", "INFRARED", "BERSERK", "ALLMAP", "QUAD_",
            "HASTE", "BACKPACK", "MAG", "SHELL_", "ROCKET_", "CELL_",
            "FUEL", "GRENADE_", "MINE", "LAUNCHER_MISSILE",
            # pickups and ammo that share the _TAG convention and are never
            # handed to WeaponWord
            "DTECH_TAG", "QUICKLAUNCHER", "LEECH", "REVGUN", "PROXMINE",
            "STUNGRENADE", "FRAGGRENADE", "KEY", "SKULL", "CARD")

    seen = {}
    for name, tag in tags:
        if any(k in name for k in skip):
            continue

        word = weapon_word(tag)
        seen.setdefault(word, []).append(tag)
        print("  %-28s <- %s" % (word, tag))

    dupes = {w: t for w, t in seen.items() if len(t) > 1}
    if dupes:
        print()
        print("  words two weapons share (acceptable where the weapons are")
        print("  variants of each other, a defect where they are not):")
        for w in sorted(dupes):
            print("    %-24s %s" % (w, " | ".join(dupes[w])))

    if not tags:
        print("  no PB language lump found - nothing to check")

    print()
    if fails:
        print("FAIL")
        for f in fails:
            print("  - " + f)
        return 1

    print("OK - every mode row is a latch PB sets and reads.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
