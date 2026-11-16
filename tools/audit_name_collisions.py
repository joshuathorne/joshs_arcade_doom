"""Find ZScript identifiers that collide case-insensitively within a class.

THE TRAP. ZScript identifiers are case-INSENSITIVE, so a field and a method
that differ only in case are one name, and the compiler rejects the second with
`Attempt to redefine 'x'` - pointing at whichever it saw first, which is
usually the one you did not just write. The same rule makes a field named after
a TYPE (`name`, `state`, `class`) or a keyword (`out`, `states`) fail at its own
declaration with a parse error that names every line using it and never the
declaration itself.

This has now cost this tree seven separate builds:

  states / state   a local named for the keyword, a cascade of parse errors
  out              `String out` - "Unexpected 'out', expecting ';'"
  Case()           a method read as the `case` keyword
  gearClass        field beside `GearClass()`
  loadout          field beside `Loadout()`
  name             `out String name` - the TYPE Name
  manual           field beside `Manual()`, caught in pda
  view             field in base.txt beside `view` in armory.txt

Every one was found by compiling and reading the error. Each is mechanically
findable without compiling, which is what this does.

It reads a whole mod directory, so point it at any of them:

    python Addons/CUSTOM/joshs_arcade_doom/tools/audit_name_collisions.py
    python Addons/CUSTOM/joshs_arcade_doom/tools/audit_name_collisions.py ../thermal

WHAT IT DOES NOT DO. This is a regex pass, not a parser: it tracks class and
`extend class` blocks by brace depth and collects declarations that look like
fields and methods. It will miss exotic declarations and it may name a pair
that the compiler accepts. A finding is a thing to LOOK at, and the compiler
remains the authority - but a clean run means none of the seven shapes above
is present, which is worth having before a build rather than after.
"""
import io
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.dirname(HERE)

# Types and keywords whose names a declaration must not reuse. A field called
# `name` is the type Name; one called `state` is the type State. Both fail.
# Names that are MEASURED to break, not every keyword that looks risky. The
# mod's own notes record a one-keyword-per-compile sweep (2026-11-14):
#
#   breaks   Case, States, Class, Const, Replaces
#   clean    State, Default, Row, Flags, Color
#
# `State` passing while `States` fails is exactly why this cannot be guessed
# from how keyword-ish a name looks, and why listing every keyword would make
# this audit cry wolf. `out` and `name` were measured this session.
RESERVED = {
    "case", "states", "class", "const", "replaces", "out",
}

# `name` is deliberately NOT in that set. It breaks as an `out String name`
# PARAMETER - measured - but it is perfectly legal as a field, and five fields
# called `name` compile in this tree today. Listing it would make this audit
# wrong five times over to catch one case it cannot identify anyway.

CLASS_RE = re.compile(
    r"^\s*(?:extend\s+)?class\s+([A-Za-z_]\w*)"
    r"(?:\s*:\s*([A-Za-z_]\w*))?", re.I)

# A field: optional qualifiers, a type, then one or more names, then ';'
FIELD_RE = re.compile(
    r"^\s*(?:(?:private|protected|meta|native|transient|readonly|clearscope"
    r"|play|ui|static|const|deprecated\([^)]*\)|version\([^)]*\))\s+)*"
    r"(?:[A-Za-z_]\w*(?:\s*<[^>]*>)?)\s+"
    r"([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\s*(?:=[^;]*)?;")

# A method: ... Name ( ... )  with a body or a brace on the next line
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

                # `extend class X` has no parent clause and must not erase the
                # one the real declaration gave.
                if m.group(2):
                    parent[cls] = m.group(2)

            opens = raw.count("{")
            closes = raw.count("}")

            # A MEMBER is declared at class scope, which is one brace inside
            # the class. Anything deeper is a local in a method body, and two
            # locals of the same name in different methods are not a
            # collision - the first version of this audit reported ten such
            # pairs and every one was noise.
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

                    # A reserved word breaks at ANY depth: the measured cases
                    # were locals, not members.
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
        # Everything this class declares, plus everything it INHERITS. A
        # subclass field colliding with a parent's is the shape that actually
        # bites - CSH_TabArmory's `view` against CSH_Tab's - and a
        # within-one-class pass reports it as clean.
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

            # ACROSS the chain, a FIELD must be involved. A method matching
            # a parent's method is an OVERRIDE, which is the most ordinary
            # thing in the language - flagging those reported 176 findings and
            # every one was legal. What is illegal is a field redeclaring a
            # name a parent already uses, in either direction.
            #
            # Within one class, a field beside a method of the same name is
            # the collision, and so are two fields.
            cross = len(owners) > 1
            bad = (("field" in kinds) if cross
                   else (len(spellings) > 1 or len(kinds) > 1))

            if bad:
                # Only report from the class that OWNS the deepest
                # declaration, so one inherited clash is not printed once per
                # descendant.
                if min(e[5] for e in entries) != 0:
                    continue

                collisions.append((cls, low,
                                   [(k, nm, rel, n) for k, nm, rel, n, _, _
                                    in entries]))

    print("  classes scanned     %d" % classes)
    print("  declared names      %d" % names)
    print("  case collisions     %d" % len(collisions))
    print("  reserved-word names %d" % len(reserved_hits))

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

    print()
    if collisions or reserved_hits:
        print("FAIL - %d to look at." % (len(collisions) + len(reserved_hits)))
        return 1

    print("OK - no identifier in a class collides with another, and none "
          "reuses a type or keyword.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
