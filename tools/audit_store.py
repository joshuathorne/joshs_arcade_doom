"""Fail when a csh_ cvar this mod writes at runtime is declared without `nosave`.
`server` and `user` cvars are written into the net and demo stream; overflowing MAX_MSGLEN 14000 is fatal.
Run from the mod root: python tools/audit_store.py   (exit 1 on a violation)"""
# c_cvars.cpp:291 -> D_SendServerInfoChange (d_netinfo.cpp:654); MAX_MSGLEN at i_net.h:23, fatal at i_net.cpp:231.
# A co-op non-host client drops the write with "Only setting controllers can change server CVAR".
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
    """csh_ cvars written by this mod; a FindCVar counts when a Set* follows within 25 lines."""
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
