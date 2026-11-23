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

# zscript.txt is source too, not just an include list: the top-level consts
# (`backstab_threshold`, the `csh_sounds` table) live there. Walking only
# csh_classes/ made every one of them look undeclared.
ROOT_ZS = os.path.join(MOD, "zscript.txt")
if os.path.isfile(ROOT_ZS):
    SRC.append(ROOT_ZS)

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
            # re.I because ZScript keywords are case-insensitive and the
            # engine tree uses both spellings. Without it this missed 50
            # engine classes declared as `Class` - among them VisualThinker,
            # which the comic word inherits from - and reported each as a
            # HARD DEPENDENCY on another mod. The whole point of this audit is
            # telling an engine class from a foreign one, so a miss here is
            # a false accusation, not a gap.
            for m in re.finditer(r"^\s*(?:class|struct)\s+(\w+)", t, re.M | re.I):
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

# THERE IS NO PREREQUISITE. This mod names no class from any other mod, the
# PDA framework included, and that is the invariant this check holds.
#
# It carried a whitelist of the PDA's classes while the screens this mod puts
# inside that device subclassed the framework, which made pda.pk3 mandatory for
# anyone loading this at all. THOSE SCREENS LIVE IN THE PDA NOW, under
# Addons/CUSTOM/pda/pda_classes/integrations/arcade/, where they read this mod
# through cvars and one Service and name none of its classes. So a PDA_ name
# below is a real violation again.
PREREQ = set()

# Patterns that bind a class at compile time.
#
# A STATIC CALL IS NOT IN THIS LIST because it has no punctuation to match on -
# `PDA_SpriteFrame.FromClass(c)` is an identifier and a dot, and it binds at
# compile time exactly like an inheritance does. Two of them sat in species.txt
# while this audit read green and the mod did not load alone. They are found
# at the bottom of this file, by subtraction rather than by pattern.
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
            if (name.lower() in OURS or name.lower() in ENGINE
                    or name.lower() in PREREQ):
                continue
            line = text[:m.start()].count("\n") + 1
            violations.append((rel, line, why, name))

# ------------------------------------------------------------------- cvars
# A bare cvar identifier binds at COMPILE time exactly like a class literal.
# ZScript resolves it against the cvar table while compiling, so naming a cvar
# this mod does not declare is `Unknown identifier` and the mod refuses to
# load. Two builds shipped broken this way on 2026-11-08: intent.txt was packed
# referencing csh_cancel_* a minute before cvarinfo.txt declared them.
#
# It cuts the other way as well. GZDoom treats a REDEFINITION as a fatal
# startup error - `sc.ScriptError("cvar '%s' already exists")`, d_main.cpp:1741
# - so two loaded mods may not both declare the same name. A cvar has exactly
# one owner, which is what makes this the real constraint on moving a file
# between this mod and the parry mod: the class cast is fixable with a runtime
# lookup, the cvar is not.
#
# `CVar.FindCVar('name')` is the sanctioned route to a foreign cvar and is not
# flagged, because string literals are stripped before the scan.
STRING_LIT = re.compile(r'"[^"\n]*"|\'[^\'\n]*\'')
CVAR_DECL = re.compile(r"^\s*(?:server|user|nosave)\b[^;=\n]*?\b(\w+)\s*=",
                       re.M | re.I)
# Cvars are nearly the only snake_case identifiers in this tree - the style is
# camelCase locals, PascalCase classes, UPPER_CASE enums - but not quite, so
# two sets of snake_case names are subtracted before anything is reported:
# names this mod DECLARES with a type in front of them (`double wait_timer`,
# `Sound csh_sounds[]`, a typed parameter), and snake_case identifiers that
# exist in the engine's own ZScript (`ns_global`, `sp_state`). Both lists are
# parsed, not hand-kept. Without them this reported 9 false positives.
SNAKE = re.compile(r"\b([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b")

