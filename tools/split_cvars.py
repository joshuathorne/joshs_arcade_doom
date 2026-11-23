"""Consolidate every design constant into one labelled half of cvarinfo.txt.

The mod's ~230 cvars were interleaved: a player setting, then four constants,
then another setting, in feature order. That made the file unusable as what it
is meant to be - the one place to tune the mod - because tuning meant hunting
through settings, and the menu had grown to expose all of it.

After this the file has two halves, in this order:

    PLAYER SETTINGS    the ~53 the menu exposes, plus runtime data
    DESIGN CONSTANTS   the ~177 that define how the mod behaves,
                       grouped by system under banners

It is ONE file because the engine allows one: a second lump named CVARINFO in
a subdirectory is not picked up from a directory-loaded mod (tried 2026-11-10,
every moved cvar came back "unknown identifier" and the file was never
mentioned in the log). Root is the only place a CVARINFO lump is seen, and a
directory has one root, so a separate file is not available - the consolidation
has to be inside this one.

The constants also become `noarchive`. THE FILE IS THE SOURCE OF TRUTH: an
archived cvar is written into whoever's config and then silently overrides the
default edited here, which has already cost this tree two measurement runs.
The console still works for a live experiment; it just will not persist and
outrank the file.

Comment blocks travel with their declarations. Where one block documents both
a setting and a constant, it is copied into both halves with a marker, because
losing the explanation is worse than repeating it.

ONE SHOT, NOT A RE-SORTER. It returns the moment it sees the banner it
writes, so running it twice changes nothing - and so does running it after
somebody adds a cvar. 26 arrived with the cancel system on 2026-11-22 and this
reported "already consolidated" over all of them. A cvar added after the first
run sits where it was written; put it in the right half by hand, or delete the
banner and let this rebuild the file from scratch.

Run from E:\\M.Doom:
    python Addons/CUSTOM/joshs_arcade_doom/tools/split_cvars.py
"""
import io, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_dials import PLAYER

ROOT = os.path.join("Addons", "CUSTOM", "joshs_arcade_doom")
SRC = os.path.join(ROOT, "cvarinfo.txt")

DECL = re.compile(r"^\s*((?:server|user|nosave|noarchive|cheat|latch|\s)+?)\s*"
                  r"(bool|int|float|string|color)\s+(\w+)\s*=\s*([^;]*);")

BANNER = "//  DESIGN CONSTANTS - how the mod behaves. Not player settings."

GROUPS = [
    ("Damage composition and the shot states",
     ("damage", "headshot", "backstab", "airshot", "pointblank", "longshot",
      "overkill", "revenge", "critical", "scoped", "ads", "zone", "killvalue")),
    ("Scoring, the chain, and style",
     ("score", "val", "combo", "style", "burst", "chain", "multpop",
      "rankpop", "tag")),
    ("Grades and par", ("rank",)),
    ("Elemental status", ("elem",)),
    ("Counters, parry and the telegraph",
     ("counter", "parry", "telegraph", "mark")),
    ("Glory kills and champions", ("gk", "champ")),
    ("Slow motion", ("slowmo",)),
    ("Chain rewards", ("pwr", "powers")),
    ("Presentation and the results screen",
     ("callout", "fx", "floater", "hitmarker", "sting", "results", "tally",
      "sources", "records", "record", "commit", "set", "equip")),
]


def parse(text):
    recs, pending, decls = [], [], []
    for ln in text.split("\n"):
        if DECL.match(ln):
            decls.append(ln)
            continue
        if decls:
            recs.append((pending, decls)); pending, decls = [], []
        pending.append(ln)
    if decls or pending:
        recs.append((pending, decls))
    return recs


def bucket(name):
    g = name.split("_")[1] if len(name.split("_")) > 1 else name
    for i, (_, keys) in enumerate(GROUPS):
        if g in keys:
            return i
    return len(GROUPS)


def main():
    text = io.open(SRC, encoding="latin-1").read()
    before = {m.group(3): m.group(4).strip()
              for m in (DECL.match(l) for l in text.split("\n")) if m}

    if BANNER in text:
        print("already consolidated - nothing to do")
        return

    keep, move = [], []
    for comment, decls in parse(text):
        if not decls:
            keep.append((comment, []))
            continue
        p, c = [], []
        for d in decls:
            flags, _, name, _ = DECL.match(d).groups()
            runtime = "nosave" in flags or "noarchive" in flags
            if name in PLAYER or name.startswith("csh_last_") or runtime:
                p.append(d)
            else:
                c.append(d)
        note = []
        if p and c:
            note = ["// (shared note: the settings it also describes are in the",
                    "//  PLAYER SETTINGS half above)"]
        if p:
            keep.append((comment, p))
        if c:
            move.append((comment + note if p else comment, c))

    out = ["// " + "=" * 74,
           "//  Josh's Arcade Doom - console variables",
           "// " + "=" * 74,
           "//",
           "// Two halves. PLAYER SETTINGS are what the menu exposes - whether a",
           "// feature runs, where it sits, how loud it is. DESIGN CONSTANTS are",
           "// everything that defines how the mod BEHAVES, collected under their",
           "// own banner below and deliberately absent from the menu.",
           "//",
           "// tools/audit_dials.py fails if a constant turns up in the menu, or",
           "// if a player setting goes missing from it.",
           "// Re-run tools/split_cvars.py after adding cvars to re-sort them.",
           "",
           "// " + "-" * 74,
           "//  PLAYER SETTINGS",
           "// " + "-" * 74]

    for comment, decls in keep:
        body = "\n".join(comment).strip("\n")
        if body.strip():
            out.append(body)
        out.extend(decls)

    byg = {}
    for comment, decls in move:
        byg.setdefault(bucket(DECL.match(decls[0]).group(3)), []).append(
            (comment, decls))

    out += ["", "", "// " + "=" * 74, BANNER,
            "// " + "=" * 74,
            "//",
            "// THIS IS THE SOURCE OF TRUTH for every number below. All of it is",
            "// `noarchive` on purpose: an archived cvar gets written into a",
            "// config and then silently overrides the default edited here, which",
            "// has already cost this tree two measurement runs. The console still",
            "// takes a live value, it just will not persist and outrank the file.",
            ""]

    moved = 0
    for i, (title, _) in enumerate(GROUPS + [("Everything else", ())]):
        if i not in byg:
            continue
        out += ["", "// " + "-" * 74, "// " + title, "// " + "-" * 74]
        for comment, decls in byg[i]:
            body = "\n".join(comment).strip("\n")
            if body.strip():
                out.append(body)
            for d in decls:
                flags, typ, name, default = DECL.match(d).groups()
                flags = " ".join(w for w in flags.split() if w != "noarchive")
                out.append("%s noarchive %s\t%s = %s;" % (flags, typ, name, default))
                moved += 1

    io.open(SRC, "w", encoding="latin-1", newline="\n").write("\n".join(out) + "\n")

    after = {}
    for l in io.open(SRC, encoding="latin-1"):
        m = DECL.match(l)
        if m:
            after[m.group(3)] = m.group(4).strip()

    print("design constants consolidated : %d" % moved)
    print("player settings + runtime     : %d" % (len(after) - moved))
    lost = sorted(set(before) - set(after))
    gained = sorted(set(after) - set(before))
    changed = sorted(k for k in before if k in after and before[k] != after[k])
    print("lost %d   gained %d   default changed %d"
          % (len(lost), len(gained), len(changed)))
    for k in (lost + gained + changed)[:10]:
        print("   !!", k)
    if lost or gained or changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
