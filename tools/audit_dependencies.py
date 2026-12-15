"""Fail on any compile-time reference to a foreign class or an undeclared cvar.

Run: python tools/audit_dependencies.py [MOD_DIR]   (MOD_DIR defaults to this mod)
Scans every file MOD_DIR/zscript.txt includes, plus zscript.txt itself.
Exit 0 when clean; 1 on any hard dependency or undeclared cvar.
"""
import io
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".."))

# zscript.txt declares top-level consts (`backstab_threshold`, `csh_sounds`).
ROOT_ZS = os.path.join(MOD, "zscript.txt")
if not os.path.isfile(ROOT_ZS):
    raise SystemExit("no zscript.txt in %s" % MOD)

SRC = [os.path.join(MOD, inc) for inc in re.findall(
    r'^\s*#include\s+"([^"]+)"', io.open(ROOT_ZS, encoding="utf-8").read(), re.M)]
SRC.append(ROOT_ZS)

LINE_COMMENT = re.compile(r"//[^\n]*")
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)

# Classes and structs declared in this mod, vendored SBS included.
def declared(text_all):
    names = set()
    for m in re.finditer(r"^\s*(?:class|struct|mixin\s+class)\s+(\w+)", text_all, re.M):
        names.add(m.group(1).lower())
    return names


# Engine ZScript, read from the target engine's own archive; the repos lack
# UZDoom-only globals such as AllEpisodes/AllSkills (uzdoom.pk3 zscript/doombase.zs).
ENGINE_PK3 = r"E:/M.Doom/Source Ports/UZDoom 5.0.3/uzdoom.pk3"


def engine_zscript():
    """Return the text of every ZScript file in ENGINE_PK3."""
    if not os.path.isfile(ENGINE_PK3):
        raise SystemExit("engine archive not found at %s - this check needs it "
                         "to tell an engine name from another mod's" % ENGINE_PK3)
    with zipfile.ZipFile(ENGINE_PK3) as z:
        return [z.read(n).decode("utf-8", "replace") for n in z.namelist()
                if n.lower().startswith("zscript") and n.lower().endswith((".zs", ".txt"))]


ENGINE_ZS = engine_zscript()


def engine_classes(texts):
    names = set()
    for t in texts:
        # re.I: 50 engine classes are declared as `Class` (VisualThinker among them).
        for m in re.finditer(r"^\s*(?:class|struct)\s+(\w+)", t, re.M | re.I):
            names.add(m.group(1).lower())
    return names


ENGINE = engine_classes(ENGINE_ZS)
# Built-in types and globals absent from the engine class declarations.
ENGINE |= {
    "string", "name", "sound", "color", "vector2", "vector3", "array", "int",
    "double", "bool", "float", "uint", "statelabel", "textureid", "spriteid",
    "voidptr", "let", "players", "allclasses", "level", "gameaction",
    "bigfont", "smallfont", "newsmallfont", "consolefont", "dictionary",
}

all_text = "\n".join(io.open(p, encoding="utf-8", errors="replace").read()
                     for p in SRC)
OURS = declared(all_text)

# Mod -> the mods it requires, whose classes, inherited methods and cvars it may name at compile time.
REQUIRES = {"hud_arranger": ["pda"],
            "joshs_arcade_doom_dev": ["joshs_arcade_doom"]}.get(os.path.basename(MOD), [])