BUILTIN_TYPES = (
    "int|uint|int8|uint8|int16|uint16|double|float|bool|string|name|sound|"
    "color|vector2|vector3|textureid|spriteid|statelabel|state|void|let|"
    "array|map|maticonst|class|actor|readonly|meta|transient"
)


def local_decls(paths, ours, engine):
    """snake_case names this mod declares as a typed field, local or parameter."""
    types = BUILTIN_TYPES + "|" + "|".join(
        sorted(re.escape(n) for n in (ours | engine)))
    decl = re.compile(
        r"\b(?:%s)\s*(?:<[^>\n]*>)?\s+([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b"
        % types, re.I)
    # `const x = 1;` carries no type at all, so it needs its own pattern.
    untyped = re.compile(r"\bconst\s+([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\s*=", re.I)
    names = set()
    for p in paths:
        t = io.open(p, encoding="utf-8", errors="replace").read()
        t = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", t))
        for pat in (decl, untyped):
            for m in pat.finditer(t):
                names.add(m.group(1).lower())
    return names


def engine_idents(root):
    """snake_case identifiers in the engine's ZScript - fields and enums."""
    names = set()
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if not f.lower().endswith((".zs", ".txt")):
                continue
            try:
                t = io.open(os.path.join(dp, f), encoding="utf-8",
                            errors="replace").read()
            except OSError:
                continue
            for m in SNAKE.finditer(t):
                names.add(m.group(1).lower())
    return names

# The engine's own cvars, read from the port source for the same reason the
# class list is: a hand-written whitelist rots silently.
ENGINE_CVAR_SRC = r"E:/M.Doom/Repos/VkDoom/src"
CVAR_MACRO = re.compile(
    r"\b(?:EXTERN_CVAR|CUSTOM_CVAR|CVAR)\s*\(\s*[A-Za-z_]+\s*,\s*(\w+)")


def cvar_decls(path):
    if not os.path.isfile(path):
        raise SystemExit("no cvarinfo.txt at %s" % path)
    t = io.open(path, encoding="utf-8", errors="replace").read()
    t = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", t))
    return set(m.group(1).lower() for m in CVAR_DECL.finditer(t))


def engine_cvars(root):
    names = set()
    if not os.path.isdir(root):
        raise SystemExit("engine source not found at %s - this check needs it "
                         "to tell an engine cvar from another mod's" % root)
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if not f.lower().endswith((".cpp", ".h")):
                continue
            try:
                t = io.open(os.path.join(dp, f), encoding="utf-8",
                            errors="replace").read()
            except OSError:
                continue
            for m in CVAR_MACRO.finditer(t):
                names.add(m.group(1).lower())
    return names


OUR_CVARS = cvar_decls(os.path.join(MOD, "cvarinfo.txt"))
ENGINE_CVARS = engine_cvars(ENGINE_CVAR_SRC)
SAFE_IDENT = (local_decls(SRC, OURS, ENGINE) | engine_idents(ENGINE_SRC)
              | OUR_CVARS | ENGINE_CVARS)

cvar_violations = []
for p in SRC:
    rel = os.path.relpath(p, MOD).replace(os.sep, "/")
    if "/SBS/" in rel:
        continue
    raw = io.open(p, encoding="utf-8", errors="replace").read()
    text = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", raw))
    text = STRING_LIT.sub('""', text)   # lump paths and sound names are not cvars
    for m in SNAKE.finditer(text):
        name = m.group(1)
        low = name.lower()
        if low in SAFE_IDENT or low in OURS or low in ENGINE:
            continue
        line = text[:m.start()].count("\n") + 1
        cvar_violations.append((rel, line, name))

