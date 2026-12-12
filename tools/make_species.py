"""Generate csh_species.txt - the monster ranking key the bestiary sorts on.

WHY THIS IS GENERATED AND NOT AUTHORED. Project Brutality and the Ultimate
Monster Pack both already declare a hierarchy, in three places that agree
with each other, and none of them is a list anybody here should retype:

  THE TIER DIRECTORY   PB files its monster actors under
                       actors/Monsters/T1-Grunts, T1-Imps, T2-Pinkies,
                       T3-Arachnos/Fats/Floaters/Revies, T4-Nobles/Viles and
                       Tz-Bosses. That is PB's own global threat ordering,
                       keyed by the class the file declares.

  THE EDITOR CATEGORY  `//$Category ... Monsters/<Group>`, where an actor
                       carries one - 51 of the 1872 in those directories do.
                       Used only to name a group, never to decide whether a
                       class belongs: PB's vanilla replacements carry no
                       category, and filtering on it lost PB_Baron,
                       PB_Cyberdemon, PB_Cacodemon and PB_Arachnotron.

  THE MENU             MENUDEF gives family and per-family variant tier.
                       PB joins by the `$FN_PB_*` LANGUAGE key that each
                       actor also declares as its Tag, which is exact. The
                       Ultimate pack has no LANGUAGE lump and labels its
                       options "Tn - <Name>" against a cvar `No<Class>`,
                       which resolves for 33 of its 43 - the rest are
                       abbreviations, and ALIAS below carries them.

NOT IN THIS TABLE: the display name. The bestiary names a cell through
CSH_Species.NameOf, and a second name here would be a second source of truth
for it. This file is a ranking key and nothing else.

Run from the mod directory:  python tools/make_species.py
"""

import re
import zipfile

DOOM = "E:/M.Doom/"

PB = DOOM + "Mods/Project Brutality/project_brutality-PB_Staging-11-1-26.pk3"
ULT = DOOM + "Addons/MONSTERS/PB/Monster-Pack-LOAD-BEFORE-GK-06-Oct-26.pk3"
GK = DOOM + "Addons/GAMEPLAY/PB/GK_PB_Staging-11-1-26.pk3"
GKP = DOOM + "Addons/MONSTERS/PB/Monster-Pack-GK-Patch-LOAD-AFTER-GK-06-Oct-26.pk3"

# Every pack files monsters under the same T<n>-<Group> scheme, as a
# DIRECTORY except GK, which uses a lump name - `Monsters/T4-Nobles.txt`.
# GK is the one that matters most: its *GK classes are what actually spawn.
TIERED = (PB, ULT, GKP, GK)

OUT = "csh_species.txt"

# Tz-Bosses is the top of PB's own ladder, and sorting it as a fifth tier
# keeps "bosses last" a property of the data rather than a special case in
# the sort.
#
# `Tz` IS NOT A TIER. It is PB's prefix for everything outside the ladder -
# Tz-Bosses, Tz-Frozen, Tz-Shrinks - so reading the `z` as "top tier" ranked
# every shrink effect and every frozen corpse as a boss. Only Bosses counts.
BOSS_TIER = 5
BOSS_GROUP = "Bosses"

# The Ultimate pack's option cvars that are not a plain No<ClassName>.
ALIAS = {
    "NoObsRavager": "ObsidianRavager",
    "NoFleshWizard": "PB_FleshWizard",
    "NoIcevile": "PB_IceVile",
    "NoIceImp": "PB_IceImp",
    "NoZombieFlyer": "PB_ZombieFlyer",
    "NoRifleCommando": "PB_RifleCommando",
    "NoMarauder": "PB_Marauder",
    "NoQSGDreadTrooper": "PB_QSGDreadTrooper",
    "NoFresh": "PB_FreshHorrorspawn",
    "NoHorror": "PB_Horrorspawn",
}

FAMILY_ALIAS = {
    "pinky": "Demon",
    "hellknight": "Hell Knight",
    "mastermind": "Spider Mastermind",
    "commando": "Heavy Weapon Dude",
    "archvile": "Arch-Vile",
    "horrorsspawn": "Horrorspawn",
}

TEXT = (".dec", ".txt", ".zs", ".zsc", ".zscript")


def lumps(z):
    for n in z.namelist():
        if n.lower().endswith(TEXT):
            try:
                yield n, z.read(n).decode("utf-8", "ignore")
            except OSError:
                continue


def norm_family(f):
    f = re.sub(r"\s*Variants\s*$", "", f).strip()
    k = f.lower().replace(" ", "").replace("-", "")
    return FAMILY_ALIAS.get(k, f)


# class -> dict(gtier, group, family, vtier)
rows = {}


def put(cls, **kw):
    r = rows.setdefault(cls, {"gtier": 0, "group": "", "family": "", "vtier": 0})
    for k, v in kw.items():
        if v:
            r[k] = v


# ------------------------------------------- every pack: tier + category
zpb = zipfile.ZipFile(PB)
tagkey = {}                      # FN_PB_* -> class

# Either a path segment or a lump basename, and never a _Backup - that is a
# second copy of a tier's classes and would make every row in it ambiguous.
TIERPATH = re.compile(r"(?:^|/)T([0-9z])-([A-Za-z]+?)(?:_Backup)?(?:/|\.[a-z]+$)",
                      re.I)

