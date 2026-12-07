"""Compile tools/acs/csh_modes.acs to acs/CSHMODES.o; the .o is build output.
ACS reads PB weapon fields by name (GetUserVariable), so arcade loads without PB; citations are in the .acs header.
Run from E:\\M.Doom: python Addons/CUSTOM/joshs_arcade_doom/tools/make_acs.py"""
import io
import os
import subprocess
import sys

ROOT = os.path.join("Addons", "CUSTOM", "joshs_arcade_doom")
ACC = os.path.join("Tools", "acc", "acc.exe")
# tools/ is excluded from the pk3, so only the object ships. Autoloaded libraries are found only
# under acs/; at the root the engine reports "Could not find autoloaded ACS library CSHMODES".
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

    # acc needs -i for zcommon.acs.
    r = subprocess.run([ACC, "-i", inc, SRC, OUT],
                       capture_output=True, text=True)

    # acc prints its banner and its errors to stdout; the exit code decides.
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        raise SystemExit("acc failed (exit %d)" % r.returncode)

    size = os.path.getsize(OUT)

    # An object without the scripts loads clean and does nothing; script names are plain text in it.
    blob = io.open(OUT, "rb").read()
    want = [b"CSH_RD_ROCKET", b"CSH_RD_SGL", b"CSH_RD_SHOTGUN",
            b"CSH_RD_MINIGUN", b"CSH_RD_CRYO", b"CSH_RD_SIDEARM",
            b"CSH_RD_AKIMBO"]
    missing = [w.decode() for w in want if w not in blob]

    # LOADACS loads the lump as a library.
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
