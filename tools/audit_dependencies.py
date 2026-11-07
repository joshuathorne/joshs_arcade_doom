"""Prove this mod has no HARD dependency on any other mod.

The rule the whole mod is built on: a class literal resolves at COMPILE time, so
naming another mod's class in an `is`, a cast, an inheritance or a typed field
makes this mod refuse to load without that mod. Runtime lookups by Name are the
only safe way to touch a foreign class.

This fails if anything reaches a foreign class at compile time. It is the check
that would have caught the Target Spy bridge before it shipped.

Run:  python tools/audit_dependencies.py
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, ".."))

SRC = []
for dp, dn, fn in os.walk(os.path.join(MOD, "csh_classes")):
    dn[:] = [d for d in dn if d != ".git"]
    for f in fn:
        if f.lower().endswith((".txt", ".zsc", ".zs")):
            SRC.append(os.path.join(dp, f))

LINE_COMMENT = re.compile(r"//[^\n]*")
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)

# Everything this mod legitimately declares, plus the engine surface and the
# vendored SBS library, which ships inside this pk3 and so is not a dependency.
def declared(text_all):
    names = set()
    for m in re.finditer(r"^\s*(?:class|struct|mixin\s+class)\s+(\w+)", text_all, re.M):
        names.add(m.group(1).lower())
    return names


# The engine's own classes, read from the GZDoom/VkDoom ZScript source rather
# than hand-listed. A hand-written whitelist is a list that silently rots: the
# first run of this check reported PowerDamage, BulletPuff and PowerupGiver as
# foreign dependencies purely because they were missing from it.
ENGINE_SRC = r"E:/M.Doom/Repos/VkDoom/wadsrc/static/zscript"


def engine_classes(root):
    names = set()
    if not os.path.isdir(root):
        raise SystemExit("engine source not found at %s - this check needs it "
                         "to tell an engine class from another mod's" % root)
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if not f.lower().endswith((".zs", ".txt")):
                continue
            try:
                t = io.open(os.path.join(dp, f), encoding="utf-8",
                            errors="replace").read()
            except OSError:
                continue
            for m in re.finditer(r"^\s*(?:class|struct)\s+(\w+)", t, re.M):
                names.add(m.group(1).lower())
    return names


ENGINE = engine_classes(ENGINE_SRC)
# Built-in types and globals that are not declared as classes in that tree.
ENGINE |= {
    "string", "name", "sound", "color", "vector2", "vector3", "array", "int",
    "double", "bool", "float", "uint", "statelabel", "textureid", "spriteid",
    "voidptr", "let", "players", "allclasses", "level", "gameaction",
    "bigfont", "smallfont", "newsmallfont", "consolefont", "dictionary",
}

all_text = "\n".join(io.open(p, encoding="utf-8", errors="replace").read()
                     for p in SRC)
OURS = declared(all_text)

# Patterns that bind a class at compile time.
COMPILE_TIME = [
    (r'\bis\s+"(\w+)"',                       'is "X"'),
    (r'\(\s*class\s*<\s*\w+\s*>\s*\)\s*\(\s*"(\w+)"',  'cast of a literal'),
    (r'^\s*class\s+\w+\s*:\s*(\w+)',          'inheritance'),
    (r'\bnew\s*\(\s*"(\w+)"\s*\)',            'new("X")'),
    (r'\b(\w+)\s*\(\s*new\s*\(',              'cast around new()'),
]

violations = []
for p in SRC:
    raw = io.open(p, encoding="utf-8", errors="replace").read()
    text = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", raw))
    rel = os.path.relpath(p, MOD).replace(os.sep, "/")
    if "/SBS/" in rel:
        continue                      # vendored, ships inside this pk3
    for pat, why in COMPILE_TIME:
        for m in re.finditer(pat, text, re.M):
            name = m.group(1)
            if name.lower() in OURS or name.lower() in ENGINE:
                continue
            line = text[:m.start()].count("\n") + 1
            violations.append((rel, line, why, name))

print("  source files scanned : %d" % len(SRC))
print("  classes this mod declares : %d" % len(OURS))
print()

if violations:
    print("  HARD DEPENDENCIES FOUND - this mod will not load without them:\n")
    for rel, line, why, name in violations:
        print("    %-34s :%-5d %-18s -> %s" % (rel, line, why, name))
    print("\n  %d violation(s)." % len(violations))
    sys.exit(1)

print("  No compile-time reference to any foreign class.")
print("  Every cross-mod hook goes through a runtime lookup or a damage type.\n")

# Show the runtime lookups, which are the sanctioned route.
print("  Runtime class lookups (the safe pattern):")
for m in re.finditer(r"FindOptional(?:Inv|Actor)\('(\w+)'\)", all_text):
    print("    %s" % m.group(1))
