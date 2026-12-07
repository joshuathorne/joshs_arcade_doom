"""Fail when a graphic whose lump name is truncated or colliding is referenced by bare name.
Lump names truncate to 8 chars (filesystem.cpp:114-172; texturemanager.cpp:456); a path resolves through CheckNumForFullName (texturemanager.cpp:244-250).
Run: python tools/audit_art_names.py   (exit 1 on a violation)"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))
ART = os.path.join(MOD, "graphics")

LINE_COMMENT = re.compile(r"//[^\n]*")
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
STRING_LIT = re.compile(r'"([^"\n]*)"')

SRC = []
for sub in (os.path.join(MOD, "csh_classes"),):
    if not os.path.isdir(sub):
        continue
    for dp, dn, fn in os.walk(sub):
        dn[:] = [d for d in dn if d != ".git"]
        for f in fn:
            if f.lower().endswith((".txt", ".zsc", ".zs")):
                SRC.append(os.path.join(dp, f))
for root in ("zscript.txt", "menudef.txt", "fontdefs.txt", "language.txt"):
    p = os.path.join(MOD, root)
    if os.path.isfile(p):
        SRC.append(p)

# MENUDEF and LANGUAGE strings are identifiers, so they count for path references only.
# fontdefs.txt glyph names are bare lump references and stay scanned.
NO_BARE = {"menudef.txt", "language.txt"}


def short(stem):
    return stem[:8].upper()


art = {}            # relative path -> stem
for dp, dn, fn in os.walk(ART):
    for f in fn:
        if not f.lower().endswith((".png", ".lmp", ".jpg", ".imgz")):
            continue
        rel = os.path.relpath(os.path.join(dp, f), MOD).replace(os.sep, "/")
        art[rel] = os.path.splitext(f)[0]

groups = {}
for rel, stem in art.items():
    groups.setdefault(short(stem), []).append(rel)
colliding = {k: v for k, v in groups.items() if len(v) > 1}

lits = []
for p in SRC:
    raw = io.open(p, encoding="utf-8", errors="replace").read()
    text = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", raw))
    rel = os.path.relpath(p, MOD).replace(os.sep, "/")
    for m in STRING_LIT.finditer(text):
        lits.append((rel, text[:m.start()].count("\n") + 1, m.group(1)))

paths = set()
bare = {}           # lowercased bare literal -> [(file, line)]
for rel, line, s in lits:
    if not s:
        continue
    if "/" in s:
        paths.add(s.lower())
    elif os.path.basename(rel) not in NO_BARE:
        bare.setdefault(s.lower(), []).append((rel, line))

errors = []
unreferenced = []

for rel, stem in sorted(art.items()):
    refd = rel.lower() in paths
    for form in (stem.lower(), short(stem).lower()):
        if form in bare:
            if len(stem) > 8 or short(stem) in colliding:
                for f, l in bare[form]:
                    errors.append((f, l, form, rel))
    if not refd:
        unreferenced.append(rel)

print("  graphics files            : %d" % len(art))
print("  colliding 8-char lumps    : %d groups, %d files"
      % (len(colliding), sum(len(v) for v in colliding.values())))
print("  path-form references      : %d" % len(paths))
print()

if errors:
    print("  BARE NAME ON A TRUNCATED OR COLLIDING GRAPHIC - resolves to the")
    print("  wrong file or to nothing, with no error at load:\n")
    for f, l, form, rel in errors:
        print('    %-34s :%-5d "%s"  ->  %s' % (f, l, form, rel))
    print("\n  %d violation(s). Reference it by path: \"%s\"." % (len(errors), rel))
    sys.exit(1)

print("  Every colliding graphic is referenced only by path, so the engine")
print("  resolves it through CheckNumForFullName and the collisions are inert.")

if unreferenced:
    print("\n  Not referenced from source (%d) - generated art drawn by a name"
          "\n  built at runtime, or dead files:" % len(unreferenced))
    for rel in unreferenced[:12]:
        print("    %s" % rel)
    if len(unreferenced) > 12:
        print("    ... and %d more" % (len(unreferenced) - 12))