for z in (zipfile.ZipFile(p) for p in TIERED):
    for name, text in lumps(z):
        if "_backup" in name.lower():
            continue

        m = TIERPATH.search(name)
        gtier, group = (0, "")

        if m:
            t, group = m.group(1), m.group(2)

            if t.lower() != "z":
                gtier = int(t)
            elif group.lower() == BOSS_GROUP.lower():
                gtier = BOSS_TIER
            else:
                group = ""            # Tz-Frozen, Tz-Shrinks: not a tier

        for block in re.split(r"(?=^\s*ACTOR\s+\w+)", text, flags=re.M | re.I):
            am = re.match(r"\s*ACTOR\s+(\w+)", block, re.I)
            if not am:
                continue

            cls = am.group(1)

            tm = re.search(r'Tag\s+"\$(FN_PB_\w+)"', block, re.I)
            if tm:
                tagkey[tm.group(1).upper()] = cls

        # EVERY ACTOR IN THE DIRECTORY, wreckage included.
        #
        # Requiring //$Category looked right - it is what separates a
        # spawnable monster from its own corpses - and it dropped PB_Baron,
        # PB_Cyberdemon, PB_Cacodemon and PB_Arachnotron, because PB's
        # vanilla replacements carry no category. That is most of the shelf.
        #
        # The runtime filter already decides what a species is
        # (CSH_Species.IsRosterMonster: countkill, not friendly, has art), so
        # this says only "PB files this class under T4-Nobles" and lets that
        # filter do its job. A category still names the group where the
        # directory cannot.
            if not gtier:
                continue

            cm = re.search(r"//\$Category\s+(.+)", block)
            leaf = cm.group(1).strip().rstrip("/").split("/")[-1] if cm else ""

            put(cls, gtier=gtier, group=group or leaf)

# --------------------------------------------------- PB: family + variant
menu, fam, vtier = None, None, 1

for line in zpb.read("MENUDEF.txt").decode("utf-8", "ignore").split("\n"):
    s = line.strip()

    m = re.match(r'OptionMenu\s+"([^"]+)"', s)
    if m:
        menu, fam = m.group(1), None
        continue

    if menu not in ("MonsterSpawns", "AddonMonsterSpawns"):
        continue

    # Allow an internal hyphen: `[^"-]` drops Arch-Vile, whose rows then get
    # attributed to the family above it.
    m = re.match(r'StaticText\s+"-{3,}\s*([^"]*?)\s*-{3,}"\s*,\s*1', s)
    if m:
        fam, vtier = norm_family(m.group(1)), 1
        continue

    m = re.match(r'StaticText\s+"\$PB_TIER(\d)"', s)
    if m:
        vtier = int(m.group(1))
        continue

    m = re.match(r'FlagOption\s+"\$(FN_PB_\w+)"', s)
    if m and fam:
        cls = tagkey.get(m.group(1).upper())
        if cls:
            put(cls, family=fam, vtier=vtier)

# ------------------------------------------------------ Ultimate pack
zu = zipfile.ZipFile(ULT)

declared = {}
for name, text in lumps(zu):
    for c in re.findall(r"^\s*(?:ACTOR|class)\s+(\w+)", text, re.M | re.I):
        declared[c.lower()] = c

group = None
unresolved = []

for line in zu.read("Monster-Pack/menudef.txt").decode("utf-8", "ignore").split("\n"):
    s = line.strip()

    m = re.match(r'StaticText\s+"-{3,}\s*(.*?)\s*-{3,}"\s*,\s*gold', s)
    if m:
        group = m.group(1)
        continue

    m = re.match(r'Option\s+"T(\d)\s*-\s*([^"]+)"\s*,\s*"([^"]+)"', s)
    if not (m and group and "Variant" in group):
        continue

    t, label, cvar = int(m.group(1)), m.group(2).strip(), m.group(3)

    guess = ALIAS.get(cvar, cvar[2:] if cvar.lower().startswith("no") else cvar)
    cls = declared.get(guess.lower())

    if not cls:
        unresolved.append((label, cvar, guess))
        continue

    put(cls, family=norm_family(group), vtier=t)

# -------------------------------------------------------------- write
ordered = sorted(rows.items(),
                 key=lambda kv: (kv[1]["gtier"] or 99, kv[1]["family"],
                                 kv[1]["vtier"], kv[0]))

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("# class|gtier|group|family|vtier\n")
    f.write("# GENERATED - do not edit. Regenerate with\n")
    f.write("#   python tools/make_species.py\n")
    # Provenance in the form the developer module's stack report scans for: the first line
    # containing `src|`, compared against what is actually loaded. Without it
    # a table harvested from a different PB build is indistinguishable from a
    # current one, which is the failure the stack report exists to catch.
    for _src in TIERED:
        f.write("# src|%s\n" % _src.rsplit("/", 1)[-1])
    f.write("# gtier 1-4 is PB's own actors/Monsters/Tn- directory; %d is\n"
            % BOSS_TIER)
    f.write("# Tz-Bosses. 0 means no mod declares one - the bestiary sorts\n")
    f.write("# those into an unranked band rather than guessing.\n")

    for cls, r in ordered:
        f.write("%s|%d|%s|%s|%d\n"
                % (cls, r["gtier"], r["group"], r["family"], r["vtier"]))

ranked = sum(1 for _, r in ordered if r["gtier"])
famed = sum(1 for _, r in ordered if r["family"])

print("%s: %d classes" % (OUT, len(ordered)))
print("  %d with a global tier, %d with a family" % (ranked, famed))

if unresolved:
    print("  %d Ultimate options unresolved (add to ALIAS):" % len(unresolved))
    for label, cvar, guess in unresolved:
        print("     %-24s %-22s tried %s" % (label, cvar, guess))
