"""
Which of the player's archived cvars are stale defaults rather than choices?

CVARINFO cvars are archived, so raising a default never reaches anyone who has
already launched the game - their ini keeps the old value forever and the new
default is invisible. This has now bitten three times: csh_windup_lightsize
(72 against a default of 160), csh_tally_rows (6 against 16), and the whole
slow-motion economy before it. The rule "never rename a cvar" protects the
player's choices; nothing protected them from *our* changes.

The hard part is telling a stale default from a deliberate setting, because
both are just a number in an ini. This uses git history to decide:

    value == current default                  ok      - nothing to do
    value == some PREVIOUS default            STALE   - they never touched it
    value matches no default this mod ever had TUNED  - their choice, leave it

A player could in principle have typed a number that happens to equal an old
default. That is rare, and the cost is low - but it is why this prints what it
would do and only writes with --fix.

A config holds one copy of every cvar PER GAME - `[Doom.LocalServerInfo.Mod]`
and `[Heretic.LocalServerInfo.Mod]` both exist and legitimately differ, so a
name appearing twice is normal and only the section for the game being played
counts. Reading the wrong one misreads the value: in the player's config
csh_backstab_enabled is true under Doom and false under Heretic.

    python tools/audit_stale_cvars.py <config.ini>
    python tools/audit_stale_cvars.py <config.ini> --game Heretic
    python tools/audit_stale_cvars.py <config.ini> --fix
"""
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
CVARINFO = os.path.join(ROOT, "cvarinfo.txt")

# `server int  csh_tally_rows  = 16;`, with any run of leading flag words.
FLAGS = r"(?:server|user|nosave|noarchive|cheat|latch|handlerclass)"
DECL = re.compile(
    r"^\s*(?:%s\s+)*(bool|int|float|string|color)\s+(\w+)\s*=\s*(.+?)\s*;" % FLAGS,
    re.IGNORECASE)


def parse_decls(text):
    """name -> (type, default-as-written). Comments stripped first."""
    out = {}
    for line in text.splitlines():
        line = line.split("//")[0]
        m = DECL.match(line)
        if m:
            kind, name, val = m.group(1).lower(), m.group(2), m.group(3)
            out[name.lower()] = (kind, val.strip())
    return out


def norm(kind, raw):
    """A comparable value, or None if it cannot be read."""
    raw = raw.strip()
    if raw.startswith('"') and raw.endswith('"'):
        raw = raw[1:-1]

    if kind == "bool":
        low = raw.lower()
        if low in ("true", "1"):
            return True
        if low in ("false", "0"):
            return False
        return None
    if kind == "int":
        try:
            return int(float(raw))
        except ValueError:
            return None
    if kind == "float":
        try:
            return round(float(raw), 6)
        except ValueError:
            return None
    return raw


def git_history():
    """Every historical cvarinfo.txt, oldest first."""
    try:
        revs = subprocess.run(
            ["git", "log", "--format=%H", "--", "cvarinfo.txt"],
            cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise SystemExit("cannot read git history - this audit needs it to "
                         "tell a stale default from a deliberate setting")

    out = []
    for rev in reversed(revs):
        blob = subprocess.run(["git", "show", "%s:cvarinfo.txt" % rev],
                              cwd=ROOT, capture_output=True, text=True)
        if blob.returncode == 0:
            out.append((rev[:7], blob.stdout))
    return out


def read_ini(path):
    """name -> list of (lineno, section, raw value). Duplicates are kept."""
    found = {}
    section = ""
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f):
            s = line.strip()
            if s.startswith("[") and s.endswith("]"):
                section = s
                continue
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, _, v = s.partition("=")
            found.setdefault(k.strip().lower(), []).append(
                (n, section, v.strip()))
    return found


