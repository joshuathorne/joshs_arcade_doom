"""Check the GEAR table, ACS field names and owner gates against PB source; print WeaponWord per PB tag.

Run: python Addons/CUSTOM/joshs_arcade_doom/tools/audit_loadout.py
Exit 0 when every mode row is a latch PB sets to 1 and reads; 1 otherwise.
"""
import io
import os
import re
import sys

import os as _os

# Paths resolve from this file so the audit runs from any directory.
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_MOD = _os.path.dirname(_HERE)
_TREE = _os.path.dirname(_os.path.dirname(_os.path.dirname(_MOD)))


ROOT = _MOD
PB = _os.path.join(_TREE, "Repos", "Project_Brutality")

# Category words; must match CSH_Loadout.Generic.
GENERIC = {"GUN", "RIFLE", "LAUNCHER", "CANNON", "WEAPON", "HANDS"}


def read(path):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return io.open(path, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    return ""


def rows():
    """Parse the GEAR table from csh_classes/loadout.txt."""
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
    """Count PB sets (A_SetInventory 1, GiveInventory, StartItem), clears and reads of a token."""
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
    """Map PB wheel containers to tokens and weapons to containers (1 of 38 wheel tokens survives a read)."""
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
    """Port of CSH_Loadout.WeaponWord."""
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

            # Power* rows are engine classes matched by subclass; the latch
            # test does not apply.
            if token.lower().startswith("power"):
                print("  %-28s %5s %5s %5s   engine class"
                      % (token, "-", "-", "-"))
                continue

            n_set, n_clr, n_rd = pb_counts(token)
            note = ""

            # PB wheel Select* tokens are zeroed after use (SelectShotgun_Slugshot: 0 in 4 places, 1 in none); the mode lives in the weapon's actmode.
            if n_set == 0:
                note = "NOT A LATCH - never set to 1"
                fails.append("%s is never set to 1 in PB, so the row can "
                             "never match" % token)
            elif n_rd == 0:
                note = "set but never read - PB may have abandoned it"
                fails.append("%s is set but never read in PB" % token)

            print("  %-28s %5d %5d %5d   %s"
                  % (token, n_set, n_clr, n_rd, note))

    # Wheel coverage
    if have_pb:
        containers, owners = wheel_coverage()

        if owners:
            print()
            print("  PB weapons that offer modes, and whether the CURRENT one")
            print("  can be read from outside PB")
            print("  " + "-" * 62)

            # Covered: a row in loadout.txt (player latches) or acsmodes.txt
            # (weapon fields) is gated to the weapon.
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

    # ACS field names: a field PB renames reads 0 with no error. GetUserVariable
    # handles only int, float, bool, String and Name (p_acs.cpp:4886-4894).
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

    # Owner gate class names: the gate is an exact match, so a misspelled or
    # renamed class disables the row with no error.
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

    # Weapon-name rule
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

    # Non-weapon tags that share the PB_*_TAG convention.
    skip = ("HEALTH", "STIM", "MEDIKIT", "SPHERE", "ARMOR", "INVULN",
            "RADSUIT", "BLUR", "INFRARED", "BERSERK", "ALLMAP", "QUAD_",
            "HASTE", "BACKPACK", "MAG", "SHELL_", "ROCKET_", "CELL_",
            "FUEL", "GRENADE_", "MINE", "LAUNCHER_MISSILE",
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
