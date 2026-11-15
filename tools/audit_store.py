"""Every cvar this mod WRITES at runtime must be `nosave`.

Not a style rule. A `server` cvar carries CVAR_SERVERINFO, and the engine
routes every change to one through D_SendServerInfoChange
(c_cvars.cpp:291, d_netinfo.cpp:654), which writes the WHOLE VALUE into the
shared network and demo command stream via Net_WriteString. The packet buffer
is MAX_MSGLEN = 14000 (i_net.h:23); overflowing it is

    I_FatalError("Netbuffer overflow!")          i_net.cpp:231

and the engine's own source carries a FIXME admitting the check lands after the
overrun. This mod writes multi-hundred-byte strings on a 20 second clock, and
csh_last_tally has no cap at all - one row per species killed on the map.

There is a second failure on the same declaration: in co-op a non-host client
hits the "Only setting controllers can change server CVAR" branch, so the write
is silently DROPPED and the console is spammed every 20 seconds.

Five cvars were `server` when this was written. The fix is one word each, and
this audit exists so the next data table cannot be added with the wrong one.

`user` is refused for the same reason - CVAR_USERINFO is also transmitted.

Run from the mod root:  python tools/audit_store.py
"""
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(p):
    for enc in ("utf-8", "latin-1"):
        try:
            return io.open(os.path.join(ROOT, p), encoding=enc).read()
        except UnicodeDecodeError:
            continue
    raise SystemExit("cannot read " + p)


def declarations():
    """name -> (scope, line number) for every csh_ cvar in CVARINFO."""
    out = {}
    src = read("cvarinfo.txt")
    pat = re.compile(r"^\s*(server|user|nosave)\b[^\n]*?\b(csh_\w+)", re.M)
    for m in pat.finditer(src):
        line = src.count("\n", 0, m.start()) + 1
        out[m.group(2)] = (m.group(1), line)
    return out


def written():
    """Every csh_ cvar the mod's own ZScript writes, with where.

    Two shapes are looked for, because the tree uses both:

        let c = CVar.FindCVar('name');  ... c.SetString(...)
        SetCVarInt('name', value)

    The first is matched by proximity rather than by following the variable:
    a FindCVar whose name is used with a Set* within the next 25 lines. That
    over-reports a read-only lookup sitting just above an unrelated write,
    which is the safe direction for an audit whose failure mode is a crash in
    somebody else's netgame.
    """
    hits = {}
    for base, _, files in os.walk(os.path.join(ROOT, "csh_classes")):
        for f in sorted(files):
            if not f.endswith((".txt", ".zsc")):
                continue
            rel = os.path.relpath(os.path.join(base, f), ROOT).replace("\\", "/")
            lines = read(rel).split("\n")

            for i, line in enumerate(lines):
                for m in re.finditer(r"SetCVar\w*\(\s*'(csh_\w+)'", line):
                    hits.setdefault(m.group(1), []).append((rel, i + 1))

                m = re.search(r"FindCVar\(\s*'(csh_\w+)'", line)
                if not m:
                    continue
                window = "\n".join(lines[i:i + 25])
                if re.search(r"\.\s*Set(String|Int|Bool|Float)\s*\(", window):
                    hits.setdefault(m.group(1), []).append((rel, i + 1))
    return hits


def main():
    decl = declarations()
    hits = written()

    bad = []
    for name in sorted(hits):
        scope, dline = decl.get(name, ("UNDECLARED", 0))
        if scope != "nosave":
            bad.append((name, scope, dline, hits[name]))

    print("  csh_ cvars declared      %d" % len(decl))
    print("  written by this mod      %d" % len(hits))
    print("  of those, not `nosave`   %d" % len(bad))
    print()

    if not bad:
        print("OK - every cvar this mod writes is `nosave`, so none of them is")
        print("     transmitted across the wire or into a demo.")
        return 0

    for name, scope, dline, where in bad:
        print("FAIL %s is `%s` (cvarinfo.txt:%d) but is written at:" %
              (name, scope, dline))
        for rel, ln in where[:4]:
            print("       %s:%d" % (rel, ln))
        print("     -> declare it `nosave`. See this file's header.")
        print()

    return 1


if __name__ == "__main__":
    sys.exit(main())
