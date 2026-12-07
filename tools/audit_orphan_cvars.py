"""Report config keys that no mod in the tree (sources and pk3s) declares, or declares only noarchive.
    python Addons/CUSTOM/joshs_arcade_doom/tools/audit_orphan_cvars.py <config.ini> [...] [--fix]
--fix backs each config up to <name>.orphanbak, then strips those keys.
Close the engine first; GZDoom rewrites the whole ini at exit.
Exit 0 = done, 2 = no config given. main() prints the usage line as __doc__ line [-4].
"""
import io, os, re, sys, glob, shutil, zipfile, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", "..", ".."))

# `server bool foo = x;` / `nosave noarchive int bar = y;`
DECL_RE = re.compile(
    r'^\s*(?:server|user|nosave)((?:\s+(?:noarchive|nosave|cheat|latch))*)\s+\w+\s+(\w+)',
    re.M | re.I)

# Noarchive keys are also dead: C_ArchiveCVars writes only CVAR_ARCHIVE
# (gameconfigfile.cpp:805-841), but ReadCVars applies any key with no flag test
# (:776-793), so a leftover key overrides the declared default.
# A name is noarchive-dead only when every declaration of it is noarchive;
# Axel's Arcade Doom also declares csh_ names.

# This tree's prefixes only. No mod declares maptitles_, so every such key is an orphan.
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