# ------------------------------------------------------- static class access
# `Foo.Bar()` on a class this mod does not declare binds at compile time with
# nothing to pattern-match: no quotes, no colon, no `new`. So it is found by
# SUBTRACTION - every capitalised identifier used as a static receiver, minus
# everything the engine knows and everything this mod declares.
#
# Last, because it needs both of the identifier sets the cvar pass builds.
#
# WHAT IT CANNOT SEE: a foreign class whose name also exists as a word in the
# engine's own ZScript. That is the price of a parsed exclusion list over a
# hand-kept one, and the right trade here - the names this is about are
# mod-prefixed (PDA_, CCards_, PB_) and appear nowhere in the engine tree.
#
# The lookbehind keeps `mo.Pos.X` and `foo().Bar` out: a receiver has to START
# a token, or every field chain in the mod is a violation.
STATIC_ACCESS = re.compile(r"(?<![\w.)\]])([A-Z]\w*)\s*\.\s*[A-Za-z_]\w*")
WORD = re.compile(r"\b([A-Za-z_]\w*)\b")


def all_idents(root):
    """Every identifier in the engine's ZScript - classes, fields, globals."""
    names = set()
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if not f.lower().endswith((".zs", ".txt")):
                continue
            try:
                t = io.open(os.path.join(dp, f), encoding="utf-8",
                            errors="replace").read()
            except OSError:
                continue
            t = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", t))
            for m in WORD.finditer(t):
                names.add(m.group(1).lower())
    return names


def our_names(paths):
    """Every name this mod declares - typed fields, locals, consts, enums."""
    types = BUILTIN_TYPES + "|" + "|".join(
        sorted(re.escape(n) for n in (OURS | ENGINE)))
    pats = [
        re.compile(r"\b(?:%s)\s*(?:<[^>\n]*>)?\s+(\w+)" % types, re.I),
        re.compile(r"\bconst\s+(\w+)\s*=", re.I),
        re.compile(r"^\s*(\w+)\s*(?:=\s*[^,;\n]+)?\s*,\s*$", re.M),
    ]
    names = set()
    for p in paths:
        t = io.open(p, encoding="utf-8", errors="replace").read()
        t = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", t))
        for pat in pats:
            for m in pat.finditer(t):
                names.add(m.group(1).lower())
    return names


KNOWN = OURS | ENGINE | PREREQ | all_idents(ENGINE_SRC) | our_names(SRC)

for p in SRC:
    rel = os.path.relpath(p, MOD).replace(os.sep, "/")
    if "/SBS/" in rel:
        continue
    raw = io.open(p, encoding="utf-8", errors="replace").read()
    text = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", raw))
    text = STRING_LIT.sub('""', text)
    for m in STATIC_ACCESS.finditer(text):
        name = m.group(1)
        if name.lower() in KNOWN:
            continue
        line = text[:m.start()].count("\n") + 1
        violations.append((rel, line, "static call", name))

print("  source files scanned : %d" % len(SRC))
print("  classes this mod declares : %d" % len(OURS))
print("  cvars this mod declares   : %d" % len(OUR_CVARS))
print("  engine cvars known        : %d" % len(ENGINE_CVARS))
print()

if violations:
    print("  HARD DEPENDENCIES FOUND - this mod will not load without them:\n")
    for rel, line, why, name in violations:
        print("    %-34s :%-5d %-18s -> %s" % (rel, line, why, name))
    print("\n  %d violation(s)." % len(violations))

if cvar_violations:
    print("  UNDECLARED CVARS - compile-time `Unknown identifier`:\n")
    for rel, line, name in cvar_violations:
        print("    %-34s :%-5d cvar -> %s" % (rel, line, name))
    print("\n  %d undeclared cvar reference(s)." % len(cvar_violations))

if violations or cvar_violations:
    sys.exit(1)

print("  No compile-time reference to any foreign class.")
print("  Every cvar read is declared in this mod's own cvarinfo.txt.")
print("  Every cross-mod hook goes through a runtime lookup or a damage type.\n")

# Show the runtime lookups, which are the sanctioned route.
print("  Runtime class lookups (the safe pattern):")
for m in re.finditer(r"FindOptional(?:Inv|Actor)\('(\w+)'\)", all_text):
    print("    %s" % m.group(1))