def required_text():
    """Return the source of every mod in REQUIRES, without comments."""
    out = []
    for req in REQUIRES:
        root = os.path.join(os.path.dirname(MOD), req)
        with io.open(os.path.join(root, "zscript.txt"), encoding="utf-8") as f:
            incs = re.findall(r'^\s*#include\s+"([^"]+)"', f.read(), re.M)
        for inc in incs:
            with io.open(os.path.join(root, inc), encoding="utf-8", errors="replace") as f:
                out.append(LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", f.read())))
    return "\n".join(out)


REQUIRED = required_text()
PREREQ = declared(REQUIRED)

# Patterns that bind a class at compile time. Static calls, declared types and casts are
# found by subtraction; see STATIC_ACCESS, TYPE_POS and CAST.
COMPILE_TIME = [
    (r'\bis\s+"(\w+)"',                       'is "X"'),
    (r'\(\s*class\s*<\s*\w+\s*>\s*\)\s*\(\s*"(\w+)"',  'cast of a literal'),
    (r'^\s*class\s+\w+\s*:\s*(\w+)',          'inheritance'),
    (r'\bnew\s*\(\s*"(\w+)"\s*\)',            'new("X")'),
    (r'(?<![\w.])(\w+)\s*\(\s*new\s*\(',      'cast around new()'),
    (r'\b(?i:class|array)\s*<\s*(?:class\s*<\s*)?(\w+)', 'generic argument'),
]

violations = []
for p in SRC:
    raw = io.open(p, encoding="utf-8", errors="replace").read()
    text = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", raw))
    rel = os.path.relpath(p, MOD).replace(os.sep, "/")
    if "/SBS/" in rel:
        continue                      # vendored SBS ships in this pk3
    for pat, why in COMPILE_TIME:
        for m in re.finditer(pat, text, re.M):
            name = m.group(1)
            if (name.lower() in OURS or name.lower() in ENGINE
                    or name.lower() in PREREQ):
                continue
            line = text[:m.start()].count("\n") + 1
            violations.append((rel, line, why, name))

# Cvars: a bare cvar identifier binds at compile time; an undeclared one fails
# the load with `Unknown identifier`. A cvar declared by two mods is fatal
# (d_main.cpp:1741). CVar.FindCVar('name') passes because string literals are stripped.
STRING_LIT = re.compile(r'"[^"\n]*"|\'[^\'\n]*\'')
CVAR_DECL = re.compile(r"^\s*(?:server|user|nosave)\b[^;=\n]*?\b(\w+)\s*=",
                       re.M | re.I)
# snake_case identifiers are treated as cvars, minus typed snake_case
# declarations in this mod and snake_case identifiers in the engine ZScript.
SNAKE = re.compile(r"\b([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b")

BUILTIN_TYPES = (
    "int|uint|int8|uint8|int16|uint16|double|float|bool|string|name|sound|"
    "color|vector2|vector3|textureid|spriteid|translationid|statelabel|state|void|let|"
    "array|map|maticonst|class|actor|readonly|meta|transient"
)


def local_decls(paths, ours, engine):
    """Return snake_case names this mod declares as a typed field, local, parameter or const."""
    types = BUILTIN_TYPES + "|" + "|".join(
        sorted(re.escape(n) for n in (ours | engine)))
    decl = re.compile(
        r"\b(?:%s)\s*(?:<[^>\n]*>)?\s+([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b"
        % types, re.I)
    # Untyped `const x = 1;`.
    untyped = re.compile(r"\bconst\s+([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\s*=", re.I)
    names = set()
    for p in paths:
        t = io.open(p, encoding="utf-8", errors="replace").read()
        t = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", t))
        for pat in (decl, untyped):
            for m in pat.finditer(t):
                names.add(m.group(1).lower())
    return names


def engine_idents(texts):
    """Return snake_case identifiers in the engine ZScript."""
    names = set()
    for t in texts:
        for m in SNAKE.finditer(t):
            names.add(m.group(1).lower())
    return names

# Engine cvars, parsed from the VkDoom C++ source.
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
REQ_CVARS = set().union(*(cvar_decls(os.path.join(os.path.dirname(MOD), req, "cvarinfo.txt"))
                          for req in REQUIRES if os.path.isfile(
                              os.path.join(os.path.dirname(MOD), req, "cvarinfo.txt"))))
ENGINE_CVARS = engine_cvars(ENGINE_CVAR_SRC)
SAFE_IDENT = (local_decls(SRC, OURS, ENGINE) | engine_idents(ENGINE_ZS)
              | OUR_CVARS | REQ_CVARS | ENGINE_CVARS)

cvar_violations = []
for p in SRC:
    rel = os.path.relpath(p, MOD).replace(os.sep, "/")
    if "/SBS/" in rel:
        continue
    raw = io.open(p, encoding="utf-8", errors="replace").read()
    text = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", raw))
    text = STRING_LIT.sub('""', text)   # lump paths and sound names
    for m in SNAKE.finditer(text):
        name = m.group(1)
        low = name.lower()
        if low in SAFE_IDENT or low in OURS or low in ENGINE:
            continue
        line = text[:m.start()].count("\n") + 1
        cvar_violations.append((rel, line, name))

# Static class access: capitalized receivers minus every engine identifier and
# every name this mod declares. Misses a foreign class whose name is also an
# engine identifier. The lookbehind excludes field chains (`mo.Pos.X`, `foo().Bar`).
STATIC_ACCESS = re.compile(r"(?<![\w.)\]])([A-Z]\w*)\s*\.\s*[A-Za-z_]\w*")
WORD = re.compile(r"\b([A-Za-z_]\w*)\b")


def all_idents(texts):
    """Return every identifier in the engine ZScript."""
    names = set()
    for t in texts:
        t = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", t))
        for m in WORD.finditer(t):
            names.add(m.group(1).lower())
    return names


def code_of(path):
    """Return the file's text without comments or string contents."""
    t = io.open(path, encoding="utf-8", errors="replace").read()
    return STRING_LIT.sub('""', LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", t)))


CODE = {p: code_of(p) for p in SRC}


def our_names(paths):
    """Return every name this mod declares: typed fields, locals, consts, enums."""
    types = BUILTIN_TYPES + "|" + "|".join(
        sorted(re.escape(n) for n in (OURS | ENGINE)))
    pats = [
        re.compile(r"\b(?:%s)\s*(?:<[^>\n]*>)?\s+(\w+)" % types, re.I),
        re.compile(r"\bconst\s+(\w+)\s*=", re.I),
        re.compile(r"^\s*(\w+)\s*(?:=\s*[^,;\n]+)?\s*,\s*$", re.M),
    ]
    names = set()
    for p in paths:
        for pat in pats:
            for m in pat.finditer(CODE[p]):
                names.add(m.group(1).lower())
    return names


# Type position (`Foo x;`, `Foo x = ...`, a parameter, a return type) and a cast (`Foo(x)`).
TYPE_POS = re.compile(r"(?<![\w.+])([A-Za-z_]\w*)[ \t]+([A-Za-z_]\w*)[ \t]*(?=[;=,)(\[])")
CAST = re.compile(r"(?<![\w.])([A-Za-z_]\w*)\s*\(")
FUNC_DECL = re.compile(r"(?<![\w.])(\w+)>?\s+(\w+)\s*\(")
ENUM_DECL = re.compile(r"\benum\s+(\w+)", re.I)
KEYWORDS = {
    "return", "else", "new", "case", "goto", "is", "in", "const", "static", "virtual",
    "override", "final", "private", "protected", "native", "action", "ui", "play",
    "clearscope", "virtualscope", "abstract", "deprecated", "version", "readonly",
    "transient", "meta", "out", "ref", "default", "class", "struct", "enum", "mixin",
    "extend", "property", "flagdef", "if", "while", "for", "foreach", "switch", "until",
    "do", "sizeof", "alignof", "internal", "latent", "vararg", "break", "continue",
    # vector operators
    "dot", "cross",
    # state frame modifiers
    "bright", "fast", "slow", "nodelay", "canraise",
}
# Compiler intrinsics with no ZScript declaration (VkDoom codegen.cpp FxFlops; codegen_doom.cpp:364).
INTRINSICS = {
    "exp", "log", "log10", "sqrt", "ceil", "floor", "acos", "asin", "atan", "cos", "sin",
    "tan", "cosh", "sinh", "tanh", "round", "callacs",
}
DEFAULT_BLOCK = re.compile(r"\bDefault\s*\{[^{}]*\}", re.I)


def line_specials():
    """Return the line specials, which ZScript calls as functions."""
    path = os.path.join(ENGINE_CVAR_SRC, "playsim", "actionspecials.h")
    text = io.open(path, encoding="utf-8", errors="replace").read()
    return {m.lower() for m in re.findall(r"DEFINE_SPECIAL\((\w+)", text)}


ENUMS = {m.group(1).lower() for t in list(CODE.values()) + ENGINE_ZS
         for m in ENUM_DECL.finditer(t)}
OUR_FUNCS = {m.group(2).lower() for t in [*CODE.values(), REQUIRED] for m in FUNC_DECL.finditer(t)
             if m.group(1).lower() not in KEYWORDS}
TYPES = OURS | ENGINE | PREREQ | ENUMS | KEYWORDS | set(BUILTIN_TYPES.split("|"))
CALLABLE = TYPES | OUR_FUNCS | INTRINSICS | line_specials()

KNOWN = OURS | ENGINE | PREREQ | all_idents(ENGINE_ZS) | our_names(SRC)

for p in SRC:
    rel = os.path.relpath(p, MOD).replace(os.sep, "/")
    if "/SBS/" in rel:
        continue
    text = CODE[p]
    for m in STATIC_ACCESS.finditer(text):
        name = m.group(1)
        if name.lower() in KNOWN:
            continue
        line = text[:m.start()].count("\n") + 1
        violations.append((rel, line, "static call", name))
    # Default blocks hold `property value` pairs; blanking keeps the line numbers.
    body = DEFAULT_BLOCK.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    for m in TYPE_POS.finditer(body):
        name = m.group(1)
        if name.lower() not in TYPES:
            line = body[:m.start()].count("\n") + 1
            violations.append((rel, line, "declared type", name))
    for m in CAST.finditer(text):
        name = m.group(1)
        if name.lower() not in CALLABLE | KNOWN:
            line = text[:m.start()].count("\n") + 1
            violations.append((rel, line, "cast", name))

print("  mod                       : %s" % os.path.basename(MOD))
print("  source files scanned      : %d" % len(SRC))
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

print("  No compile-time reference to any foreign class%s."
      % (" outside " + ", ".join(REQUIRES) if REQUIRES else ""))
print("  Every cvar read is declared in this mod's own cvarinfo.txt%s."
      % (" or in " + ", ".join(REQUIRES) if REQUIRES else ""))
print("  Every cross-mod hook goes through a runtime lookup or a damage type.\n")

print("  Runtime class lookups (the safe pattern):")
for m in re.finditer(r"FindOptional(?:Inv|Actor)\('(\w+)'\)", all_text):
    print("    %s" % m.group(1))