def main():
    argv = sys.argv[1:]
    fix = "--fix" in argv

    game = "Doom"
    if "--game" in argv:
        game = argv[argv.index("--game") + 1]

    args = [a for a in argv if not a.startswith("--")]
    if "--game" in argv and game in args:
        args.remove(game)

    if not args:
        raise SystemExit("usage: audit_stale_cvars.py <config.ini> "
                         "[--game Doom] [--fix]")

    ini_path = args[0]
    if not os.path.exists(ini_path):
        raise SystemExit("no such config: %s" % ini_path)

    current = parse_decls(open(CVARINFO, encoding="utf-8").read())
    mine = {n for n in current if n.startswith("csh_")}

    # Every default each cvar has ever shipped with, including today's.
    past = {n: set() for n in mine}
    for _rev, text in git_history():
        for name, (kind, raw) in parse_decls(text).items():
            if name in mine:
                v = norm(current[name][0], raw)
                if v is not None:
                    past[name].add(v)

    ini = read_ini(ini_path)

    stale, tuned, dupes, missing, elsewhere = [], [], [], [], set()
    prefix = "[%s." % game

    for name in sorted(mine):
        kind, raw_def = current[name]
        if kind == "string":
            continue                       # records and blobs, not settings

        cur = norm(kind, raw_def)
        all_hits = ini.get(name, [])

        # Only this game's sections decide anything. Another game's copy is a
        # separate setting the engine will never read while playing this one.
        hits = [h for h in all_hits if h[1].startswith(prefix)]
        if len(all_hits) > len(hits):
            elsewhere.add(name)

        if not hits:
            missing.append(name)
            continue
        if len(hits) > 1:
            dupes.append((name, hits))

        lineno, section, raw_val = hits[-1]
        val = norm(kind, raw_val)

        if val is None or val == cur:
            continue

        if val in past[name]:
            stale.append((name, val, cur, lineno, section))
        else:
            tuned.append((name, val, cur))

    print("config : %s" % ini_path)
    print("game   : %s  (only [%s.*] sections are read)" % (game, game))
    print("cvars  : %d csh_* settings declared, %d present for this game"
          % (len(mine), len(mine) - len(missing)))
    print("history: %d revisions of cvarinfo.txt" % len(git_history()))
    if elsewhere:
        print("note   : %d also have a copy under another game's sections, "
              "ignored" % len(elsewhere))
    print()

    if stale:
        print("STALE - the value equals a default this mod USED to ship, so it "
              "was\nnever chosen; the current default never reached the player:")
        for name, val, cur, lineno, _sec in stale:
            print("   %-28s %-10s -> %-10s  (line %d)"
                  % (name, val, cur, lineno + 1))
    else:
        print("No stale defaults.")

    if tuned:
        print("\nTUNED - differs from every default this mod ever had, so it is "
              "a\ndeliberate choice. NOT touched:")
        for name, val, cur in tuned:
            print("   %-28s %-10s  (default %s)" % (name, val, cur))

    if dupes:
        print("\nDUPLICATED WITHIN THIS GAME - the same cvar written twice under "
              "[%s.*].\nThe engine reads the last one; a torn config write is "
              "how this happens:" % game)
        for name, hits in dupes:
            for lineno, section, raw in hits:
                print("   %-28s %-10s %s (line %d)"
                      % (name, raw, section or "<no section>", lineno + 1))

    if not fix:
        if stale:
            print("\nRe-run with --fix to set those %d back to the current "
                  "default." % len(stale))
        return 0

    if not stale:
        return 0

    backup = "%s.bak-%s" % (ini_path, time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(ini_path, backup)

    with open(ini_path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    # Rewrite in place by line number, so nothing else in a 200KB config moves.
    # The engine's own writer is not atomic (configfile.cpp:790) and every full
    # rewrite moves all of it, which is how key sections get torn.
    for name, _val, cur, lineno, _sec in stale:
        kind = current[name][0]
        out = ("true" if cur else "false") if kind == "bool" else str(cur)
        key = lines[lineno].split("=")[0]
        lines[lineno] = "%s=%s\n" % (key, out)

    with open(ini_path, "w", encoding="utf-8", newline="") as f:
        f.writelines(lines)

    print("\nwrote %d value(s); backup at %s" % (len(stale), backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
