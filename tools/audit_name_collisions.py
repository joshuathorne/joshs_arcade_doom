"""Finds ZScript member names that collide case-insensitively across a class chain, reserved-word names,
and classes named like a cvar (a read of `csh_look` beside class CSH_Theme fails: "Invalid global identifier").
Run: python audit_name_collisions.py [mod-dir ...] (default: this mod). Regex-based; the compiler is authoritative.
Exit 0 = clean, 1 = findings.
"""
import io
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.dirname(HERE)

# Declaration names measured to fail compilation. Measured clean: State,
# Default, Row, Flags, Color, and `name` as a field (it fails only as an out parameter).
RESERVED = {
    "case", "states", "class", "const", "replaces", "out",
}

CLASS_RE = re.compile(
    r"^\s*(?:extend\s+)?class\s+([A-Za-z_]\w*)"
    r"(?:\s*:\s*([A-Za-z_]\w*))?", re.I)

# A field: optional qualifiers, a type, then one or more names, then ';'
FIELD_RE = re.compile(
    r"^\s*(?:(?:private|protected|meta|native|transient|readonly|clearscope"
    r"|play|ui|static|const|deprecated\([^)]*\)|version\([^)]*\))\s+)*"
    r"(?:[A-Za-z_]\w*(?:\s*<[^>]*>)?)\s+"
    r"([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\s*(?:=[^;]*)?;")

# A method: qualifiers, return type(s), then `Name (`.
METHOD_RE = re.compile(
    r"^\s*(?:(?:private|protected|virtual|override|native|static|action"
    r"|clearscope|play|ui|const|final|deprecated\([^)]*\)|version\([^)]*\))\s+)*"
    r"(?:[A-Za-z_]\w*(?:\s*<[^>]*>)?(?:\s*,\s*[A-Za-z_]\w*)*)\s+"
    r"([A-Za-z_]\w*)\s*\(")

SKIP_DIRS = {".git", "__pycache__", "tools", "SBS"}


def zfiles(root):
    for dp, dirs, fs in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in fs:
            if f.lower().endswith((".txt", ".zs", ".zsc", ".zc")):
                yield os.path.join(dp, f)


def read(p):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return io.open(p, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    return ""


def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def scan(roots):
    # class -> lowered name -> [(kind, spelling, file, line)]
    decls = defaultdict(lambda: defaultdict(list))
    parent = {}
    reserved_hits = []

    for root in roots:
      for path in zfiles(root):
        body = strip_comments(read(path))
        rel = os.path.relpath(path, root).replace(os.sep, "/")

        cls = None
        depth = 0
        class_depth = None

        for n, raw in enumerate(body.split("\n"), 1):
            m = CLASS_RE.match(raw)
            if m:
                cls = m.group(1)
                class_depth = depth

                # `extend class X` has no parent clause; keep the declared one.
                if m.group(2):
                    parent[cls] = m.group(2)

            opens = raw.count("{")
            closes = raw.count("}")

            # Members sit one brace inside the class; deeper declarations are
            # method locals and never collide across methods.
            at_class_scope = (cls is not None and class_depth is not None
                              and depth == class_depth + 1)

            if cls is not None:
                found = []

                mm = METHOD_RE.match(raw)
                if mm:
                    found.append(("method", mm.group(1)))
                else:
                    fm = FIELD_RE.match(raw)
                    if fm:
                        for nm in re.split(r"\s*,\s*", fm.group(1)):
                            found.append(("field", nm))

                for kind, nm in found:
                    low = nm.lower()

                    # Reserved words fail at any depth, locals included.
                    if low in RESERVED:
                        reserved_hits.append((nm, kind, rel, n, cls))

                    if at_class_scope:
                        decls[cls][low].append((kind, nm, rel, n))

            depth += opens - closes

            if cls is not None and class_depth is not None \
                    and depth <= class_depth and closes:
                cls = None
                class_depth = None

    return decls, parent, reserved_hits


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    roots = [os.path.abspath(a) for a in args] or [DEFAULT]

    for r in roots:
        if not os.path.isdir(r):
            raise SystemExit("not a directory: %s" % r)

    root = roots[0]

    decls, parent, reserved_hits = scan(roots)

    print("audit_name_collisions - %s" % os.path.basename(root))
    print("=" * 66)

    classes = len(decls)
    names = sum(len(v) for v in decls.values())

    collisions = []
    for cls in sorted(decls):
        # Pool the class's own and inherited declarations; subclass fields can
        # collide with a parent's (CSH_TabArmory `view` vs CSH_Tab).
        chain = []
        seen = set()
        c = cls
        while c and c not in seen:
            seen.add(c)
            chain.append(c)
            c = parent.get(c)

        pooled = defaultdict(list)
        for i, c in enumerate(chain):
            for low, entries in decls.get(c, {}).items():
                for kind, nm, rel, n in entries:
                    pooled[low].append((kind, nm, rel, n, c, i))

        for low, entries in sorted(pooled.items()):
            spellings = {e[1] for e in entries}
            kinds = {e[0] for e in entries}
            owners = {e[4] for e in entries}

            if len(entries) < 2:
                continue

            # Across the chain a field must be involved (method-method is an
            # override). Within one class, any differing spelling or kind collides.
            cross = len(owners) > 1
            bad = (("field" in kinds) if cross
                   else (len(spellings) > 1 or len(kinds) > 1))

            if bad:
                # Report only from a class that declares one of the pair, so
                # descendants do not repeat it.
                if min(e[5] for e in entries) != 0:
                    continue

                collisions.append((cls, low,
                                   [(k, nm, rel, n) for k, nm, rel, n, _, _
                                    in entries]))

    # Classes named like a cvar of the same mod, case-insensitively.
    cvars = {}
    cv_re = re.compile(r"^\s*(?:[a-z]+\s+)*(?:int|bool|float|string|color)\s+([A-Za-z_]\w*)\s*=", re.I)
    for r in roots:
        cp = os.path.join(r, "cvarinfo.txt")
        if os.path.isfile(cp):
            for line in read(cp).splitlines():
                m = cv_re.match(line.split("//")[0])
                if m:
                    cvars[m.group(1).lower()] = m.group(1)
    shadowed = sorted((c, cvars[c.lower()]) for c in decls if c.lower() in cvars)

    print("  classes scanned     %d" % classes)
    print("  declared names      %d" % names)
    print("  case collisions     %d" % len(collisions))
    print("  reserved-word names %d" % len(reserved_hits))
    print("  classes named as cvars %d" % len(shadowed))

    if collisions:
        print()
        print("  COLLISIONS - the compiler takes these as one name:")
        for cls, low, entries in collisions:
            print("    %s :: %s" % (cls, low))
            for kind, nm, rel, n in entries:
                print("        %-7s %-24s %s:%d" % (kind, nm, rel, n))

    if reserved_hits:
        print()
        print("  RESERVED - a type or keyword reused as a declaration:")
        for nm, kind, rel, n, cls in reserved_hits:
            print("    %-14s %-7s %s:%d  (in %s)" % (nm, kind, rel, n, cls))

    if shadowed:
        print()
        print("  CLASS = CVAR - a read of the cvar fails beside the class:")
        for c, v in shadowed:
            print("    class %-24s cvar %s" % (c, v))

    print()
    if collisions or reserved_hits or shadowed:
        print("FAIL - %d to look at." % (len(collisions) + len(reserved_hits) + len(shadowed)))
        return 1

    print("OK - no identifier in a class collides with another, and none "
          "reuses a type or keyword.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
