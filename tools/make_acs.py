"""Compile acs/csh_modes.acs to the CSHMODES lump.

The compiled object is BUILD OUTPUT, like the PNGs and WAVs: edit the .acs and
re-run this, never the .o.

Why there is ACS in a ZScript mod at all: six of Project Brutality's weapons
keep their fire mode in a field on the weapon class, and ZScript cannot read a
field without a compile-time cast to the owning class - which would stop arcade
loading without PB. ACS's GetUserVariable resolves a field by NAME at runtime,
so the PB-specific names live in the .acs as plain strings and arcade links to
nothing. The header of csh_modes.acs carries the citations.

Run from E:\\M.Doom:
    python Addons/CUSTOM/joshs_arcade_doom/tools/make_acs.py
"""
import io
import os
import subprocess
import sys

ROOT = os.path.join("Addons", "CUSTOM", "joshs_arcade_doom")
ACC = os.path.join("Tools", "acc", "acc.exe")
# The SOURCE lives under tools/, which is excluded when the pk3 is built, so
# only the compiled object ships. The object must sit in acs/ - the engine
# could not find it at the archive root and said so:
# "Could not find autoloaded ACS library CSHMODES". PB ships RLACS.o and the
# rest the same way.
SRC = os.path.join(ROOT, "tools", "acs", "csh_modes.acs")
OUT = os.path.join(ROOT, "acs", "CSHMODES.o")
LOADACS = os.path.join(ROOT, "loadacs.txt")


def main():
    if not os.path.isfile(ACC):
        raise SystemExit("no ACS compiler at %s" % ACC)
    if not os.path.isfile(SRC):
        raise SystemExit("no source at %s" % SRC)

    inc = os.path.dirname(ACC)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    # acc writes its object beside the source unless told otherwise, and it
    # needs -i for zcommon.acs.
    r = subprocess.run([ACC, "-i", inc, SRC, OUT],
                       capture_output=True, text=True)

    # acc prints its banner to stdout on success AND failure, so the exit code
    # is what decides. It also reports errors on stdout rather than stderr.
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        raise SystemExit("acc failed (exit %d)" % r.returncode)

    size = os.path.getsize(OUT)

    # A compiled object with no scripts in it loads clean and does nothing -
    # the same silent-failure shape as an unregistered EventHandler. The script
    # names are in the object as plain text, so this can check.
    blob = io.open(OUT, "rb").read()
    want = [b"CSH_RD_ROCKET", b"CSH_RD_SGL", b"CSH_RD_SHOTGUN",
            b"CSH_RD_MINIGUN", b"CSH_RD_CRYO", b"CSH_RD_SIDEARM",
            b"CSH_RD_AKIMBO"]
    missing = [w.decode() for w in want if w not in blob]

    # LOADACS is what makes the lump a library rather than dead weight.
    lib = ""
    if os.path.isfile(LOADACS):
        lib = io.open(LOADACS, encoding="utf-8-sig").read()

    if "CSHMODES" not in lib.upper():
        io.open(LOADACS, "w", encoding="utf-8", newline="\n").write("CSHMODES\n")
        print("  wrote %s" % LOADACS)

    print("make_acs")
    print("  %-28s %d bytes" % (OUT, size))
    print("  scripts found in object  %d of %d" % (len(want) - len(missing),
                                                   len(want)))

    if missing:
        raise SystemExit("FAIL: not in the object: %s" % ", ".join(missing))

    print("\nOK - all scripts compiled and LOADACS names the library.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
