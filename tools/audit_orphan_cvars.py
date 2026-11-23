"""Find config keys that NO loaded mod declares any more, and optionally strip them.

WHY THIS EXISTS ALONGSIDE audit_stale_cvars.py. That one asks "does a present
value equal a default this mod once shipped" - it can only see cvars the mod
STILL declares. A cvar deleted outright is invisible to it, so the key sits in
the player's ini forever. Measured 2026-11-15: removing the counter telegraph
deleted 13 cvars and audit_stale_cvars reported "No stale defaults" while 71
dead lines sat across two configs.

They are inert - GZDoom keeps unknown keys in a mod section without binding
anything. The hazard is narrow and this tree has already been bitten by it: if a
later cvar reuses one of those names it inherits the stale value, which is
exactly how a stale csh_cancel_heavy=250 reported "0 heavy" for two runs after
its default became 100.

THE DECLARED UNIVERSE MUST INCLUDE PK3s. Cvars are declared inside archives as
well as in source directories - Axel's Arcade Doom, which this mod is forked
from, owns csh_* names of its own - and treating only the source trees as
authoritative would delete another mod's live settings. 337 CVARINFO lumps
across this tree declare 4266 cvars between them.

    python Addons/CUSTOM/joshs_arcade_doom/tools/audit_orphan_cvars.py <config.ini> [...] [--fix]

With --fix each config is copied to <name>.orphanbak beside itself before it is
rewritten. NEVER run it while the engine is open on that config: GZDoom rewrites
the whole ini at exit and would put every key back.
"""
import io, os, re, sys, glob, shutil, zipfile, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", "..", ".."))

# `server bool foo = x;` / `nosave noarchive int bar = y;`
DECL_RE = re.compile(
    r'^\s*(?:server|user|nosave)((?:\s+(?:noarchive|nosave|cheat|latch))*)\s+\w+\s+(\w+)',
    re.M | re.I)

# A SECOND KIND OF DEAD KEY: declared, but declared `noarchive`.
#
# C_ArchiveCVars only writes CVAR_ARCHIVE (gameconfigfile.cpp:805-841), so the
# engine can never put one of these in a config - but ReadCVars applies
# whatever it finds with no flag test at all (:776-793, FindCVar then
# SetGenericRep), so a key left behind from when the cvar WAS archived
# silently overrides a design constant for as long as the file exists. Found
# 18 of them across the Heretic and Hexen sections on 2026-11-23, one of them
# holding thv_range_tau at 1500 against a shipped 700.
#
# A name counts as noarchive-dead only when EVERY declaration of it in the
# tree is noarchive: `csh_` is also Axel's Arcade Doom's prefix, and deleting
# a key another mod legitimately archives would take a live setting with it.

# Only this tree's own prefixes. An undeclared key belonging to some other
# author's mod is none of our business and may well be declared somewhere this
# scan cannot see.
# maptitles_ is here although no mod declares it any more: map_titles was
# absorbed into this one on 2026-11-15, so every maptitles_ key in every
# config is an orphan by definition and this is what clears them.
PREFIXES = ("parry_", "csh_", "parryrange_", "thv_", "maptitles_")
KEY_RE = re.compile(r'^((?:%s)[A-Za-z0-9_]+)=' %
                    "|".join(p.rstrip("_") + "_" for p in PREFIXES))


def declared_universe(verbose=False):
    found, archivable, sources = set(), set(), []

    def take(text):
        names = set()
        for flags, name in DECL_RE.findall(text):
            names.add(name)
            if 'noarchive' not in flags.lower():
                archivable.add(name)
        return names

    for pat in ("Addons/**/CVARINFO", "Addons/**/cvarinfo.txt",
                "Mods/**/CVARINFO", "Mods/**/cvarinfo.txt"):
        for p in glob.glob(os.path.join(ROOT, pat), recursive=True):
            try:
                t = io.open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            names = take(t)
            found |= names
            if names:
                sources.append(os.path.relpath(p, ROOT))

    for pat in ("Addons/**/*.pk3", "Mods/**/*.pk3", "Addons/**/*.wad"):
        for p in glob.glob(os.path.join(ROOT, pat), recursive=True):
            if not zipfile.is_zipfile(p):
                continue
            try:
                z = zipfile.ZipFile(p)
            except Exception:
                continue
            for n in z.namelist():
                if os.path.basename(n).lower() in ("cvarinfo", "cvarinfo.txt"):
                    try:
                        t = z.read(n).decode("utf-8", "ignore")
                    except Exception:
                        continue
                    names = take(t)
                    found |= names
                    if names:
                        sources.append(os.path.relpath(p, ROOT))
            z.close()

    dead = found - archivable

    if verbose:
        print("CVARINFO lumps scanned : %d" % len(sources))
        print("cvars declared anywhere: %d" % len(found))
        print("of those, never archived anywhere: %d" % len(dead))
    return found, dead


def main(argv):
    fix = "--fix" in argv
    configs = [a for a in argv[1:] if not a.startswith("--")]

    if not configs:
        print(__doc__.strip().splitlines()[-4].strip())
        return 2

    declared, noarchive = declared_universe(verbose=True)
    print()

    hits = collections.Counter()
    total = 0

    for cfg in configs:
        if not os.path.exists(cfg):
            print("no such config: %s" % cfg)
            continue

        raw = io.open(cfg, encoding="utf-8", errors="ignore", newline="").read()
        keep, dropped = [], []

        for ln in raw.split("\n"):
            m = KEY_RE.match(ln.strip())
            if m and (m.group(1) not in declared or m.group(1) in noarchive):
                dropped.append(m.group(1))
                hits[m.group(1)] += 1
                continue
            keep.append(ln)

        if not dropped:
            print("%-46s clean" % os.path.basename(cfg))
            continue

        total += len(dropped)
        print("%-46s %3d orphan line(s)" % (os.path.basename(cfg), len(dropped)))

        if fix:
            shutil.copy2(cfg, cfg + ".orphanbak")
            io.open(cfg, "w", encoding="utf-8", newline="").write("\n".join(keep))

    if not total:
        print("\nNo orphans - every key is declared by something in the tree.")
        return 0

    print("\n%s %d line(s), %d distinct key(s):" %
          ("REMOVED" if fix else "WOULD REMOVE (pass --fix)", total, len(hits)))
    for k, n in sorted(hits.items()):
        print("   %-28s x%d" % (k, n))

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
