# Josh's Arcade Doom — handoff for audit

Written at the end of the build session that produced the current state. Its
purpose is to let the next agent audit this mod without re-deriving what was
already worked out, and — more importantly — to be honest about what has
**not** been verified, because that is most of the gameplay.

> `CLAUDE.md` sits beside this file and binds the ways of working; this file is
> the per-mod state it points at. Read that one first.

---

## 1. What this is

A fork of **AxeL Arcade DooM 1.2**, itself built on Mikk's *Critical Shots*.
Originally a small mod that multiplied damage on headshots, critical cancels
and backstabs. It is now an arcade scoring layer: shot states, a chain
multiplier, grades, persistent records, banked powerups, elemental statuses and
glory-kill integration.

- **Source of truth:** `Addons/CUSTOM/joshs_arcade_doom/`
- **Shipped build:** `Addons/GAMEPLAY/joshs_arcade_doom.pk3`
- **Companion mod:** `Addons/CUSTOM/parry/`, shipped as
  `Addons/GAMEPLAY/parry.pk3`. Parryable Projectiles - swat monster shots
  out of the air and throw them back. This mod scores them; see §6o. It is
  **not** a dependency in either direction: every hook is matched by name.
  **Cancels are this mod's**, not that one's - code, cvars, menu rows and
  guide pages. See §5.
- **Pristine ancestor:** `Addons/CUSTOM/Axel_Arcade_Doom_1.2/` and
  `Addons/GAMEPLAY/AxeL_Arcade_DooM_1.2.pk3` — untouched, byte-identical to the
  original release. Use them to diff against the original behaviour.

**Target stack:** UZDoom 5.0.3 + Project Brutality (`Repos/Project_Brutality`)
+ GloryKills add-on (`Addons/GAMEPLAY/PB/GK_PB_Staging-11-1-26.pk3`).
Degrades to vanilla cleanly; every cross-mod hook is optional.

A directory loads directly with `-file`, so there is no reason to repack while
iterating. Repack with `tools/pack.py <src> <out.pk3>`, which excludes `.git`,
`tools/` and the two agent-facing docs. **Do not zip the folder wholesale:** a
previous build did, and 254 of its 479 entries - 47% of the file - were the git
repository.

Internal class and cvar prefixes remain `csh_` from the Critical Shots
lineage. That is debt, not a decision. A rename is available whenever it is
worth doing: the constraint is migrating the 204 configured `csh_*` keys in
`Game_Config/project_brutality.ini` in the same pass, so the player's tuned
values travel with it. Skipping that step is what resets settings — the
rename itself is fine.

---

## 2. Build and verify loop — read this first

ZScript can be compile-checked headlessly. **Use this after every edit.**

```bash
"Source Ports/UZDoom 5.0.3/uzdoom.exe" -iwad "Source Ports/DOOM2.WAD" \
  -file "Addons/CUSTOM/joshs_arcade_doom" \
  -norun -nosound -config "E:/tmp/scratch.ini" -stdout
```

- **exit 57** = success (`-norun` returns `1337 & 0xFF`)
- **exit 127** = script errors, printed as `Script error, "<file>" line N:`
- A directory works as a `-file` target, so there is no need to repackage
  between iterations.
- Always pass `-config` to a scratch ini so the user's real config is untouched.
- Repack with `tools/pack.py <src> <out.pk3>`. Never zip the folder wholesale;
  a previous build carried `.git` and was twice the size it needed to be.

Also verify with the real stack, because load order and cross-mod classes matter:

```bash
-file "Repos/Project_Brutality" \
      "Addons/GAMEPLAY/PB/GK_PB_Staging-11-1-26.pk3" \
      "Addons/CUSTOM/joshs_arcade_doom"
```

**Expected baseline noise:** exactly one error,
`Script error, "translation" line 1: Missing token`. That is **Project
Brutality's own**, present with PB alone. Do not chase it.

**Limits of the harness. Read this twice.** Exit 57 proves the mod *loads*. It
proves nothing about whether a feature fires, and treating it as a receipt has
already shipped a slow-motion system that compiled, loaded and did nothing
(§9). `-stdout` stops once the window opens; `+logfile` never executes under
`-norun`, because deferred console commands only run when the game starts.

Three things that *do* give evidence without a human watching:

1. **The self-test.** `csh_selftest 1` writes to `csh_selftest_result`, an
   archived cvar, readable straight out of the ini afterwards.
2. **The user's config.** `Game_Config/*.ini` records what a session actually
   did - the record table, lifetime stats, which debug cvars were on. This is
   the fastest way to check a bug report and it costs nothing.
3. **Simulate the arithmetic in Python.** Every real defect found in the audit
   was settled this way: the one-shot slowdown covering 28% of its window, the
   grade curve tracking map size, 320 maps counted instead of 32, a tics
   round-trip losing a tic in 6 of 36 cases.

**After any structural edit, check structure, not just absence.** Brace
balance and first line, every file. Grepping for what you removed will pass
even when the file is no longer well-formed - that has happened here.

Keep scratch files on `E:\tmp`. **The C: drive is full (0 bytes free).**

---

## 3. Architecture

Load order is set by `zscript.txt`; `mapinfo.txt` registers the event handlers.

**THE DEVICE SCREENS ARE NOT IN THIS MOD.** 17 files live in
`Addons/CUSTOM/pda`, under `pda_classes/integrations/arcade/` — the nine
destinations, the results page, the ARMORY board, the save stamp, the status
screen and the four data readers behind them. They are there because a
`PDA_Tab` subclass binds that framework at COMPILE time: in this archive they
make `pda.pk3` mandatory, measured as five unknown base classes and a refusal
to start.

They read this mod with no compile-time reference to it — its figures through
cvars (`PDA_ArcData`) and the species roster through one `Service`
(`CSH_RosterService`, in `species.txt`). Every destination asks
`PDA_ArcData.Present()` in `Listed()`, so with this mod absent there is simply
no destination. **See `SPLIT-HANDOFF-2026-11-22.md` in the pda mod.**

What stays here is everything that draws with this mod's own primitives and
reads its own map identity: the callouts, the threat panel, the score HUD, the
title card, the records, the scoring, and `csh_classes/resultsscreen.txt` —
THIS MOD'S OWN end-of-level results card, which needs no device at all.

**The load order is ARCADE THEN PDA**, and for a reason that has nothing to
do with ZScript: both archives set `statscreen_single`, that key is a plain
assignment, and MAPINFO is parsed in load order, so the last one wins
(`g_mapinfo.cpp:2774-2778` matches MAPINFO, ZMAPINFO and UMAPINFO in ONE pass
over the file system, so no lump name outranks another across archives). The
wrong way round puts the plain end screen up with a device installed.

That failure says so on the screen as well as the console - two lines above
the figures, because a player at an intermission never reads a console and a
plain tally where a device should be looks like a mod that is simply broken.
Measured in the player's own stack 2026-11-22.

| File | Lines | Role |
|---|---|---|
| `csh_classes/score.txt` | 2749 | `CSH_ScoreHandler` — scoring, chain, grades, records, powerup banking, glory kills, equipment detection, cancel payouts, slow-motion triggering |
| `csh_classes/feedback.txt` | 1303 | All UI effects: callouts, floating text, pips, hitmarkers, cancelled-target brackets, popup placement |
| `csh_classes/core.txt` | 1170 | `csh_Brain` (per-monster, sees every damage event) and `Cancel_Controller` (cancel windows) |
| `csh_classes/intent.txt` | 438 | **The monster intent chain.** `Cancel_IntentTracker` (one per monster), `Cancel_IntentCue` (the cancel flare) and `Cancel_IntentChain` (a `StaticEventHandler`, so what it learns survives a map change). Learns how many tics each attack takes by watching hits land, and drives the cancel window off that countdown |
| `menudef.txt` | 890 | Options menus |
| `csh_classes/score_hud.zsc` | 533 | HUD block, cooldown ring, results card, slow-motion tint |
| `csh_classes/hitlocation.txt` | 433 | Hit resolution + shot-state registry (13 states) |
| `csh_classes/elements.txt` | 347 | Elemental classification, finisher classification |
| `cvarinfo.txt` | 540 | 195 cvars |
| `csh_classes/powerups.txt` | 216 | Reward catalogue |
| `csh_classes/profiles.txt` | 199 | Per-monster head-zone profiles |
| `csh_classes/slowmo.txt` | 206 | `csh_SlowMark` and `CSH_SlowMo` — the local slowdown |
| `csh_classes/resultsscreen.txt` | 411 | `CSH_ResultsScreen` — this mod's own results card, drawn in its own face and needing no device. Honours `csh_tally_page` the way the device does. Names no PDA class; the device's own screen is `CSH_StatusScreen`, in the pda mod |
| `csh_classes/selftest.txt` | 298 | `CSH_Diagnostics` — the self-test and the results-grid art sweep |
| `csh_classes/SBS/` | 555 | Lewisk3's HUD projection library — **unmodified, do not touch** |
| `csh_classes/handler_HUDEffects.zsc` | 332 | Lewisk3's UI effects. `UIEffect` and `Effect_HitCombo` are his and untouched; `CSH_UIEffects` is ours and holds the push and the on-screen caps |
| `csh_classes/visuals.txt` | 173 | World sprites for the hit effects |
| `csh_classes/handler.txt` | 115 | Spawn hooks, attaches `csh_Brain`, per-mod compat |
| `csh_classes/compat/` | 393 | Four inherited 1.2 puff replacements - Project MSX, Nightshift, Final Doomer, Extra Crispy. Live code: `handler.txt` dispatches them from `CheckReplacement`. None of those mods is in the target stack |
| `csh_classes/delayer.txt` | 80 | Anti-stacking tokens |
| `language.txt` | 145 | DamNums damage-type colours, and nothing else. No code; see §6b |
| `tools/audit_damagetypes.py` | 210 | Parses `Classify` and `language.txt` out of the real files and checks them against PB's whole damage-type vocabulary. See §2 |

**Line endings are mixed, and the split tracks what has been rewritten.**
CRLF: `delayer.txt`, `handler.txt`, `visuals.txt`, `SBS/`, all four `compat/`
files, and this file. LF: everything rewritten since 1.2, which is every
other file in the table. A patch written for the wrong ending matches
nothing and reports nothing - that has already cost one failed edit here.
Check the file before patching it; `tr -dc '\r' < f | wc -c` settles it.

`core_ui_old.txt` is gone - it was dead 1.2 code. So are `checkHeadshot`,
`headshot_Ignore` and `csh_visualFX` in `zscript.txt`, superseded by
`CSH_Profiles` and the switch in `PlayVisualEffect`.

`csh_Brain` is an `Inventory` attached to every `bISMONSTER` actor on spawn. It
already intercepts every damage event, which is why the hit-zone, element and
burst logic all live there rather than in a separate system.

---

## 3a. Where numbers live — the three layers

Added 2026-11-10, after the settings menu reached **218 sliders** by following
a rule that had been misread. "Harvest every hardcoded number into a config
file" was about a single source of truth for the DEVELOPER. It was never about
exposing every number to players. `audit_dials.py` had encoded the misreading
and was failing the build unless every cvar was menu-reachable, which is how
the menu got that way and why it could not shrink.

**The separation is by PROVENANCE, not by feature, because the three kinds of
number have different lifetimes.**

| layer | example | where | expires when |
|---|---|---|---|
| **Measured facts** about PB/GK/the pack | zone multipliers, attack lead times, the parryable roster | generated tables: `csh_pbscale.txt`, `../parry/csh_attacks.txt`, `csh_projectiles.txt`, `rangemon.txt` | PB updates |
| **Design constants** — ours, chosen | grade rungs, point values, `csh_damage_curve` | `cvarinfo.txt`, under the DESIGN CONSTANTS banner, all `noarchive` | you change your mind |
| **Player settings** | HUD corner, volumes, which reward per tier | `cvarinfo.txt` PLAYER half, and the menu | never |

**The rule worth keeping: a number you MEASURED and a number you CHOSE must
never share a file.** One of them stops being true when a parent mod updates
and the other does not, and a file that mixes them cannot be re-harvested.

### What enforces it

* `tools/audit_dials.py` checks the split **both ways** — a design constant
  appearing in the menu fails, and a player setting missing from it fails.
  Adding a slider for a tuning value therefore breaks the build until somebody
  edits the `PLAYER` set on purpose. 53 settings, 177 constants.
* `tools/split_cvars.py` re-sorts `cvarinfo.txt` into its two halves and
  groups the constants by system. Idempotent; re-run it after adding cvars.
* `tools/make_defaults.py` emits `csh_defaults.txt`, which is what makes the
  file provably the source of truth — see below.
* `tools/audit_orphan_cvars.py <config.ini> [--fix]` finds keys in a player's
  ini that **no mod in the tree declares any more**, which is the blind spot in
  `audit_stale_cvars.py`: that one compares present values against defaults this
  mod once shipped, so a cvar deleted outright is invisible to it. Measured
  2026-11-15, after the cancel telegraph's 13 cvars were removed, it reported
  "No stale defaults" while 71 dead lines sat in two configs.
  It builds the declared set from **every CVARINFO in the tree, inside pk3s as
  well as source directories** — 338 lumps declaring 4266 cvars — because
  Axel's Arcade Doom owns `csh_*` names of its own and trusting only the source
  trees would delete another mod's live settings.

### Why the constants are `noarchive`

An archived cvar is written into whoever's config and then **silently
overrides the default edited in the file**. This has already cost this tree
two measurement runs: a stale `csh_cancel_heavy = 250` sat in an ini after
the source had moved to 100, and two sweeps measured a threshold that existed
nowhere in the code. `noarchive` means the file wins. The console still takes
a live value for an experiment; it just cannot persist and outrank the file.

### Why it is ONE file and not two

A second lump named `CVARINFO` in a subdirectory is **not picked up** from a
directory-loaded mod. Tried 2026-11-10: `tuning/cvarinfo.txt`, 172
declarations moved, 287 "unknown identifier" errors, and the file was never
mentioned in the log. The engine does loop over every CVARINFO lump
(`d_main.cpp:1639`), but only root is seen, and a directory has one root.
Do not retry this; consolidate inside the one file instead.

## 3b. The stack report — `netevent csh_report`

Also Diagnostics -> Stack Report. `CSH_Report` in `csh_classes/report.txt`.

The measured tables are each stamped with the pk3 they were harvested from,
and **nothing checked that stamp against the pk3 actually loaded.** Update PB
and every table silently describes the old one while the menu looks perfectly
healthy and every downstream number is wrong. This tree has been bitten by
that twice already — the monster-pack stack break, and thermal's catalogue
counts coming in 1.7x to 3x off the live stack.

The report answers three things a config file cannot, all counted from the
live engine at the moment you ask:

1. **What is loaded** — lump LENGTHS as a build fingerprint, the same trick
   `CSH_Records.MapKey` uses on mapsets and for the same reason: ZScript
   cannot ask which file a lump came from (`Wads` has no container accessor,
   `base.zs:877-888`). Plus the roster as the engine sees it.
2. **Do the tables still describe it** — coverage in BOTH directions, because
   they fail differently. Rows naming a class that no longer exists means the
   table is STALE; live classes the table never heard of means it is THIN. One
   percentage would hide whichever is happening.
3. **Is my number in effect** — every cvar whose live value differs from the
   default the file declares. ZScript cannot read a cvar's default (`CVar` has
   getters and `ResetToDefault`, nothing else), so `make_defaults.py` ships
   them as data and the report diffs against that.

Measured on the real stack, 2026-11-10:

```
  live roster: 638 monster classes, 443 countkill, 44 bosses
  attacks           1463 rows, 1463 resolve, 0 stale, 274 live monsters unlisted
  parry roster       145 rows,  145 resolve, 0 stale, 329 live monsters unlisted
  projectiles         86 rows,   86 resolve, 0 stale
  all 230 values match cvarinfo.txt
```

**0 stale everywhere** — the tables match the PB currently loaded. The gap
they do show is coverage: the attack corpus knows 169 of 443 countkill
monsters and the parry roster 114. That gap was always there; nothing could
see it before.

Two traps if you extend it. `csh_projectiles.txt` is keyed on the PROJECTILE
class, so the monster-coverage figure is meaningless for it and is switched
off per table (`monsterKeyed`). And use the single-letter colour codes
(`\cj`, `\cg`) the rest of the mod uses — `\c[Gold]` printed literally.


## 4. Cross-mod hooks — verified against source, not guessed

Every one of these was confirmed by reading PB/GK source or the engine. If a hook
appears broken, re-verify against source before re-tuning.

| Hook | Signal | Verified at |
|---|---|---|
| Glory kills | damage type `Execution` | `glorykills/zscript/GloryKills/BaseWeapon_Glorykill.zsc:101` + PB's own `A_Die("Execution")` |
| Brutalities | damage type `Fatality` | 252 `Death.Fatality` states in PB |
| Crucible / Blood Punch | damage types `Crucible`, `BloodPunch` | GK `AGENTS.md` damage-type table |
| Fire | `fire`, `burn`, `flames`, `incinerate`, `greenfire`, `fireexplosion`, `fallinlava` | PB weapon DECORATE |
| Ice | `ice`, `freeze`, `frost`, `iceexplosion` | ditto |
| Electric | `plasma`, `railgun`, `stun` | ditto |
| **Corrosion** | **`disintegrate`** | `PB_AcidGrenade`, `LiquidAcid`, `AcidSpot`, `CausticGreenPlasmaBall` all use it |
| **Blast** | **`explosiveimpact`**, `explosive`, `explosives`, `blast`, `quadblast`, `shrapnel`, `landmine`, `kamikaze` | `ExplosiveImpact` is PB's most-used type: 25 `DamageType` properties, 356 `Death.` states. Rockets, thrown grenades, prox mines, BFG, barrels |
| **Hit zone** | damage types `Head`, `Arm`, `Leg`, `Dick` | PB *replaces* the damage type with the zone it chose: `GetLimbDamage` (`MathNMixins.zsc:432-515`) -> `DamageMobj` (`BulletProjectile.zsc:48,:71`) |
| Equipment use | `FlameBelchReady` / `IceBombReady` token taken | `BaseWeapon_Glorykill.zsc:420,438,455` |
| **Parried projectile** | a `Parry_Mark` item on the **inflictor** | the parry mod's own `Parry_Mark`, resolved by `FindOptionalInv`. The parry sets the missile's `target` to the player, so a returned shot reaches `ModifyDamage` as an ordinary player hit (`p_map.cpp:1269-1273` is why it damages monsters at all) |
| **The act of parrying** | a `Parry_Flash` actor spawning | matched on the class *name* in `WorldThingSpawned`. `args[0]` projectiles caught, `args[1]` last-instant, `args[2]` trigger (0 key, 1 kick, 2 punch, 3 quick melee), `target` the player |
| **Fire mode** | a plain Inventory latch on the PAWN, per weapon | 12 verified; PB's 38 weapon-wheel `tokentogive` tokens are all transient REQUESTS and unusable - see 4b |
| **Night vision** | a `PowerLightAmp` SUBCLASS in inventory | engine class, so no linkage. `PB_PowerLightAmp : PowerTorch : PowerLightAmp` (`Powerups.zsc:252` + `powerups.zs:883`), `RailgunInfrared : PowerLightAmp` (`RAILGUN.dec:1684`) |
| **Thermal imager** | `THV_Service`, found by string | added to the thermal mod for this. `ServiceIterator.Find` matches a STRING (`service.zs:106-126`); `InitServices` instantiates every `Service` subclass at startup (`vmnatives.cpp:72-84`), so declaring the class IS the registration |
| **Alternate attack** | `Weapon.bAltFire` AND no magnification | the latch alone is wrong on 12 of PB's 29 `AltFire` blocks, which are the sights toggle - see 4b |

**Traps already hit here — do not repeat:**

- **`BlockThingsIterator` can never return a projectile.** The `Projectile`
  combo sets `MF_NOBLOCKMAP` (`thingdef_properties.cpp:1071`), so no missile is
  ever linked into the blockmap. Three builds of the parry mod scanned the
  blockmap for incoming fireballs, compiled clean, and caught nothing; its
  self-test reported the test shot as "100 units away, missile 1, catchable 1
  (ok)" and "missiles seen 0" in the same line. Collect missiles from
  `WorldThingSpawned` instead - walking the thinker list every tic means
  thousands of actors with PB's gore in the world.

- `GloryKillPuff` carries `damageType "GloryKill"` and looks like the obvious
  hook. **It is dead code**; GK's own notes confirm nothing applies it.
- `WorldThingDied` populates **only** `Thing` and `Inflictor`. It does **not**
  set `DamageType` or `DamageSource` (`events.cpp`). Finishers must be detected
  in `WorldThingDamaged` and consumed at death. The current code does this.
- `A_Die` passes a **null source and inflictor**, so credit for a finisher falls
  through to the monster's own `target`.
- Casting a string literal to `class<Inventory>` is resolved at **compile time**,
  so naming another mod's class makes this mod fail to load without it.
  `FindOptionalInv()` in `score.txt` searches `AllClasses` at runtime instead.
- **`Name` comparison is case-INsensitive.** `FName` hashes through `tolower`
  (`superfasthash.cpp:75-76`) and compares with `stricmp` (`name.cpp:116`), so
  `damageType == 'Fire'` already matches PB's DECORATE `"fire"`. Three files
  used to justify a lowercased-String pass with the opposite claim. The String
  pass is still needed for *substring* stems, nothing else.
- **`out` is a reserved word** (the parameter modifier). Naming a local `out`
  produces five parse errors that name every line using it and never the
  declaration. Same family as `states`.

- **`name` is the TYPE `Name`**, and identifiers are case-insensitive, so an
  `out String name` parameter dies at its first assignment with
  `Unexpected '=', expecting identifier`. Same family as `out` and `states`.
  Measured 2026-11-15 on `CSH_Loadout.AmmoSlot`.

- **A field and a method cannot share a name**, for the same case-insensitive
  reason: a field `gearClass` and an accessor `GearClass()` is
  `Attempt to redefine 'GearClass'`. Hit twice in one file.

- **A ZScript literal class cast cannot see a DECORATE class, even when that
  mod IS loaded.** `(class<Weapon>)("PB_RocketLauncher")` fails to compile with
  PB present, because `ROCKETLAUNCHER.dec` is parsed after ZScript. This is
  sharper than the compile-time-cast rule above: walking `AllClasses` is the
  only way to reach a DECORATE class at all.

- **ACS can read any field on any actor by name, and that is a usable
  cross-mod channel** (researched 2026-11-15, NOT built). `GetVarAddrType`
  resolves the field with `FindSymbol(varname, true)` and only blocks native
  fields for WRITES (`p_acs.cpp:4858-4866`); permitted types are int, float,
  bool, String and read-only Name. Reached from an EventHandler with
  `Level.ExecuteSpecial(84, theActor, null, false, -int(scriptName))` - special
  84 is `ACS_ExecuteWithResult` (`actionspecials.h:85`), and `ExecuteSpecial`
  takes the activator EXPLICITLY, which `Actor.ACS_NamedExecuteWithResult` does
  not: that one does not resolve from a handler at all. Measured reading
  `rocketLauncherMode = 'Standard'` off a live `PB_RocketLauncher` from a mod
  naming no PB class. **Two traps:** a String-field miss returns index 0, which
  ACS reads as an arbitrary POOLED string rather than `""` (measured: it
  returned `'health'`), so capture the raw int and reject 0 before treating it
  as a string; and an int-field miss returns 0, indistinguishable from a real
  0, so gate on the weapon's class name first. Probe kept outside the tree.

- **Two handlers writing the same state in `WorldTick` are ordered by LOAD
  ORDER unless one of them says otherwise.** Handlers are kept sorted by
  `Order` ascending and run from the head (`events.cpp:289`), so a higher
  `Order` runs later; ties fall back to registration order. Neither Bullet Time
  X nor this mod set one, and a repair that has to run *after* another mod's
  write therefore won when the stack was built one way and silently lost when
  it was built another. If a fix depends on running last, `SetOrder()` it.

### 4a. The `PSprite.Tick` null-state abort — fixed, with the A/B

Symptom, twice in play, both times on the line directly after `Bullet Time!`:

```
VM execution aborted: tried to read from address zero.
Called from PSprite.Tick at uzdoom.pk3:zscript/actors/player/player.zs, line 2835
```

Three mods have to line up for it, and none of them is wrong on its own:

1. **Glory Kills creates stateless draw-only weapon layers.**
   `player.GetPSprite(layer)` CREATES the layer with a null state
   (`p_pspr.cpp:298-330`), and `PB_SetPRCounter`, `A_SetOverlaySprite`,
   `A_SetWeaponSprite` and `A_SetFlashWeaponSprite` then write only `Sprite`
   and `Frame` (`BaseWeapon_Functions.zsc:2034, 2329, 2335, 2354`). That is a
   normal idiom - the plasma ammo counter digits are drawn this way. Such a
   layer sits at `Tics` 0, ticks once to -1, and never ticks again.
2. **Bullet Time X arms them.** While engaged it rewrites every weapon layer's
   tic count each tic and floors it at 1 (`BulletTime.zs:990-991`). -1 means
   "never tick this"; the clamp turns it into 1. Its layer list is -100..99
   plus `PSP_FLASH` 1000 (`:814-820`).
3. **The engine does not null-check.** `PSprite.Tick` ends with
   `if (!Tics && Caller != null) SetState(CurState.NextState);` -
   `Caller` is checked, `CurState` is not (`player.zs:2835`).

**This mod supplies the trigger** - a perfect cancel presses bullet time - so
the fix belongs here. `CSH_PSpriteGuard` (`csh_classes/pspguard.txt`) runs at
`Order 1000000`, i.e. after Bullet Time X, and pins any stateless layer back to
`Tics = -1` before the next `PlayerThink`. That is the engine's own invariant
for a psprite with nowhere to go, and it is the value the layer held before
bullet time touched it. Bullet Time X re-clamps it every tic and the guard
re-pins it every tic; that steady state is stable and the layer stays exactly
as un-ticking as its author intended.

An earlier version of this guard lived inside `CSH_ScoreHandler` at the default
`Order` 0, lost the race against Bullet Time X's own `WorldTick`, and the abort
survived it. That is the trap in the bullet above.

**Measured, A/B, on the real stack** - `E:\tmp\psp_ab.ps1 [-NoGuard]`.
`E:\tmp\psp_probe` creates a stateless layer 37 and presses the bullet time
key itself, both from `WorldTick`, so neither half needs input. It now presses
**twice**, at t160 and t240; this table is the first press only, and the second
is the release edge below:

```
-NoGuard                           guard
probe: created layer 37,           probe: created layer 37,
       state NULL, tics 0                 state NULL, tics 0
                                   csh psprite: layer 37 ... has no state
                                                - caller PB_DMR. Pinned to -1.
probe t160: tics -1 state NULL     probe t160: tics -1 state NULL
Bullet Time!                       Bullet Time!
probe t161: tics 1 state NULL      probe t161: tics 1 state NULL
VM execution aborted: tried to     probe t162..t200: tics 1 state NULL
read from address zero.            probe: SURVIVED 80 tics past arming
  PSprite.Tick ... line 2835
```

The probe reads `tics 1` every tic in the guarded run because the probe itself
has no `Order` and so reads *before* the guard's pass. That is the steady state
described above, not a failure to repair.

**The release edge, which the first A/B missed.** That A/B only ever *engages*
bullet time, and the crash kept happening in play. The other edge is the one
that gets you: Bullet Time X toggles from its own `NetworkProcess`
(`BulletTime.zs:70-82`), and the stop path runs the same tic arithmetic in
reverse - `tics / multiplier`, floored at 1 (`:990-991`) - over a layer this
guard pinned to -1 at the previous `WorldTick`. `PlayerThink` is the next thing
to read that layer (`p_tick.cpp:168` before `:171`), so **no `WorldTick` pass
runs in between** and a `WorldTick`-only guard cannot cover it. Handlers
receive an event in `Order` sequence from the head of the list
(`events.cpp:931`), so the guard repairs from `NetworkProcess` as well, which
lands in the same dispatch right behind Bullet Time X.

This mod presses that key for the player at both ends - `PressBulletTime`
starts a slowdown and `score.txt:2283` sends the same event to end it - so
every cancel-driven slowdown ends on this edge with no player input at all.

Measured on the full stack, `E:\tmp\psp_probe` extended to press the key twice
(log `E:\tmp\psp_off_guard.log` against `E:\tmp\psp_off_fixed.log`), read
through `E:\M.Doom\Addons\CUSTOM\psptrace`, which logs the layer table from
`Order -1000000` and `Order 2000000`:

```
WorldTick guard only                     with the NetworkProcess hook
[t240 pre  net:BtKeyDown] [37 t=-1 ...]  [t240 pre  net:BtKeyDown] [37 t=-1 ...]
[t240 post net:BtKeyDown] [37 t=1 ...]   [t240 post net:BtKeyDown] [37 t=-1 ...]
[t240 post ARMED] layer 37 tics 1        probe: SURVIVED 80 tics past release
VM execution aborted: tried to read
from address zero.
  PSprite.Tick ... line 2835
  PlayerPawn.TickPSprites ... line 559
  PlayerPawn.PlayerThink ... line 1740
```

`csh_debug_psprites` (Diagnostics -> "Stateless Weapon Layers") names each
offending layer and its caller once per level, and reports the repair count on
level exit.

### 4b. The loadout layer — what the player had SET UP when a shot landed

`csh_classes/loadout.txt`, published by `csh_classes/service.txt`. Four
questions: which gun, which fire mode, what is being carried, and which imager
is up.

**The three bits it sets are QUIET.** `CSH_THERMAL`, `CSH_NIGHTVIS` and
`CSH_ALTFIRE` are appended to `TierAt` (20-22, `TIER_COUNT` 23) so the lifetime
cancels and the SKILLS roster pick them up for free — appending is free, the
`SKILLS_FORMAT` guard did not need bumping. But `CSH_ShotStates.IsQuiet` keeps
them out of three readers: `Loudest` skips them so they can never be the word on
screen, `ScoreOf` skips them so they add no points, and `CountOf` skips them so
a parry taken with the goggles up does not escalate on the goggles.

They pay through `QualifyMult` instead — a multiplier on what the shot earned on
its own merits, applied in `ModifyDamage` off the FULL flag set rather than
`freshFlags`, because an imager is up for every pellet of a burst and
`freshFlags` has already had this burst's reported states stripped out. Vision
pays once however many instruments are up.

Why a multiplier and not points: a flat value pays for every body shot taken
through the goggles. The devices make shots *easier*, so they are credit on a
good shot, never a reward for wearing them.

**The gun's name is deliberately NOT on the callout label.** It is known on
every single hit, so putting it there grew a second word on every callout in the
game. The label carries the fire mode and an active powerup only, which leaves
it empty most of the time. `WeaponWord` still resolves it for the readouts, the
probe and the self-test; four PB families share a word (all four shotguns are
SHOTGUN) and that is recorded as acceptable in the function's own comment.

#### Which fire modes can be read

**8 of the 8 weapons PB gives a mode wheel to**, and 15 weapons in total.
`tools/audit_loadout.py` prints that table, fails a GEAR row that is not a
latch, and checks that every field name the ACS library reads still exists in
PB with a type ACS can return.

| Channel | Reachable | Covers |
|---|---|---|
| Player inventory tokens | yes, `FindInventory`, no linkage | carbine semi/burst/auto, akimbo, flamer streams, M2 lightning, railgun laser, LMG missiles, quad full-blast and demon breath, Unmaker overcharge, HDMR sniper/grenade — 14 verified latches |
| A field on the weapon, **through ACS** | yes, `GetUserVariable` by name | rocket launcher, grenade launcher, shotgun, minigun, cryo rifle, pistol, SMG — see 4c |
| What it fired | yes, already the style fingerprint | a cross-check, and the only channel available at the moment of a hit |
| `Weapon.bAltFire` | yes | alternate attacks, after the magnification test below |

An earlier version of this section said **2 of 8**, which measured only PB's
WHEEL roster — five of the token-covered weapons do not use the wheel, so they
were never in that denominator. The figure undersold the feature while reading
like a defect.

**PB's weapon wheel is not usable as state.** All 38 `tokentogive` tokens are
transient requests: the weapon reads one, writes the real mode into a field, and
clears the token. `CryoRifle.zs:366-375` is the clearest — `setPrimary(PRIM_MISSILE)`
then `clearModeTokens()`. A row for one of those is a feature that loads, resolves
to a real class, and never matches.

`CSH_Loadout.ModeReadable`, published as `modeknown`, exists because `""` was
ambiguous between "readable, none set" and "cannot be read at all". A caller
conflating them reports "no mode" for a homing rocket.

#### `bAltFire` is not "the alternate attack"

It is set by `FireWeaponAlt` and cleared by `FireWeapon` (`player.zs:386,:414`),
so it is a latch saying which fire state was entered last. **Twelve of PB's 29
`AltFire` blocks are the iron-sights toggle** — the shotgun's calls
`A_ZoomFactor(1.25)` and returns to `Ready2` (`Shotgun.zs:397-412`) — so on those
weapons it stands true for every ordinary sighted shot. Magnification separates
them with no per-weapon knowledge, against the sights threshold arcade already
measures off the engine's FOV state.

#### The two imagers

Night vision needs no mod: `PowerLightAmp` is an engine class, and a
`subclass:true` test covers PB's goggles (`PB_PowerLightAmp : PowerTorch :
PowerLightAmp`, `Powerups.zsc:252` + `powerups.zs:883`), its railgun imager
(`RailgunInfrared : PowerLightAmp`, `RAILGUN.dec:1684`) and the vanilla pickup.
`PowerTorch` being `PowerLightAmp`'s child is the load-bearing fact.

Thermal comes through `THV_Service`, added to the thermal mod for this and found
by string. Asked of the mod rather than inferred from the lens it hands the
player: `THV_Lens` is withheld for the first 123 tics of a map and whenever
another colormap owner has the screen (`thv_scene.zs:368-400`), so the item is a
fact about the post-process pass, not about what the player can see.

#### Ammo

Both slots, published raw. Which slot is the magazine is a MOD's convention, not
the engine's: measured over PB it puts the pool in slot 1 and the loaded
magazine in slot 2 — shotgun `PB_Shell`/`PB_ShotgunMag`, carbine
`PB_HighCalMag`(90)/`XRifleAmmo`(31), railgun `PB_Cell`/`RailgunAmmo` — which is
the reverse of the obvious guess, and vanilla Doom has no slot 2 at all. PB also
tags its ammo POOLS and leaves its magazines untagged, so slot 2 answers with a
class name (`DMRAmmo`) and that is the documented fallback.

#### The probe, and how to extend the table

`netevent csh_loadout` dumps every item on the pawn and diffs it against the
previous press. Finding the token behind any mod's mode is: press, switch mode,
press again, read the two changed lines. The GEAR table was built that way.

#### Measured

Live, full stack, thermal up, read **through the Service by string** rather than
off the snapshot — because the internals being right proves nothing about
whether the broadcast registered:

```
loadout gear=19/19 thermal=y nv=4 amps | weapon='MARKSMAN RIFLE' mode='' known=0
service svc=y weapon='MARKSMAN RIFLE' mode='' known=0
        | slot1 'Rifle Round' 90/300 | slot2 'DMRAmmo' 31/31 | t=0 n=0 a=0
```

Both ammo figures match PB's own start items (`PB_HighCalMag, 90`, `DMRAmmo, 31`).

That run also caught a real bug: `CarbineFullAuto` is a `Player.StartItem`
(`ZSPlayer.zsc:74`), so FULL AUTO was labelling the starting DMR. Fixed with
`CSH_Gear.OwnerAt` — a per-row lowercase fragment of the owning weapon's class
name, matched against `ReadyWeapon`, which is a string test and needs no
linkage. Re-measured: `mode=''`.

#### Not verified

The hit path. The harness cannot make the player shoot, so the label appearing
on a real callout, `QualifyMult` scaling a real award, and a mode switch
counting as variety in the chain are all **unexercised**. `csh_debug_style 1`
prints the chain key, which is where a mode would show up.

#### A channel evaluated and rejected: the weapon's sprite

PB shows the modes it will not tell you — rocket launcher RL03 standard, RL09
homing, RL10 laser (`ROCKETLAUNCHER.dec:348-350`) — and `A_SetWeaponSprite` is
exactly `psp.sprite = GetSpriteIndex(str)` (`BaseWeapon_Functions.zsc:2719-2724`),
so those strings convert back with `Actor.GetSpriteIndex` (`actor.zs:687`) and
compare against `PSprite.Sprite` with no cast. Extracted 106 sprites across 8
modes with no sprite meaning two modes.

**Rejected because it is not deterministic, and superseded by 4c**, which reads the field itself. `ROCKETLAUNCHER.dec:339-347`
precaches all six mode sprites in one zero-duration block, and the ready state's
own sprite is RL03 — Standard's marker — whatever mode the weapon is in, until
the guard on the next line corrects it inside the same tic. A read landing in
the wrong instant returns a confident wrong mode, which is worse than the empty
string it returns now. Usable only behind a "held N consecutive tics" filter,
which costs lag and needs the transient durations measured in-engine.

### 4c. Reading another mod's weapon fields through ACS

`acs/csh_modes.acs` (source under `tools/acs/`), `csh_classes/acsmodes.txt`,
built by `tools/make_acs.py`.

Six of PB's weapons keep the current fire mode in a FIELD on the weapon class.
ZScript cannot read a field without a compile-time cast to the owning class,
and naming a PB class would stop arcade loading without PB. **ACS can**, and
this is the channel that took fire-mode coverage from 7 weapons to 15.

`GetUserVariable` resolves a field by NAME at runtime: `GetVarAddrType` does
`FindSymbol(varname, true)` over the class and its parents, with no `user_`
prefix requirement, and blocks native fields only for WRITES
(`p_acs.cpp:4858-4866`). Permitted types are int, float, bool, String, and Name
for reads. So the PB-specific names live in the `.acs` as plain strings and
arcade links to nothing.

**The call, and why it is not the obvious one:**

```
Level.ExecuteSpecial(84, weapon, null, false, -int(scriptName))
```

Special 84 is `ACS_ExecuteWithResult` (`actionspecials.h:85`), and
`ExecuteSpecial` is `native play` on LevelLocals taking the activator
EXPLICITLY (`doombase.zs`) — which is what `actor.zs`'s own comment recommends
for calling an action special outside an action context.
`Actor.ACS_NamedExecuteWithResult` is **not** usable: measured, it does not
resolve from an EventHandler at all, and it would be the wrong object even if
it did, because in a weapon action function `self` is the PAWN.

**Measured live**, one weapon raised per shot, each field read through the
arcade integration with `csh_debug_loadout 1`:

```
weapon='ROCKET LAUNCHER'   mode='STANDARD'      rocketLauncherMode  string
weapon='GRENADE LAUNCHER'  mode='IMPACT'        GrenadeMode         int
weapon='SHOTGUN'           mode='BUCKSHOT'      ShellsMode          int
weapon='MINIGUN'           mode='GATLING'       mode                int
weapon='DISPERSION RIFLE'  mode='BEAM . FLAK'   cryoPrimary/Secondary bools
```

The SMG and pistol read blank in their default state **by design**: their code
1 is "semi, no suppressor", which has no word.

#### Four traps, all measured

- **A String miss returns an arbitrary POOLED string, not `""`.**
  `GetUserVariable` returns 0 for an absent field (`p_acs.cpp:4945`), and ACS
  reads index 0 out of the string pool. On a vanilla Pistol with PB absent,
  `rocketLauncherMode` came back as the string `'health'` — a literal from the
  probe's own script. A `StrCmp` against a mode name can therefore FALSE
  POSITIVE. Check the raw int for 0 before treating it as text.

- **An int miss returns 0, which is a real mode.** `SGL_Impact` and
  `CHAINGUN_MODE` are both 0. Every script offsets its answers to start at 1
  and reserves 0 for "no answer", AND the ZScript side only calls a script when
  the weapon that declares the field is in hand. Both halves are needed; the
  offset alone cannot separate an absent field from mode zero.

- **`return` is illegal inside an ACS script** — it is function-only. acc says
  `Return can only be used inside a function`. Every early exit is an if/else.

- **The object must live in `acs/`.** At the archive root the engine said
  `Could not find autoloaded ACS library CSHMODES` and carried on silently.
  PB ships `RLACS.o` and the rest the same way.

#### What ships, and what does not

The `.acs` source sits under `tools/acs/`, which `tools/pack.py` excludes, so
only `acs/CSHMODES.o` and `loadacs.txt` reach the pk3. `make_acs.py` greps the
compiled object for all six script names before declaring success, because an
object with no scripts in it loads clean and does nothing — the same
silent-failure shape as an unregistered EventHandler.

#### Not verified

**Netplay and demo determinism.** `ExecuteSpecial` is called from play scope on
a per-tic cached path, so it should be peer-identical, but no co-op or recorded
demo was tested. Treat as unverified before shipping to a netgame.

---

## 5. Audit targets - resolved

An audit pass worked through the list below. Five defects were found and
fixed; each is recorded with the measurement or source citation that settled
it, so none of this has to be re-derived.

| Defect | Was | Now |
|---|---|---|
| Cancel windows | Detection was the whole problem. `curState == MissileState` sees 17 of PB's 106 attack entries - a zero-duration frame is consumed inside one `SetState` call (`p_mobj.cpp:533-616`, `tics = 0; continue;` at 609 for A_Jump) - and adding `MF_JUSTATTACKED` (`p_enemy.cpp:2658`, cleared at `2533`) took it to 92 of 106, with the last 14 being melee windups the engine flags nothing for (`p_enemy.cpp:2647` is a bare `SetState`). But the window was still a fixed `csh_critical_window` tics from **detection**, which has no relationship to the swing | `csh_classes/intent.txt`. The window IS a countdown to the hit, learned by watching. Measured in game (range, 7 partners, ~1000 tics, `buddha`): 25 attacks learned from 16 hits driving 433 countdowns, against 65 fallback openings (32 flag, 33 state). Melee is covered because it watches hits, not labels. The old detection is kept as the fallback for an attack not yet seen, under `csh_cancel_intent` |
| Burst collapse | `burstTic` was refreshed by every hit, making it a sliding window that never expired under sustained fire. The chaingun fires every 4 tics (`weaponchaingun.zs:31`) against a 6-tic window, so 3 seconds of accurate fire scored **once** | Anchored to the burst start. The same fire scores 13 times; shotgun pellets in one tic still collapse to one |
| Grade curve | Par is linear in monster count, score is not, so perfect play scored 3.2x par at 25 monsters and 398x at 3200 - the grade reported map size, not play | `EffectivePar()` divides out the mean multiplier for the map's size against `csh_rank_refmonsters`. Perfect play now grades the same on every size. All 12 rungs are cvars |
| Banked powerups | `ForTier` returned `CSH_PWR_NONE` (= 0) for a tier set to "Nothing", which passed every `t < 0` guard and banked a dud the HUD displayed and the key spent for nothing. Reachable from the options menu (`menudef.txt`, `cshPowerList` offers `0, "Nothing"`) | Returns `-1`. `BestBanked`/`TotalBanked` skip slot 0 so an old config's duds are ignored too |
| Record scope | Records were keyed on the bare lump name, so the 94 mapsets in the library that ship a MAP01 all shared one record and a BEST appeared on maps never played. `Wads` exposes no container accessor (`base.zs:877-888`), so `MapKey()` fingerprints the map from its own data-lump lengths instead. Measured over the library: 94 mapsets to 92 keys for MAP01, and both remaining pairs are the same map shipped twice with byte-identical lumps - zero real collisions. Behind `csh_records_permapset` | — |
| Displayed BEST | The HUD read `mapHighScore`, which has to track the live run so the right figure is persisted - so the instant you passed your record the BEST line became a second copy of the score above it, permanently gold, and the number you beat was gone. `mapPrevBest`/`mapPrevRank` are read at load and never touched during play; past the record the line shows the margin instead | — |
| Set records | There were none - only per-map. `SetTotals()` sums the best on every map tagged with the loaded set's fingerprint, which `CSH_MapIdent` scans once a session (§6b). Derived from the per-map table, not stored in a parallel one: a second table drifts the first time a per-map record is evicted, and a running session total double-counts a replay | — |
| Record legibility | A fingerprinted key is correct but unreadable - `MAP01#1A2B` does not say which of the 94 MAP01s it is. The map's title is now stored as a fourth field, `;=:|` stripped and capped at 24 chars because a level name is free text and those are the table's own delimiters | — |
| Record table | `Mid(len - 3500)` cut at whatever character fell on the boundary; a cut inside a score left a parseable entry under a truncated map name, a phantom record that then occupied the table forever. ~200 maps is roughly six mapsets | `EvictToFit` drops whole records, lowest score first, never the current map, capped by `csh_records_max` |
| Grade composition | `Performance` divided score-per-kill by par-per-MONSTER - the map's mean - while the numerator was the monsters actually killed. Kills are never an unbiased sample: the player fights the dangerous things while infighting clears the trash, and with one kill the player simply picks. Measured on a 120-monster map (mean KillValue 17, par/monster 35.7), ONE kill and nothing else graded C for a revenant, A for a cacodemon, S for a mancubus, SLAYER for a baron - B needs only 32 points and a revenant is worth 30. Reported from play as "shooting a monster gives you a B". It cut the other way too: killing only trash across a whole map graded D for the same chain quality that graded WARLORD on big monsters | `CSH_PlayerScore.parEarned` sums `KillValue` over the player's OWN kills and the grade divides by that, so the monster cancels from both sides. One kill is `1/ParScale` whatever it was - x1 against a reference x2.10, an F. Complete play is unchanged (1.43 either way), and completion still cancels because both sides are per the player's own kills. `E:/tmp/grade_par.py` |

Still open, ranked by how likely they are to be wrong.

1. ~~**Projectile hit zones**~~ **FIXED 2026-11-15** (`hitlocation.txt`).
   The lateral measure projects the hit point onto the axis across the line of
   fire. That axis came from `source.AngleTo(mo)` for every inflictor - the
   shooter's *current* bearing, which is the trace direction for a hitscan and
   a different line for a missile that flew its own heading while both ends
   moved.

   Now three branches through one `Across()` helper: a missile measures across
   `inflictor.angle`, a hitscan across `source.AngleTo(mo)`, and a sourceless
   hit falls back to the raw distance. `angle` and not `Vel`, because
   `P_ExplodeMissile` zeroes the velocity (`p_mobj.cpp:1569`) and may already
   have run; yaw is the travel direction by construction, since a missile
   spawns with `VelFromAngle` (`p_mobj.cpp:7177-7178`) and a seeker turns the
   yaw and re-derives from it (`p_mobj.cpp:1955-1970`).

   Measured, `E:/tmp/hitzone_drift.py`: the old measure returned `|sin(drift)|`
   for a dead-centre hit, reproducing this note's own 0.34 at 20 degrees and
   0.50 at 30. **The error was one-directional - it ate real headshots and
   almost never invented one.** At 10 degrees of drift 15.3% of true Mancubus
   headshots scored as body hits, 31.2% at 20 degrees, 48.6% at 30; gained
   headshots stayed at 0.0% until a 0.88-radius head at 30+ degrees. The new
   measure is exact at every drift. **Unplayed** - the geometry is proven, the
   feel is not.

2. **Ladder spacing.** Every number this item used to carry was the
   PRE-REBUILD ladder and none of it still describes the mod. `b61989c`
   replaced the whole thing: C 0.5 -> 0.7 with a new D beneath it, ANNIHILATOR
   18 -> 7, OMEGA 35 -> 14, and `csh_rank_normalize`/`csh_rank_refmonsters`
   gave way to `csh_rank_refchain`. The old figures reconcile exactly against
   those old values - 18/23 = 78%, 0.5/23 = 2%, and "all 12" was 12 because D
   did not exist - which is how they were identified as stale.

   Measured on the current 13 rungs, `E:/tmp/ladder_spacing.py`: consecutive
   step ratios run **x1.22 to x1.43**, a spread of 1.17x against the old
   ladder's 1.30x, and the bottom half of the rungs now covers 43% of the
   total climb where it used to cover 60%. The specific defect - early grades
   costing more than late ones, the first step being a x1.80 jump - is gone.
   The old top was also unreachable: OMEGA at 35x par sat ABOVE a flawless
   chain's 23x.

   **Recalibrated 2026-11-15**, asked for from play, once the composition bug
   above stopped inflating the input: `csh_rank_refchain` 10 -> 12 and
   `csh_rank_clearcap` 7 -> 5. At 10 a 20-kill chain reached S; at 12 that is
   an A and a 4-kill chain is D. The cap was SS, which let a 20%-cleared map
   reach the third-highest band on a strong chain; A is the ceiling for an
   unfinished map now. `E:/tmp/grade_dials.py` prints both tables. 15 stays
   rejected for the reason in `cvarinfo.txt`.

   **What still cannot be settled by analysis** is the old complaint's other
   half, "ANNIHILATOR is N% of perfect". Par's own definition changed in the
   rebuild, so no ratio-to-perfect carries across it; what a flawless chain
   scores under the current calibration is an in-game measurement. All 13 are
   sliders under Grades & Par. **Unplayed at these values.**
3. **Scoring balance.** Every point value, bonus and threshold is still a
   guess. They are all cvars with menu entries now, which is the precondition
   for fixing that, not the fix.
4. **`csh_Brain` cost.** Attached to every monster. `DoEffect` early-returns
   on a cancel and only walks the element array every `csh_elem_decay` (24)
   tics, so the per-tic cost is three comparisons; the rest is the engine's
   own inventory iteration, which the design cannot avoid. Not profiled, but
   no longer the obvious suspect.
5. **The cancel system is this mod's**, and names nothing of the parry
   mod's - no class, no cvar, not even in a string.

   Where it is: `csh_classes/cancel/` (5 files, 2,293 lines -
   `Cancel_Controller`, `Cancel_IntentChain`/`Cancel_IntentTracker`,
   `Cancel_Attach`, the delayers, the self-test), 33 cvars, the seven menu
   rows under **Options → Josh's Arcade Doom → Cancels**, four SKILLS pages,
   `csh_attacks.txt` and `csh_projectiles.txt`, and the two `cancel/*` sounds.
   `Cancel_Attach` and `Cancel_IntentChain` register in this mod's
   `mapinfo.txt` now.

   **The one thing that stayed is the parry link.** Returning a monster's own
   shot opens a cancel window on it, and that is a parry reward - so
   `parry.zs` asks for one by setting `args[2]` on the controller it finds
   through a `Name`, and `Cancel_Controller.doEffect` services the request
   and clears it. Neither archive names a class of the other's, and both load
   alone. Measured 2026-11-22: 40 monsters, 40 controllers, one request, one
   window opened, all 40 requests cleared.

   `csh_cancel_window`, `csh_cancel_cue` and `csh_cancel_reach` are still
   gone from every CVARINFO in the tree and survive only in prose.

---

## 6. Not verified — assume broken until played

Most of this is still unplayed. Compile-clean ≠ correct.

**Run the self-test first.** `csh_selftest 1` (or Options → Diagnostics →
Self-Test On Map Load) reports, for the map you are standing on: monster and
class counts, raw and corrected par, how many classes can open a cancel
window and how, how many allow headshots, whether the PB and Glory Kill
classes are present, and the score each grade needs here. It writes the same
line to `csh_selftest_result`, which is archived — so it can be read straight
out of the ini afterwards without the console. That channel exists because
`-stdout` dies when the window opens and `+logfile` never executes under
`-norun`; the record table already proved a cvar round-trips.

**Confirmed working in play.** Some of this is now backed by console output and
by the state left in the user's config rather than by screenshots, so it can be
relied on:

- Callouts, floating score, HUD block, records/BEST, `NEW RECORD`, AIRSHOT,
  REVENGE, OVERKILL, HEADSHOT (screenshots).
- **Cancel windows open on PB monsters, by both routes.** The console shows
  `csh crit: MeleeSergeantGK began an attack (age 554, via state)` and
  `csh crit: PB_DarkImpNamiGK began an attack (age 638, via flag)` - the state
  test and `MF_JUSTATTACKED` each firing on real monsters. This is the §5 fix
  working, not just compiling.
- **PERFECT is detected**: `cancel 0 tics into the windup -> PERFECT`.
- **Hit zones resolve on PB monsters**:
  `csh: PB_InfectedImpGK h=0.93 r=0.39 head=1 air=0 d=159` - 93% up the body, 39%
  off the centre line, correctly a head.
- **Slow motion fires**: `csh slowmo: 1.20s at x3.00 on 131 actors` - the
  slowdown reaches real actors, and that 1.20s is the whole of §6c's duration
  bug sitting in plain sight: the duration slider said 2.5s. The readout has
  changed shape twice since, so the line cannot be reproduced; the 131 actors
  are the evidence, the numbers are history.
- **Per-map record keys, titles and set tags**, read out of the live config:
  `MAP01#500C=16113:D:Waste Abandonment:;MAP01#3C6B=14306:D:Hangar:C819;`
  Two different MAP01s under distinct fingerprints, with their real names and
  a set tag. Measured 2026-11-15: of 24 stored rows, none carries a set tag -
  which is why changing the set-key algorithm that day cost nothing.

**Confirmed by engine source, not by play** — the mechanism is sound, the
presentation on top of it is not yet seen:

- Finisher detection receives its signal. `A_Die` is
  `DamageMobj(null, null, health, damagetype, DMG_FORCED)` (`actor.zs:1061`),
  damage is positive, so it takes the lethal branch that fires
  `WorldThingDamaged` with `mod` intact (`p_interaction.cpp:1511`) *before*
  `CallDie` at 1515. The stash-then-consume design gets what it expects, with
  the null source and `e.Thing.target` fallback already correct.
- Score and par survive save/load. `CSH_ScoreHandler` is a non-static
  `EventHandler`, so `WorldLoaded` is skipped on savegame restore
  (`events.cpp:662`) and the handler is serialised instead.
- The `mapPar = 0` reset in `WorldLoaded` cannot wipe map-placed monsters:
  `WorldThingSpawned` fires from `CallPostBeginPlay`, which the thinker loop
  defers to the first tic (`dthinker.cpp:610`) — after `WorldLoaded`.

**Confirmed to fire but NOT to be legible.** Slow motion is the live example:
it runs exactly as designed and the user still reported it as not working,
because `initStun()` freezes the cancelled monster (`owner.tics = -1`) so the
thing being looked at does not move, and the slowdown happens in peripheral
vision. A tint, a pitched-down sting and a higher default multiplier were added
for that; none of it is confirmed either. **A feature that fires is not a
feature that reads.**

**Never confirmed in play:**

- Elemental statuses and every combo (SHATTER, OVERLOAD, MELTDOWN, INFERNO,
  PRISM). The damage types are verified; the *stacking, decay and pips* are not.
- Glory kill / Brutality *scoring and presentation*. The signal arriving is
  settled above; what the chain, bonus and callouts do with it is not.
  `csh_debug_finishers` prints each one as it lands.
- Equipment callouts (Flame Belch / Ice Bomb), and the cancel payout that
  shortens their cooldowns.
- **The intermission column has been seen and works** - the user confirmed it
  shows most of the scoring data. The three cvars behind it
  (`csh_last_summary`, `csh_last_tally`, `csh_last_elements`) were empty in the
  live config because they were only written at `WorldUnloaded`; writing them
  during play (§8) is what made the column work.
- **The new results page has not been seen** (§6e). It replaces the card that
  used to be drawn over the next map, which had been seen and was the wrong
  answer.
- Banked powerups — **the user could not even bind the key** (see §8).
- The combo cooldown ring. It was silently missing from the build for several
  iterations and has likely never been seen.
- The upper ranks, but not for the reason first assumed. They were not
  unreachable - they were *unavoidable* on a large map, because par is linear
  in monster count and score is not. With `csh_rank_normalize` on, a flawless
  chain is 23× corrected par on any map size, which lands on ANNIHILATOR;
  APOCALYPSE and OMEGA need shot-state and glory-kill bonuses on top of a
  flawless chain. The self-test prints the score each rung needs on the map
  you are standing on.
- Whether chains in the hundreds are achievable at all.

**Parries have never been played at all.** The detection is sound - the
item arrives on the inflictor and the flash actor is matched by name, both
verified to compile with and without the parry mod - but `csh_parry_score`,
`csh_val_parry`, the chain step and the callout scale are all first guesses.
`csh_debug_finishers` prints each catch as it lands. See §6o.

**Numbers that are pure guesswork:** all point values, chain thresholds, grade
curve, powerup durations, elemental stack thresholds and decay, glory-kill chain
bonus, audio mix levels. Every one of them is now a cvar with a menu entry —
the grade ladder and chain rungs under Grades & Par and Chain & Kill Values,
the rest where they always were. That makes them tunable from inside the game,
which is the precondition for calibrating them and not a substitute for it.

---

## 6a. Elemental damage accounting

Counted in `CSH_ScoreHandler.WorldThingDamaged`, not in
`csh_Brain.ModifyDamage`. ModifyDamage returns early unless the source is a
`PlayerPawn`, and a burn or acid tick - which is most of what a status does -
usually arrives with no source, so counting there would have recorded the hit
that lit the fire and nothing after it.

The filter is: damage to a hostile monster, with a null source or a
`PlayerPawn` source, whose damage type `CSH_Elements.Classify` recognises. A
monster burning another monster is excluded by the source test.

Two accumulators. `csh_Brain.elemDamage[]` per monster, written through
`AddElemDamage()` rather than reached into from the handler, and read by the
combo callout. `CSH_ScoreHandler.elemTotal[]` per map, packed into
`csh_last_elements` for the results card and the intermission.

`CSH_EL_BLAST` is the fifth element. Adding it is why `CSH_Effect_ElemPip`
no longer centres its column row on a literal `1.5` - that figure centres
exactly four slots, and a fifth pushed the whole row half a column off.
Anything indexed by element must derive from `CSH_EL_COUNT`.

`SHATTER` still fires from `IsConcussive`, which also matches explosives, and
that branch runs **before** `Classify` in `ModifyDamage` - so an explosion
into a frozen target is a SHATTER and leaves a blast stack, never both
combos. `PRISM` is deliberately still 3 active elements, not 4.

## 6a2. The element pip, and why its tiers are measured not spaced

`CSH_Effect_ElemPip` carries three facts, revealed by distance: WHICH element
(icon + colour), WHAT it has taken off that monster (a number), and HOW MUCH
is left (a stack bar). A status that has stopped being refreshed is dimmed
rather than dropped - it is still dealing damage, which is the cue to re-apply.

**The obvious implementation is wrong, and was tried first.** Cutting the
tiers at thirds of `csh_elem_pipdist` puts unreadable marks on screen, because
the icon scale floors at 0.25 (`clamp(300.0 / dist, 0.25, 1.0)`) and past that
point distance and rendered size stop tracking each other. Measured at the
default icon size: the number band reached 1014 units where it renders **4.8px
tall**, and the bar band reached 512 where the bar is **1.7px**.

So the tiers gate on **real pixels** - `PIP_NUM_MINPX` 9.0 and `PIP_BAR_MINPX`
2.0, checked against `fnt.GetHeight()` and the icon's own drawn size. That
holds at any resolution, aspect and icon size, and it makes
`csh_elem_pipscale` extend the detail outward, which is what anyone turning it
up expects. Below about 0.35 the bar is sub-pixel and correctly never drawn.
`tools/audit_pip_legibility.py` prints the table and parses every constant out
of `feedback.txt`, so a future edit to the scale curve breaks the audit rather
than silently the display.

Two other things in that class are load-bearing:

- **State is sampled in `PlayUpdate`, not read in `Draw`.** `Draw` runs once a
  frame and `PlayUpdate` once a tic, and play scope is the only scope that may
  call `csh_Brain`'s accessors. `Draw` now does no `FindInventory` at all; it
  used to do two.
- **`csh_elem_pipmax` is a GLOBAL ceiling, not per-monster.** At 6 with four
  elements that was about a monster and a half; the fifth element cut it to
  barely one, so a single heavily-statused monster ate the whole budget and
  every other monster showed nothing. Now 10. Anything bounding pips has to be
  read against `CSH_EL_COUNT`.

`CSH_Elements.GetRGB` exists beside `GetColor` so the bar is the colour of the
icon above it by construction - the values are the exact fills
`tools/make_icons.py` generates the art from.

---

## 6b. Map identity, and optional integrations — DamNums and the rest

**Map identity is this mod's own**, absorbed from the standalone `map_titles`
mod on 2026-11-15. `csh_classes/mapident.txt` owns it; read that file's header
before touching any of it.

| What | Where | Receipt |
|---|---|---|
| Is this map's name really its own, or the IWAD's? | `CSH_MapIdent.OwnTitle()` against `csh_iwadnames.txt` (202 stock names, generated by `tools/make_iwadnames.py`) | 14 sets / 258 maps (9.4%) of the library inherit. Live: Equinox MAP01 reports `Entryway`, Ancient Aliens MAP01 reports its real name |
| Why exact text and not a `"Level N:"` prefix test | 365 of the library's 709 DEHACKED/LANGUAGE name replacements KEEP that prefix | A prefix test would hide Ancient Aliens, Going Down, Hadephobia and Drought |
| Why the table holds stripped names | `LookupLevelName` strips a `"<n>: "` / `"ExMy: "` header itself (`g_mapinfo.cpp:318-363`) | Bare DOOM2 MAP01 reports `Entryway`, never `Level 1: Entryway` |
| Which set is this, and how big | `CSH_MapIdent.ScanMapset()`, once a session, published as `csh_setkey` / `csh_mapcount` | DOOM2 = 32 maps (320 without the header rule). Shadowed copies skipped, so Equinox over DOOM2 is 32 and not 45 - `CheckNumForName` returns the winning copy, `filesystem.cpp:832-836` |
| Where the answers go | `csh_map_title`, `csh_setkey`, `csh_mapcount` - both readers want them and they sit in different scopes | The card draws in ui, `RecordTitle()` banks in play |

**The card is `CSH_TitleCard`, not `CSH_MapCard`**, because ZScript
identifiers are case-insensitive and the cvar `csh_mapcard` would then BE the
class. The compiler reports that as `Invalid global identifier` against the
CVAR (`codegen.cpp:6754`) - a message that points away from the collision.

The author line did not come across: `level.AuthorName` is empty on all 2,737
maps of the 113-set library and on every probe run. Nor did a show-again key -
`csh_showrecords` already prints the map, its title and its record.

| Mod | How | Breaks without it? |
|---|---|---|
| **DamNums** | `language.txt` only - DamNums looks up `DAMNUM_TYPECOLOR_<type>` in LANGUAGE (`damnum.txt:147`), which its author documents as the dependency-free hook. No ZScript at all | No. The strings are inert |
| **Target Spy** | **Nothing. Deliberately.** It ships the one usable extension point in the stack - subclass `ts_ExternalActorInfoProvider` and it finds you via `AllClasses` - but ZScript inheritance resolves at COMPILE time, so any bridge is a hard dependency by construction. A bridge existed briefly and was removed; the enriched element pips show the same per-element stacks and damage with no dependency at all. Do not rebuild it | n/a |
| **Project Brutality hit zones** | The damage type itself. No class reference | No. A non-PB weapon simply never produces one, and the geometric band covers it |

None of them may be referenced by class name. A global identifier for another
mod's cvar, or a literal cast to its class, resolves at compile time and would
make this mod refuse to load without it.

DamNums needs no help to show damage-over-time: its tracker polls
`owner.health` every tic (`events.txt:90`) and reads `owner.DamageTypeReceived`,
which the engine sets on every damage call (`p_interaction.cpp:1429`). Only the
colour mapping was missing.

**Neither DamNums nor DmgIndicatorsv2 is a source of data.** DamNums' entire
public surface is that one LANGUAGE key; DmgIndicatorsv2 only draws arrows for
damage taken *by the player* (`EventRender.txt:28`) and exposes nothing. Both
are consumers of what this mod already sees first-hand in `ModifyDamage`.
Monster names, rank and class come from **Target Spy**, and even there the
name is `GetTag()`, which falls back to the class name (`p_mobj.cpp:7906`) -
PB sets no monster tags, and the monster pack sets 59 across ~2097 classes.
The "rank/class" display is the Champions mod's tokens (`ts_data.zs:54-70`),
and Champions is not in this tree.

Load-order caveat on the colours: the last LANGUAGE lump loaded wins, because
the parser `Insert`s into one map per language in ascending lump order
(`stringtable.cpp:63`, `:457`). `ICE` and `PLASMA` are the two keys where this
mod and DamNums disagree. `tools/audit_damagetypes.py` checks the table
against PB's real vocabulary; `csh_selftest` reports whether the key actually
resolved at runtime.

## 6c. Slow motion — and why it is hard to see

`csh_classes/slowmo.txt`. Only the world slows; the player is untouched, which
is a design choice that also removes the hardest part - Bullet Time X scales
200 weapon PSprite layers to keep a slowed player's gun in step
(`BulletTime.zs:809-845`), and none of that exists if the player is left alone.

**Fuel sets how often, `csh_slowmo_time` sets how long. They used to be the
same number, and that was a bug.** A trigger spent `min(fuel, time)`, so the
gain was the real ceiling and the duration slider was unreachable: a perfect
cancel earned 1.2s and then spent exactly 1.2s, never the 2.5s it advertised.
Every slowdown this mod has ever shown anyone was the shortest one its own
economy could produce, which is why it was reported as barely recognisable.
Measured under the user's archived cvars, the fix is 1.2s -> 3.1s on every
perfect cancel, 2.6x, and it does not depend on the new defaults because the
coupling is gone from the code rather than tuned around.

So: an ordinary cancel earns `csh_slowmo_gain`, a perfect one earns
`csh_slowmo_gain_perfect`, both capped at `csh_slowmo_maxfuel`. A trigger
costs a flat `csh_slowmo_cost` and always runs the full `csh_slowmo_time`.
With the gain per perfect at or above the cost, every perfect cancel slows
time; raise the cost to make it something you build up to. `csh_slowmo_ramp`
staggers the release - each actor holds its slowdown a tic or two longer than
the last, stepped by index rather than randomised because this writes actor
tics and that is game state. The world spools back up instead of cutting.
`csh_slowmo_oncancel` (default off) fires on any cancel and exists to split
a fault in two: if it works on and fails off, perfect detection is the
problem, not the slowdown.

One consequence worth knowing: at 3.1s the slowdown now outlasts the 50-tic
stagger by 1.67s, so the cancelled monster thaws *into* slow motion rather
than the window closing while it is still frozen. That is the half of §6d's
legibility problem that duration alone fixes.

**Restore is the whole risk.** An actor left with multiplied tics is slow for
the rest of the map. So the handler never restores anything: it hands out a
`csh_SlowMark`, and each mark restores its own owner on expiry or on
`OwnerDied`. Nothing outside the mark can leave an actor slow, and a destroyed
actor takes its mark with it. `MaxAmount 1` plus an `applied` flag make a
double-apply impossible; a second give only extends the window.

The mark stores the original tics and the state they belonged to, and puts that
number back verbatim. Dividing back out is not exact: measured over 36
tics/multiplier combinations, 6 lost a tic (3 tics at x3.5 returns as 2), which
would permanently speed one frame up. If the actor changed state during the
window the division is used, because the saved number no longer belongs to it.

### Bullet Time X drives the slowdown when it is installed

This used to read "Bullet Time X always wins, and it is not optional" - a
perfect cancel simply skipped its slowdown while BTX was active. That was a
cop-out, and it was rejected: the right answer is to trigger BTX rather than
compete with it. It is the better effect, the one the player configured, and it
scales the player's own movement and weapon speed, which ours deliberately
never did.

**There is exactly one way in, and it is a synthetic keypress.** BTX's
`InputProcess` catches every keydown and forwards the scancode as a
`BtKeyDown` netevent; its `NetworkProcess` matches that scancode against
whatever is bound to its own `BulletTime` command and calls
`doSlowTime(!btActive, player)` (`BulletTime.zs:62-83`). Sending the same
event is indistinguishable from a real press.

Calling `doSlowTime` directly is not available: it would mean naming
`BulletTime` as a type, which resolves at compile time and would stop this mod
loading without BTX - the trap in §4. `SendNetworkEvent` is `clearscope`
(`events.zs:220`) and the global `Bindings` carries no `ui` qualifier
(`base.zs:197`), so both are reachable from the handler.

Because the event is a *toggle*, ending the window is the same press again.
`btOurs` records that the bullet time currently running is one we started, and
only then does the timer press the key. That flag is the whole safety
property: a bullet time the player started must never be cut short by our
timer, and we must never send a press that *starts* one nobody asked for.

- `btWait` is a 5-tic grace after the press, because the event is processed
  after the tick that sent it - without it the "it never started" branch
  would fire before it had a chance to.
- If it never comes up, ownership is dropped and **the fuel is refunded**.
  Charging for a slowdown that did not happen is a quiet loss nobody could
  diagnose.
- If it ends on its own - out of charge, or the player toggled it - ownership
  is dropped and no stray press is sent.
- If it is already running when a cancel lands, the cancel does nothing.
  Pressing the key then would turn it *off*, the opposite of what a cancel
  means.

Verified by simulating BTX's own logic (`doSlowTime` at `387-425`, the charge
accounting at `203-220`) against this state machine across five cases: empty
bar with funding, empty bar without, the player pressing the key mid-window,
a cancel landing during the player's own bullet time, and a partial bar
running dry. In all five, ownership ends cleared and no stray press is sent.

**It pays for the window it uses.** Adrenaline is counted in *tics*, not
seconds: one unit is taken every `round(bt_adrenaline_duration / 15)` tics
(`BulletTime.zs:205-211`), and `MaxAmount 525` against a 15-second default bar
is the same rate from the other end (`cancel.zs:1`). So a cancel grants
`2 + tics/per` units - the margin so our timer ends the window rather than
BTX's out-of-charge path, which is its emergency stop. `bt_adrenaline_duration`
is read through `FindCVar` because it belongs to that mod. If the accounting
ever changes, the worst case is a window that ends early or a little charge
left over.

**It needs BTX's key bound**, since there is no press to send otherwise. BTX
binds `b` itself in KEYCONF, and in the live config `b` is free, so it will.
Unbound, this mod's own slowdown is used instead and `csh_debug_slowmo` says
so. BTX also prints `Bullet Time!` on every activation, which is its own
behaviour and not suppressible from here.

Ours still stands in when BTX is absent, or when its key is unbound, or when
`csh_slowmo_usebt` is off. **The two never run at once** either way - that part
of the old design was right, because both scale the same tics and velocities
and whichever restored second would restore from a number the other had
changed. Detection is still the `PostTickDummyController` actor BTX spawns on
start and destroys on stop (`PostTickDummyController.zs:27-30`), found by name
at runtime on statnum 126, sampled once per `WorldTick`.

`SlowMoAvailable()` no longer means "can it start now" - it is just
`csh_slowmo_enabled`. It used to return false while BTX was running, which
also stopped fuel accruing and hid the meter during a slowdown; fuel is a rate
limit and has to keep earning.

Residual: if BTX starts on top of ours, it will have scaled one tick's worth
of our actors before we notice. It corrects on their next state change, and it
beats fighting over the restore.

## 6d. The cancelled target - brackets and a light

A cancel had no on-target feedback at all, which is what "no context" meant
when it was reported. The two things that fire on a cancel both look away
from the target by design: the callout is thrown clear of the crosshair so it
never covers what you are shooting, and `initStun` sets `owner.tics = -1`, so
the monster you cancelled is the one thing on screen holding still.

`CSH_Effect_CancelMark` (`feedback.txt`) frames it. The box is measured, not
guessed: the monster's feet and the top of its head are each projected through
the SBS library, which gives the on-screen height exactly, and the
pixels-per-unit that falls out of those two points turns its radius into the
width. No distance, FOV or aspect term of its own - they are all already in
the two projected points. A Mancubus gets a 1.50 wide box and a Cyberdemon a
0.73 tall one because those are their real silhouettes. Arms and thickness are
percentages of the smaller dimension with floors, so a bracket at 30px still
reads; under 6px it is not drawn. The label and its colour come from
`CSH_ShotStates`, not from strings written again here, so it agrees with the
callout by construction.

The light is a `PulseLight` attached in `initStun` and removed in `endStun`,
which makes the glow and the stagger the same window by construction rather
than by a second timer that could drift. `param` is the pulse period in
seconds - the engine multiplies it by TICRATE for this light type
(`a_dynlight.cpp:911`) - and `A_RemoveLight` checks the light exists before
deleting it (`951-956`), so the removal is safe whether one was attached or
the cvar was turned off mid-stagger.

**The leak that was there and is fixed.** `doEffect`'s death branch read
`if(stunTime) endStun()`. `stunTime` reaches 0 on a tic that returns early, so
a monster killed on the very next tic arrived there still `isStunned` with
nothing left to count, and the light would have sat on the corpse for the rest
of the map. It now tests `stunTime || isStunned`. This is the same failure
shape as `csh_SlowMark`'s restore path and worth checking first on anything
else that modifies an actor and has to put it back.

Needs a hardware renderer for the light; the brackets work everywhere.
Neither is confirmed in play.

---

## 6e. The arcade results screen

**This screen lives in the pda mod now** — `pda_classes/integrations/arcade/`,
as `CSH_StatusScreen` and `CSH_ResultsPage`. What follows is still how it
works and why; only the archive changed. The end screen THIS mod ships is
`csh_classes/resultsscreen.txt`, a full card in this mod's own face: score,
grade, the figure grid, the run's flourishes and the campaign line. It reads
`csh_last_summary` and nothing else, so it and the device cannot disagree
about a number - only about how one is laid out.

One screen, this mod's own font, before the engine's level tally.

**Three attempts, and the first two are worth not repeating.** It began as a
card drawn over the *next* map for ten seconds - the one screen that should
have been a results screen, on top of a level already in progress. Then it was
a column in the spare half of the engine's tally, which put every figure on
screen twice across two screens, in the engine's stone font. Both are gone;
`csh_tally_enabled` and `DrawColumn` left with the second one.

**It runs inside `StatCount`, not as a fourth `CurState`.** The base `Ticker`
and `Drawer` both `switch` on `CurState` and send anything they do not
recognise to `drawNoState` (`statscreen.zs:839-900`), so a new state would mean
overriding both and re-implementing their dispatch. Staying inside `StatCount`
means only `updateStats` and `drawStats` change, and the base class still draws
the background underneath - which is why the page dims it rather than replacing
it.

`csh_tally_page`: 0 off, **1 before the tally (default)**, 2 after it.

- **Before**: the page opens in `initStats` and `super.updateStats` is simply
  not called while it is up, so every engine cancel sits where `initStats`
  left it and the count starts when the page is dismissed.
- **After**: `sp_state == 10` means every engine figure has finished counting
  (`statscreen_sp.zs:116-123`), so the keypress that would have left for the
  next level opens the page instead; the next one calls `initShowNextLoc()`.

**Value 1 had its meaning swapped rather than the default changed.** The cvar
is archived, and it was already `1` in the user's config, so a new default
would never have reached them - the same trap as the slow-motion cvars in
§6c. Swapping what 1 means delivered the requested behaviour with no action
from the user. Worth remembering: on this mod, *changing a default is not a
change* for anyone who has launched the game.

### INFIGHTING - monsters that killed each other

Counted in `WorldThingDied` BEFORE the player gate, because that gate returns
for every death the player was not credited with, which is exactly this
population. Lives on `CSH_ScoreHandler.mapInfights` (a map figure, not a player
one), reset in `WorldLoaded`, summary field 25, shown on the results screen in
green when non-zero.

**It resolves the killer differently from the credit chain, and has to.** The
inflictor means different things depending on how the blow landed:

| | `e.Inflictor` is | the killer is |
|---|---|---|
| melee | the attacking monster itself (`lostsoul.zs:117`, every `A_Melee` passes `DamageMobj(self, self, ...)`) | the inflictor |
| projectile / hitscan | the missile, or the puff (`p_map.cpp:4972` passes `puff ? puff : t1`) | `inflictor.target` |

So the inflictor is tested for BEING a monster first. The credit chain reads
`.target` unconditionally, which for a melee attacker hands back its VICTIM
rather than the attacker - fine for its own purpose, wrong for this one.

**Receipts.** `E:/tmp/infight_probe` pairs monsters against each other and
reads `mapInfights` off the handler live:

- 8 paired monsters, 2 died, cancel read exactly 2.
- Every logged death showed `inflictor monster=0` with `.target` resolving to a
  monster - the projectile path, observed working.
- Player kills correctly excluded: a death by `PB_45ACPHP` whose target was
  `PB_PlayerPrawn` did not move the cancel.
- **The melee branch has NOT been observed firing.** Four runs produced only
  projectile kills; a weakened `PB_Demon` pair still outlasted the harness
  window. It is derived from engine source, not measured. Anyone touching this
  should land that case before trusting it.

The cancel runs ahead of the probe's own paired deaths because the map's
monsters infight too, so the fixture can confirm a floor, not an exact total.

### The grid carries every species, and there is no OTHERS cell

The tally used to cap at `csh_tally_rows` (16) and sum the leftovers into an
OTHERS cell with a skull. Both are gone, along with the cvar and the icon.

**Nothing was bounded at either end.** `AddTally` pushes a row per distinct
species with no limit, and `DrawKilled` derives its scroll from however many
cells it is handed (`statscreen.txt:731-736`) - photographed paging through 41
as "1-20 OF 41". The cap invented a limit the screen did not have, and OTHERS
existed to cover for the cap. Removing the cap removed the reason for OTHERS.

Cost of carrying everything, measured before doing it: 21.5 chars a cell on a
real payload and 30 at the bounds audit's worst case, so even 64 species is
~1.9KB in `csh_last_tally` - nothing beside the summary and source strings
already carried. The selection sort is quadratic and stays, because it runs
once a map over a few dozen entries.

**Nothing reaches that grid except player kills.** `AddTally` is called in one
place, right after `sc.kills++`, both behind a gate that returns unless the
killer resolves to a `PlayerPawn` - checked via the inflictor's shooter, the
monster's target, then the finisher stash. Infighting, crushers and barrels
never appear. That is also why `MONSTERS n/total` and `KILLS n` can disagree on
the results screen: the first is the engine's count of the map, the second is
what you were credited with.

**A cell with no sprite falls back to its name as text**, which is correct
degradation, not a defect. Do not go hunting for a sprite-resolution bug on the
strength of a capture: `E:/tmp/csh_probe` writes a SYNTHETIC 40-row payload
("VILEA1;SPECIES 13;66|...") using vanilla sprite names, and three of them do
not resolve on a PB stack. Those greyed `SPECIES nn` cells are the fixture, not
the mod.

### It is now the end-level screen, not a page before one

`csh_tally_page` mode **1 means INSTEAD of the engine tally**: the page opens,
carries the engine's own figures, and dismissing it calls `End()` - which sets
`LeavingIntermission`, the same thing `updateNoState` eventually calls
(`statscreen.zs:626`, `:873`), so the next map starts loading with no engine
tally in between.

**1 has now been redefined twice, both times for the same reason.** The cvar is
archived and already reads 1 in any config that has launched the game, so a new
default cannot reach anybody. Giving 1 the newly-wanted behaviour delivers it
with no action from the player. The old meaning of 1 - page, then tally - moved
to **3**. 2 (after the tally) is unchanged.

The engine's figures are read live off `Plrs[me]` and `wbs` - this class IS the
StatusScreen and those are already populated (`statscreen.zs:88`, `:919`), so
routing them through a cvar would mean writing figures the engine hands back
anyway. MONSTERS / ITEMS / SECRETS / TIME / LEVEL PAR / TOTAL, at the TOP of
the left column, above the arcade figures.

**Only in mode 1.** In 2 and 3 the engine's screen still runs and printing them
here too would put every figure on screen twice - the exact mistake the second
version of this screen made.

`MONSTERS n / total` and `KILLS n` are both kept and are not the same figure:
the engine counts the map's monsters, `sc.kills` only counts what a PlayerPawn
was credited with (`score.txt:1471`), so infighting and crushers separate them.

The clocks count up like every other figure (`ClockCount`). Without it the
three time rows were the only things on the page that arrived already
finished, which reads as a failure to animate rather than as an exception.

`csh_tally_dim` (0.72) replaced a fixed 0.88. At 0.88 the engine's backdrop was
technically still there and might as well not have been; mode 1 is meant to
read as the end-level screen with the arcade page over it, not a black card
drawn second. Every figure is outlined, so the lighter ground costs no
legibility.

### The left column fits itself above the footer

`DrawZones` is pinned to `H - 186*u` while the column grows down from the
heading, so adding rows eventually lands `SET AVERAGE` on top of `HIT ZONES` -
which the engine block and INFIGHTING between them did, photographed.

`leftFit` squeezes the column to clear the footer, measured from the LAST
frame's layout exactly as `gridCells`/`gridCols` are. Counting the rows up
front would mean a second copy of every `if` in `DrawPage`, and a row added to
one and not the other is the failure that invites. It only ever tightens within
a page, so a row arriving late in the reveal cannot spring the layout back open
under the reader; the reveal takes about a second, so converging a frame late
is invisible.

**`tools/audit_statscreen_bounds.py` passed throughout this**, so it does not
model the full-payload column. The capture probe's summary stopped at field 20
and never exercised any row added after it - extended to 26, which is how the
overlap was finally seen at all.

### Drawn in real pixels, not the clean canvas

The engine's stat screen leaves `scalemode` at -1 (`statscreen.zs:959-962`), so
its inherited `DrawText` is `DTA_Clean` and its coordinates are 320x200. The
page cannot use that: CSHARCADE's glyphs are 65px tall, so they have to be
scaled, and sprite cells have to be measured in real pixels. Everything is
positioned from the screen's own dimensions against a 1080-high design space
and centred, through `PDA_TextDraw.Outlined` - the same path the HUD uses, so
the outline behaviour matches.

Line spacing is `f.GetHeight() * scl`, never a constant - the rule exists
because hardcoded advances tuned against one font overlapped by 40-85 units
when the font changed.

Content half-width is `min(HALF_W * u, W * 0.5 - 40 * u)`. **The clamp is not
decoration:** at 1024x768 the design half-width is 611px against a 512px
half-screen, and the left column started at x = -99.

**The margin is where content stops, not where it starts.** The PRESS A KEY
hint was drawn *from* `right` rather than right-aligned *on* it, and because
the margin is only `40*u` from the screen edge while the string is wider than
that gap at every scale, it ran off **every** aspect ratio - 4px at 2560x1440,
45px at 1024x768. It shipped that way and was spotted in a screenshot, not in
code.

`tools/audit_statscreen_bounds.py` now models every text element against the
real CSHARCADE glyph widths at 7 resolutions and exits 1 on any overflow,
reading `DESIGN_H` and `HALF_W` out of `statscreen.txt` so it cannot drift
from the file it audits. It was confirmed to **fail** on the old geometry
before being trusted on the new one.

### The enemy history

A grid of the monsters that died, each as its own front-facing sprite with a
count under it, rather than a list of names and numbers.

**The sprite name is captured during play, not resolved at the intermission.**
`CSH_ScoreHandler` is destroyed before this screen is built, so there are no
actors left to ask, and resolving a class name to a sprite here would mean
reaching into play scope from a UI class. `CSH_TallyArt` (in `score.txt`) owns
the resolution, in two tiers:

1. **What the monster was really drawing while alive.** `csh_Brain` ticks on
   every monster already, so it records the first frame the engine actually
   rendered (`CSH_TallyArt.FromLive`, once per monster). A rendered frame is
   not an inference.
2. **A walk of the class's state chains**, for anything killed before a brain
   tick saw it: Spawn, then See, Missile, Melee, Pain, Raise, Death, each as
   its own bounded walk.

**A single frame is not enough, and the failure is not where you would look.**
The first version read only `mo.SpawnState.GetSpriteTexture(0)`. The monster
pack's MeleeZombie opens Spawn on `ZMFW S 0`, and frame S of ZMFW was renamed
to `OLD_ZMFWS*` and no longer exists, so that read ran off the end of the
sprite's frame table. Measured across 443 countkill classes on PB + monster
pack + GK: one frame resolves **307**, the Spawn chain **362**, adding See
**363** - so 56 monsters drew as a word. `ValidateSpriteFrame` is what catches
a frame letter whose lump was deleted under it; it is a pure bounds check,
`Frame < sprites[sprite].numframes` (`p_states.cpp:1166`).

A walk cannot follow `A_Jump`, which is why tier 1 exists: on a dispatch chain
the walk is guessing which variant you actually fought.

`csh_debug_tallyart 2` prints the coverage table and the classes that still
resolve nothing. It also checks the half a resolver cannot see on its own -
that each resolved name survives the `CheckForTexture` the grid draws it
through. A name `TexMan.GetName` produced is not guaranteed to come back.

- Rotation **0** is the front view: the native call indexes the rotation array
  directly (`p_states.cpp:87`), and `alt_hud.zs:339` reads its key icons the
  same way.
- Verified against DOOM2.WAD that rotation 0 lands on the plain `*A1` lump
  every time - POSSA1, SPOSA1, TROOA1, SARGA1, BOSSA1, FATTA1, CYBRA1 - never
  one of the two-rotation `*A2A8` mirrors. So `GetName` -> `CheckForTexture`
  round-trips.
- A missing sprite resolves to `TNT1A0`; that is filtered, and the display
  name is drawn instead, **shrunk to fit its cell**. Names are capped at 18
  characters and 18 wide glyphs measure 1.11x a cell at every scale, so a
  fixed size put FRESH HORRORSPAWN through both its neighbours.
- The OTHERS cell is not a fallback. It carries its own generated skull
  (`graphics/cshicon/csh_others.png`, from `tools/make_icons.py`) packed into
  the sprite field like any other cell, because it is the one row with no
  species behind it - the icon is what it *is*.
- Cells anchor at centre-bottom via `DTA_CenterBottomOffset`, which overrides
  each sprite's own world offsets (`alt_hud.zs:105-108` does the same), so
  every monster stands on one line whatever its offsets are.

Packed format is `SPRITE;NAME;COUNT` joined by `|`, sprite first because it is
what gets drawn. `;` and `|` are stripped from the name, which comes from
`GetTag` and is free text - the same reason record titles are stripped.

The elemental strip uses the element icons that floated over the monsters,
resolved through `CSH_Elements.DamageLabel`/`GetIcon` rather than a second
table of names here, so the strip cannot drift from the pips.

`csh_results_enabled` / `csh_results_time` now govern only the on-demand card
the records key raises mid-run (`ShowLiveResults`).

Not seen in play.

---

## 6f. Style - measuring variety instead of naming moves

Project Brutality has a kick, a knife, a dash, a drop kick, an axe throw,
grenades, taunts and an alt mode on every weapon. The question was whether
that can be a metric. It can, but **not** by enumerating PB's moves - that is
a hand-kept table of another mod's internals which rots the moment PB renames
something, and it only ever works for PB.

So the metric is **variety**: every hit is fingerprinted, and the first time a
chain sees a fingerprint it has not used, that scores. It picks up a kick, a
knife, a thrown axe and each individual weapon without naming any of them, and
it works with whatever is loaded.

### The fingerprint

Damage type, lowercased, plus the inflictor's class name when the inflictor is
not the shooter. `RegisterStyle` lives on `CSH_ScoreHandler`, not on
`CSH_PlayerScore` - that one is a plain Object, so data scope, and cannot call
a play function or have its `Array<>` pushed from outside. Both of those were
compile errors on the first attempt, and both are listed in `CLAUDE.md`.

**Named moves collapse to the move, not the actor. This is the important part.**
PB gives the standing, low, berserk, air and drop kicks five separate classes
(`MELEE.dec:1473-1641`), the knife two and the grenades two. Keying on the
class scored kicking in five postures as five different ways of dealing damage
- measured at **4 x `csh_style_value` of free score per chain**, which is the
exact opposite of what variety means. The three named moves now collapse to
`move/kick`, `move/knife`, `move/thrown`. Measured again after: 5 kick actors
-> 1 source, 600 points -> 0.

The genuinely different kicks are still rewarded, just not here - an air kick
also lands AIRSHOT, and a drop kick follows a dash so it pays the dash bonus.

Measured over 19 real PB hits: 11 distinct sources, with three deliberate
collapses and **two honest collisions**:

- **Primary vs alt fire, where both emit the same projectile.** PB's Deagle
  fires `PB_50AE` from both its `Fire` and `AltFire` states
  (`Deagle.zs:131,711`). Firing mode lives in fields on `PB_WeaponBase`
  (`rocketLauncherMode`, `akimboMode`, `wheelinfo`) and reading those means
  naming that class at compile time - the §4 trap. **So "used every weapon's
  alt mode" cannot be measured honestly, and is not claimed anywhere.**
- **Two puff-less hitscans.** `P_LineAttack` passes the shooter as the
  inflictor when there is no puff, and the shooter says nothing about the
  weapon, so both read as the damage type alone.

### The three named moves

`CSH_KICK`, `CSH_KNIFE`, `CSH_THROWN` are real shot states with art, stings,
colours and cvar point values, slotted into `TierAt` above `HEADSHOT` so every
existing tier keeps its relative order. A kick to the head announces KICK,
because the kick is the interesting half.

| Move | Signal | Source |
|---|---|---|
| Kick | damage type `kick` | `MELEE.dec:1477`, shared by all four variants |
| Knife | class name contains `knife` | `MELEE.dec:1851-1892` |
| Thrown | class name contains `thrown` | `Axe.zs:443`, `ThrownGrenades.zs:56` |

Matched on damage type and class *name*, never a class reference, and
lowercased first because PB names damage types inconsistently across DECORATE
and ZScript - the same reason `CSH_Elements` does it. `GetClassName()` returns
a `Name`, so it has to be `String.Format`ed; a ternary mixing the two does not
compile.

### The three stylish kills

Not shot states - they are about what you were doing, not where you hit, so
they pay on the kill. **None of them touches PB:**

- **Taunt**: PB broadcasts `netevent RequestTaunt` (`KEYCONF.txt`, handled at
  `PBHandler.zc:47`). Netevents reach every handler, so ours sees it for
  free. Consumed on use, so one taunt pays for one kill.
- **Dash**: the engine's own `BT_USER3` bit off `players[n].cmd.buttons`
  (`constants.zs:848`, `player.zs:2-11`). PB binds its Dash to `+User3`
  (`KEYCONF.txt`), so this reads the player's input, not PB.
- **Slow motion**: state this mod already tracks. **Silent on purpose** - a
  three-second slowdown can cover several kills and a callout on each would
  bury the screen in the one moment the player is meant to be watching the
  world. The tint and the floating score already say it.

### Readout

`csh_debug_style` prints each new fingerprint with the running counts. The
whole metric rests on what another mod names its projectiles and damage types,
so there has to be a way to see the fingerprints it is *actually* producing
rather than the ones this code assumes. Run it once on a real PB map before
trusting any of the above.

### The inconsistency this uncovered, now fixed

`CSH_ShotStates.GetScore` hardcoded its point values while §6 and the README
both claimed every point value was a cvar. All twelve scoring states are cvars
now - `csh_val_perfect` through `csh_val_pointblank` - with sliders under Chain
& Kill Values and defaults equal to the literals they replaced.

Proved behaviour-neutral rather than asserted: the twelve defaults were read
back off `cvarinfo.txt` and compared to the old literals, and `ScoreOf` was
summed over **all 298 one-, two- and three-state combinations**. Zero differ.

**The glory-kill entry was deleted rather than converted.** `CSH_GLORYKILL` is
never ORed into `shotFlags` - twelve bits are, and that is not one of them - so
`ScoreOf` could never reach its 300, and executions are priced by
`csh_gk_score` where they are actually scored. Converting it would have created
a second dial for a number that already had one and that nothing read. The bit
itself stays in the name, colour, art, tint and scale tables, because it still
picks the callout.

**Three write-only fields went with it.** `lastGained`, `lastStates` and
`lastGainedTime` on the handler were assigned in four places each and read
nowhere - `lastGained`'s own comment said "for the HUD's +N flash", but the
HUD reads `sc.lastGain` / `sc.lastGainTic` on `CSH_PlayerScore` instead. They
were a superseded duplicate. Deleted on the pass that touched them, which is
what `CLAUDE.md` asks for.

Not seen in play.

---

## 6g. The on-screen cap, and why it lives in `PushEffect`

Reported as: an area weapon fills the screen about twice over before the
limiter gives way. The threshold was not the problem.

**Capping was each spawner's job, and 2 of 13 spawners did it.**
`CalloutGraphic` and `FloatText` called `CapEffects`; the other eleven called
`PushEffect` straight. Worse, `CSH_Effect_Callout_GFX` - the full-size word -
is spawned from **five** places (`CalloutGraphic`, `ElementCombo`,
`StyleProc`, `StyleKill`, `GloryKill`) and only the first capped it, so four
of the five paths that put a word on screen were unlimited. A flamethrower
lighting a dozen monsters in one tic drives exactly those paths.

The cap is applied in `PushEffect` now, which every spawner already goes
through, so a new spawner is capped without anyone having to remember. The two
hand-rolled calls are gone.

Measured, one tic of an area weapon, at the user's archived `csh_callout_max`
of 4 and `csh_floater_max` of 10:

| Monsters hit | Indicators before | After |
|---|---|---|
| 5 | 24 | 17 |
| 10 | 44 | 18 |
| 20 | **74** | **18** |

Word callouts alone went from 24 at twenty monsters to 4. The total plateaus
because `csh_fx_max` (12 transient) plus the pip ceiling (6) bounds it
regardless of how many monsters are burning.

**Two effects are exempt from the total.** `CSH_Effect_ElemPip` and
`CSH_Effect_CancelMark` are parented to a monster and live as long as the
thing they report, so culling one by a global cap would make it vanish while
its subject was still burning or still staggered. `IsPersistent` names them;
their own per-kind ceilings bound them instead.

`CapEffects` also had `if(keep < 1) return;`, so a ceiling of 1 silently
capped nothing - `PushEffect` passes `ceiling - 1`, which is 0 for a ceiling
of 1. Now `keep < 0`.

**The defaults will not reach an existing config.** `csh_callout_max` and
`csh_floater_max` are archived at 4 and 10 in the live config, so lowering
their defaults to 3 and 6 only helps a fresh one - the same trap as §6c and
§6e. The coverage fix is what actually bites, and `csh_elem_pipmax`,
`csh_hitmarker_max` and `csh_fx_max` are new so their defaults do apply.

Not seen in play.

---

## 6h. Difficulty in the grade, campaign grades, and mastery

### Par now knows what skill you picked

Grades ignored difficulty entirely - the same score on I'm Too Young To Die
graded the same as on Nightmare. `EffectivePar()` divides by `SkillFactor()`,
built from the skill's own properties rather than a table of skill names, so
Project Brutality's five and any custom skill work without being listed.

**Monster health is deliberately excluded, and this is the trap.** Par already
follows it: `KillValue` reads `GetSpawnHealth`, and the engine multiplies that
by `SKILLP_MonsterHealth` (`p_mobj.cpp:7777`). Counting it in the coefficient
would have doubled it. What is left are the axes par cannot see -
`SKILLP_DamageFactor`, `SKILLP_Aggressiveness`, `SKILLP_FastMonsters` - each
weighted by a cvar and the result clamped to 0.25-4.0, because a mod can set
these to anything and an unset float can come back as 0.

Divided, not multiplied: a harder skill should need *less* score for the same
grade. Measured against PB's actual skill definitions:

| PB skill | DamageFactor | Aggression | Coefficient |
|---|---|---|---|
| I'm Too Young To Die | 0.25 | 0 | 0.25 |
| Hurt Me Plenty | 1.0 | 0 | 1.00 |
| Ultra-Violence | 1.2 | 0.25 | 1.35 |
| Nightmare | 1.5 | 0.5 (+fast) | 1.95 |

**It does not fix §8's D-on-16k problem, and should not be reported as if it
does.** On the two real 16113 and 14306 runs it moves them D -> C on
Ultra-Violence and D -> B / D -> C on Nightmare. One or two rungs. The bottom
of the ladder is still too harsh - C at 0.5x corrected par - and that remains
a tuning job.

### Campaign grades

`SetTotals()` now returns four values instead of two: the set total, how many
of its maps have a record, the best grade reached anywhere in it, and the sum
of its grade indices. SET BEST and SET AVERAGE on the results screen come from
those.

Derived from the per-map record table, like the set total already was - no
second table, so it cannot drift from the per-map records and a replay cannot
double-count. `RankName()` is the inverse of `RankIndex()`, added for the
average.

### Mastery and FLAWLESS

The style fingerprint already catalogued every distinct damage source per map
and then threw all of it away but the count. `styleKills` runs parallel to
`styleMap`, one kill count per source, and the DEADLIEST row names the one
that finished the most monsters.

**Credited from the kill, not the hit.** `RegisterStyle` returns the per-map
source index and `csh_Brain.srcIndex` stashes it, so `WorldThingDied` can
attribute the kill to whatever actually dealt the damage - the same
stash-then-consume shape as the finisher detection, for the same reason: the
death event carries no damage type of its own.

- `srcIndex` is initialised to **-1** in `AttachToOwner`. 0 is a real source,
  so a default of 0 would have credited every environment kill to the first
  weapon used on the map - the uninitialised-enum bug in §9 again.
- Both early returns in `RegisterStyle` still return the index. Returning -1
  there would have lost attribution on every repeat hit, which is most of
  them.
- Simulated over a 64-kill map: 62 attributed across 5 sources, the 2
  environment kills correctly uncounted, arrays parallel.

Display names are tidied from the internal key - part after the slash, no
`pb_` prefix, no `puff`/`attack`/`swing` suffix, uppercased. Good on most
(SHOTGUN, SSG, KICK, KNIFE, EXECUTION), rough on a few (PLASMABALL,
THROWNGRENADE, FLAMETHING). Informative rather than elegant.

FLAWLESS hangs off the player-damage path the chain break already used. Shown
**only when earned** - a row reading "NO" on every other map is noise, not
information.

The summary string is 20 fields now. Every reader guards on `Size()` before
reaching a later field, verified by extracting the writer's format string and
every `sum[n]` in the reader: highest index 19, writer emits 20, every guard
covers the index it protects.

Not seen in play.

---

## 6i. Why the kill tally read as wrong

Reported as: 300 monsters dead and the screen showing "5 imps, 8 cursed
souls", with whole enemy types missing. The counts were never wrong - every
row was an accurate count of its class. Three things made it useless.

**It grouped by class, and the stack has thousands of them.** Project
Brutality declares ~2,223 actor classes and the Oct-26 monster pack another
644. Three hundred kills fragment across dozens of distinct class names, so
every row is a single-digit count.

Now grouped by `GetSpecies()` (`p_mobj.cpp:7509-7529`): the `Species` property
when a mod sets one, otherwise a walk up the inheritance chain to the topmost
ancestor that is still a monster. Engine-level, self-caching, no dependency.
Uppercased, which also merges PB's inconsistent spelling - `CyberDemon` and
`Cyberdemon` are ~40 classes between them. `profiles.txt` already relies on
PB's Species for the same reason and documents the same casing problem.

**Tags are deliberately not used.** The Oct-26 pack sets `Species` on 16 of
644 classes and `Tag` on **none**, so a tag-first rule would have grouped
nothing at all.

**The row cap was the dominant cause, and it is archived.**
`csh_tally_rows` is **6** in the live config, so only six types ever appeared
however many died - and nothing on screen admitted it. Default raised 12 ->
16, which reaches nobody who has played; the two fixes below are what actually
bite.

**Nothing reconciled.** `CaptureTally` now packs a final `OTHERS` cell with
everything the cap left out, and `DrawKilled` puts the kill total in the
heading - `KILLED 300`. The grid is visibly a breakdown of a number instead of
six arbitrary figures.

That also makes it self-diagnosing: if OTHERS is still huge, species grouping
did not collapse much on that stack and the row cap wants raising. Worth
knowing because **the walk cannot group PB monsters that descend directly from
`Actor`** - §"shot states" records that `PB_Afrit` replaces the Cacodemon but
descends from `Actor`, and for those `GetSpecies()` returns the class name and
groups nothing. An offline reconstruction of the inheritance graph was too
crude to predict the real group count, so the in-game OTHERS figure is the
honest measurement.

Not seen in play.

---

## 6j. The results screen counts up

The figures tick up from zero instead of appearing finished, element by
element, the way the engine's own stat screen does - which is most of why that
screen reads as a reward rather than a readout.

`Reveal(step)` claims the next slot and reports how far along it is, 0 to 1.
It is called **exactly once per element per frame, in draw order**, so the
slot is simply the order things are drawn in - and an optional row that is
absent pulls everything after it earlier, which is what you want. `revealAt`
resets at the top of `DrawPage`; `pageSpan` is written at the bottom, because
the total length depends on how many optional rows and grid cells this
particular map has. `updateStats` reads it a tic later.

**Two-stage keypress, and this is the part that matters.** The first press
finishes the count; only the next one leaves. Without it the keystroke that
skips the animation would skip the whole screen with it - and the screen is
the thing the player wanted. The engine's own stat screen behaves the same
way. `PRESS A KEY` is hidden until there is something to move on from.

Grid cells reserve their slot before they are due (`shown++` then `continue`),
so a cell appears in place rather than the layout reflowing as cells arrive.

Honours three off-switches: `csh_tally_animate`, `csh_tally_animspeed`, and
the engine's own `intermissioncounter` - which `DoomStatusScreen` already
reads into an inherited field at `initStats`, so a player who turned the
engine's count-up off gets the same here without configuring it twice.
`autoSkip()` also snaps it, since nobody is watching.

Measured. Retuned from 6/3/12 tics to 5/2/10 after the first pass ran 5.57s on
a busy map:

| Case | x0.5 | x1.0 | x2.0 |
|---|---|---|---|
| bare map, 3 types | 4.34s | 2.17s | 0.97s |
| typical, 7 types | 5.31s | **2.66s** | 1.20s |
| record + flawless + set, 8 types | 7.66s | 3.83s | 1.71s |
| everything, 17 cells | 8.69s | **4.34s** | 1.97s |

Not seen in play.

---

## 6k. The grade, rebuilt

The old grade could not be failed and could not be topped. Both ends were
broken, in opposite directions.

**The bottom was unreachable.** Par counted every monster that *spawned*, so
ratio = score/par fell with completion. Clearing a whole map while breaking
the chain on **every single kill** still scored C - the worst possible play
could not reach the lowest grade. D only ever meant "did not finish", which
is why two real 16k runs graded D: the user quits maps rather than exiting
them.

**The top was a lottery.** `parMultSum` accumulated `ComboMult(mapMonsters)`
- an *unbroken* chain across the whole map - so ANNIHILATOR needed a literally
flawless run, and OMEGA needed that plus every bonus. It wanted the perfect
map, the perfect fight and the perfect difficulty at once.

### What it is now

Three changes, each separable:

1. **Par is a reference player, not a perfect one.** `parMultSum` accumulates
   `ComboMult(1 + (n-1) % csh_rank_refchain)` - a chain that resets every 15
   kills. Cyclic, so it is a fixed quality bar that does not climb with map
   size the way an unbroken chain does. That alone retired `refScale`,
   `refScaleFor`, `UpdateRefScale`, `csh_rank_normalize` and
   `csh_rank_refmonsters`, all now deleted.
2. **The grade is performance, not ratio.** `Performance()` is score-per-kill
   against par-per-monster. Per-unit on both sides, so **completion cancels**.
   1.0 is exactly the reference player. `Cleared()` reports completion
   separately and it shows on the results screen as CLEARED n%.
3. **The top ranks are gated on clearing.** Above `csh_rank_clearcap` (SS)
   needs `csh_rank_clearreq` (75%) of the map dead, so performance cannot be
   farmed off a few perfect kills and a quit.

F is the floor. Every rank index shifted up by one, so `RankIndex`,
`RankName` and `RankColor` all moved - and the set-grade fields in the summary
are indices, so old records read one rank high. Deliberately not migrated.

### Measured

Full clear, no bonuses, 300-monster map:

| chain | perf | grade |
|---|---|---|
| breaks every kill | 0.41 | **F** |
| every 8 | 0.76 | C |
| every 15 (the reference) | 1.00 | B |
| every 30 | 1.47 | S |
| every 60 | 2.54 | SSS |
| every 150 | 6.85 | DEMIGOD |
| never breaks | 14.37 | OMEGA |

With shot/style/finisher bonuses at +50%, breaking every 150 reaches
APOCALYPSE - so the top is reachable without a flawless map, which was the
point. And completion no longer moves the grade: 100% through 10% cleared all
graded S on identical chaining, with the gate capping the partial ones.

Gate verified separately: 74% cleared with 150-kill chains reads DEMIGOD
ungated and SS after the gate.

**A CRLF regression happened here and was caught.** `score.txt` came out of
one of these edits as CRLF when it should be LF - exactly the hazard §3
documents. Converted back and re-audited; the nine CRLF files are again
exactly the documented set. Check line endings after any scripted edit to
this file.

Not seen in play.

---

## 6l. The windup tell, and why the perfect band moved

**There is no timing indicator over the monster, and this is the third
attempt. Do not build a fourth without fixing the detection first.**

Two were built and both removed:

- A **ring** of three concentric arcs. Radius was `clamp(2600/dist, 10, 90)`,
  so past 260 units it sat on a 10px floor - three arcs in a 10px circle is a
  dot. A dial needs resolution in two dimensions.
- A **bar**, which fixed exactly that: one dimension, legible at 20x3px, with
  colour carrying the state so it still read when too small for geometry.
  Measured fine. Still no use in play.

That the second one failed despite fixing the first one's measured defect is
the useful signal: **the problem was never the drawing.** The window being
shown is a fixed `csh_critical_window` tics from the moment of DETECTION. It
has no relationship to how long that monster's swing actually takes, so the
sweep is honest about a number nobody cares about. And the detection itself
has a hole - `MF_JUSTATTACKED` is missile-only (`p_enemy.cpp:2658`), melee
gets a bare `SetState`, and 89 of PB's 106 attack entries are zero-tic, so a
great many attacks open no window and draw nothing at all.

Fix the window so it tracks the monster, and close the melee hole, before
drawing anything. The two surviving cues - fullbright and the pulse light -
are binary "something is coming" tells and do not have this problem.

**Also fixed here:** `EndCue` used to run `if(!wasBright) owner.bBRIGHT = false;`
unconditionally, but `wasBright` is only written when `csh_windup_bright` is on.
With that one cue turned off, every windup ending stripped `bBRIGHT` from
monsters that were natively fullbright. Now gated on a `litByCue` flag.

---

## 6m. The chain window scales with the chain

Reported as: you build a chain clearing a mob, and the instant the last one
drops the chain lapses before you reach the next group.

A flat window punishes the wrong thing. 50 tics is 1.43 seconds, which is
fine for staying in a fight and useless for crossing to the next one - and to
the timer those two look identical. The player was not idle; there was nothing
left to shoot.

`ComboWindow(mult)` makes the window grow with the multiplier already built,
capped by `csh_combo_window_max`. Two reasons that is the right axis: the
chain that took work is the one that should wait for you, and it is the one
that hurts to lose. The cap stops an empty room being a parking space.

Measured against the archived base of 50:

| chain | before | after |
|---|---|---|
| x1 | 1.43s | 1.43s |
| x2 | 1.43s | 1.86s |
| x4 | 1.43s | 2.71s |
| **x6** | **1.43s** | **3.57s** |
| x8 | 1.43s | 4.43s |
| x12 and up | 1.43s | 6.00s (cap) |

`csh_combo_window` is archived at 50, so the relaxation lives in
`csh_combo_grace` and `csh_combo_window_max` - both new, so their defaults
actually reach an existing config. The base is untouched, so x1 behaves
exactly as before.

**The HUD cooldown ring had to move with it.** It divided `comboTimer` by
`csh_combo_window` in two places, which would have pinned the ring at full
whenever the grace made the real window longer. Both now call
`ComboWindow(ComboMult(combo))` - the same number `AdvanceChain` used.

The refresh also moved below the multiplier calculation in `AdvanceChain`, so
a chain that just climbed a tier gets the longer window on that hit rather
than one hit later.

Not seen in play.

---

## 6n. Hit zones, and the damage-source breakdown

Two additions that read data the mod was already standing next to.

**Hit zones.** Project Brutality resolves locational damage itself, and better
than this mod can: `GetLimbDamage` (`MathNMixins.zsc:432-515`) picks the zone
from where the bullet crossed the monster using *that monster's* authored
hitbox - `posHeadHB` / `posTorsoHB` / `posDickHB` / `posLegHB` and the matching
`dmgHeadMult` / `dmgArmMult` / `dmgLegMult` / `dmgDickMult`, declared as the
`MonPosHB` and `MonDMGMult` properties on `PB_Monster` (`PBMonster.zsc:74-81`),
plus per-monster `ignore*Damage` flags. It then **replaces the damage type**
with the zone and passes that to `DamageMobj` (`BulletProjectile.zsc:48,:71`),
gated on `!bNOCRITICALS`.

So on any PB bullet weapon the damage type arriving at `ModifyDamage` *is* the
hit zone. `CSH_Zones` (`hitlocation.txt`) classifies it; `csh_Brain` counts it
and trusts `Head` over the mod's own geometric band.

There is **no TORSO row** anywhere, and there cannot be: PB only renames the
type for the head and the limbs, so a body shot keeps the weapon's own type and
is indistinguishable from any other hit. Four zones is what PB actually names.

**The double-dip, and how it is gated.** PB multiplies a head hit by
`dmgHeadMult` *before* `DamageMobj` is called - `MonDMGMult` defaults to 2.0
head against 1.5 torso (`PBMonster.zsc:1925`) - so this mod's headshot factor
landed on top and multiplied the same shot twice. Measured: a head hit was
worth x2.13-x2.67 of a body hit depending on which `headScale` entry the
species table happened to match, against PB's intended x1.33.

Resolved by `csh_zone_headbonus` (default **1.5**, a deliberate arcade premium
giving a flat x2.00). It **replaces** `csh_headshot_factor_*` on these hits
rather than scaling it, and `hit.headScale` goes with it - that is a
per-species guess at the per-monster number PB already applied.
`tools/audit_headshot_balance.py` prints the table from the real files.

**The gate is a CLASS, never the damage type.** `CSH_ScoreHandler.PBRuled`
requires the inflictor to descend from `PB_Projectile` - the only caller of
`GetLimbDamage` (`BulletProjectile.zsc:48`) - AND the type to be one of PB's
four zone names. `DescendsFrom` walks `GetParentClass` against a class
resolved by name at runtime, the way `ammo.zs:73-75` does, so there is no
compile-time dependency.

This is not optional caution. **Brutal Doom Platinum deals `Head`, `Leg` and
`Dick` too** - 17 `DamageType` declarations, 120 `Death.` states - from gore
actors, kicks and one rocket, with *no* locational multiplier behind any of
them. Matching on the type name would have stood our headshot bonus down on BD
in deference to a multiplier that was never applied, and scored a BD rocket as
a head hit. `PB_Projectile` is declared in exactly one file in this tree.

A null `pbProjectile` makes every one of these behaviours false, which is what
keeps the vanilla path byte-identical. Verified loading clean against Brutal
Doom v21.14.0 and BD Platinum 3.0 as well as vanilla.

**Damage sources.** `styleMap` / `styleKills` was already a per-map histogram
of up to 256 `"<damagetype>/<inflictor class>"` keys with a kill count each,
and `TopSource()` reduced the whole thing to the single DEADLIEST row.
`CaptureSources()` now packs it into `csh_last_sources` and `DrawSources()`
draws it as bars. No new collection; the data was always there.

Two things to know before touching it:

- Rows are merged **by display name** before sorting. `bullet/pb_shotgunpuff`
  and `shotgun/pb_shotgunpuff` both tidy to `SHOTGUN`, and two rows of the
  same weapon is the same figure stated twice. `SourceName()` was extracted
  out of `TopSource()` so the chart and the DEADLIEST row cannot disagree.
- Credit comes from `srcIndex`, the last thing the **player** hit the monster
  with. A monster finished by a burn it was already carrying is credited to
  whatever last shot it, because a status tick has no player source and
  `ModifyDamage` returns early on it. That is a known limit, not a bug to
  "fix" by crediting the element - the element already has its own total.

---

## 6o. Parries

`Addons/CUSTOM/parry/` is a standalone mod: monster projectiles can be
swatted out of the air with a kick, a punch or the quick melee - there is no
parry key - and come back out aimed, faster, harder and homing. This mod
scores them.

It no longer carries the cancel system; that is §5. What still crosses the
boundary is one signal each way - `Parry_Mark` on an inflictor, read here, and
an `args[2]` request on `Cancel_Controller`, written there.

Two hooks, both matched by **name**, so neither mod is a dependency of the
other and either loads alone:

| Signal | Means | Scored as |
|---|---|---|
| `Parry_Mark` on the inflictor | the player parried this shot back | the `CSH_PARRY` shot state, worth `csh_val_parry` |
| a `Parry_Flash` actor spawning | a parry happened at all | `CSH_ScoreHandler.ParryAct`: `csh_parry_score` per projectile caught, `csh_parry_perfectbonus` for a last-instant catch, `csh_parry_chainsteps` into the chain |

Both are needed, and they are not the same event. The catch is where the
skill is and it is worth scoring even when the returned shot hits nothing;
what that shot then does to a monster is an ordinary player hit that happens
to carry the mark. Scoring only the hit would pay nothing for the parry that
saved your life, and scoring only the catch would pay nothing for aiming it.

`parryMark` is resolved once in `OnRegister` through `FindOptionalInv`, the
same runtime lookup as the GloryKills tokens - null without the parry mod,
which switches both paths off. `IsParried()` is the only place it is read.

The reason a parried projectile reaches `ModifyDamage` as a player hit at
all is that the parry assigns the missile's `target` to the player, and
`CanAttackHurt` exempts anything a player owns from the infighting settings
entirely (`p_map.cpp:1269-1273`). So the existing `source is PlayerPawn`
gate at the top of `csh_Brain.ModifyDamage` passes without a change.

PARRY sits directly under PERFECT in the callout order (`TierAt`): a shot
returned to sender is the loudest thing that can happen to it short of an
execution or a cancel. Steel blue, not another hot colour - it is the one
callout that is about the incoming shot rather than the damage dealt.

**Unplayed.** Every number above is a first guess; `csh_debug_finishers`
prints each catch as it lands.

---

## 6p. The measured attack table — the chain no longer has to learn

Added 2026-11-09. The chain learned attacks by being hit, which can never be
complete: it only knows what has already landed on you, an attack you reliably
dodge stays unknown forever, and everything is forgotten when the game closes.
It also could not name anything.

`csh_attacks.txt` is now loaded at startup by `Cancel_IntentChain.LoadTable()`,
and it feeds `Learn()` through the existing entry point — so the cancel
window, PERFECT, the windup light and DAMAGE DENIED are all untouched. The map
starts full instead of empty. Behind `csh_intent_table` (on), menu entry
"Know Attacks In Advance?".

**Where the data comes from.** `Addons/CUSTOM/intent_sim` — a build-only mod
that forces every monster in the loaded stack through every attack label its
own tables declare, against an instrumented dummy, and prints what happens.
Its README carries the full pipeline. It is **not** inside this mod's `tools/`
even though `pack.py` excludes that: `d_main.cpp:1639` loops
`FindLump("CVARINFO")` over every lump in the filesystem, so a nested
`cvarinfo.txt` would be parsed whenever this mod loads, and two archives
declaring one cvar is a hard failure.

**Why a simulation and not static parsing.** `tools/extract_intent.py`
recognises a damaging call by NAME from a hand-written list, and PB has its
own vocabulary — `PB_LostSoul`'s Missile ends in `PB_SkullAttack` — so it
resolves no attack at all for **132 of 333 real monsters** on this stack,
including Lost Soul, Pain Elemental, Sergeant and Plasma Trooper. Extending
the list still cannot reach damage (decided inside those functions) or which
branch an `A_Jump` took (chosen at runtime). It is kept as the source of
LABELS, which it knows for 334 of 417 classes even where the damage call
defeats it.

**Rows address a state as `class|label|index`, never by key.** `KeyForClass`
hashes the class-name FName index, which the engine assigns at load: the same
monster's same sprite and frame keyed `895463825` in one trace and
`-652130959` in the next. A label survives a restart, because
`FindStateByString` (`actor.zs:824`) plus `NextState` resolves it back and the
key is recomputed from the real `State`. Nothing at runtime can go the other
way — `FState` exposes sprite, frame, tics and `NextState` and nothing else
(`p_states.cpp:1136-1143`), no label and no action function — which is why the
manifest has to be generated offline.

**Receipts.** Live on PB + Oct-26 pack + GK `11-1-26`, a 12-monster table:

```
intent t350: 65 attacks known (all maps), 65 of them pre-seeded from
             71 table rows (0 unresolved, 6 inert, 0 not in this stack) | 0 hits
csh crit: PB_PlasmaTrooper hits in 1 tic for 58 (intent)
csh crit: ZombieMarine hits in 1 tic for 10 (intent)
```

65 attacks known with **0 hits** is the whole point. The 58 and 10 are the
table's own medians for those rows, so the countdown and the DAMAGE DENIED
figure are both coming from the table. The `via state` fallback still detects
the attack first and the chain takes the window over, exactly as before.

Four things the loader refuses, each counted in the readout rather than
dropped silently:

- an index beyond `TABLE_MAXINDEX` — `NextState` can CYCLE (`loop` points it
  back; DEHACKED writes `state->NextState = state`, `d_dehacked.cpp:585`), so
  an index read from a file is an unbounded walk waiting to happen
- `lead <= 0` or `> MAX_LEAD` — 0 is the tic the blow lands on, real but
  unrepresentable since `DoEffect` only counts down above 0, and an oversized
  lead would hold a cancel window open for as long as it claimed
- a class this stack does not have (`tableForeign`)
- a label or chain that has moved since generation (`tableMissed`)

**Open.** Damage is measured at skill 3, point blank, against a non-player
dummy held at full health, so low-health attack branches are never exercised
(`Commando.zc:101` picks a different attack under `target.health < 50`) and
nothing is yet spot-checked against a live player. The full 1451-row sweep is
in progress; the shipped table is still the 12-monster one.

---

## 6q. The live commit layer, and the arena

Added 2026-11-09, after a design review. Two things came out of it.

**Observation and prediction are now separate channels.** The chain PREDICTS -
it says a hit is coming before anything has happened, which is the point of a
cancel, and it can be wrong. `csh_classes/commit.txt` only ever reports what
has already left the monster, derived with no stored data at all:

| | from | published |
|---|---|---|
| projectile in flight | `WorldThingSpawned`, then `distance/Speed` per tic | `csh_commit_tics` |
| its declared damage | the missile's own `Damage` field | `csh_commit_dmg` |
| hitscan | `WorldHitscanFired` (`events.cpp:722`) | counted only - nothing is in flight |

Behind `csh_commit_watch`. It writes nothing to the world, so it is a consumer,
not a thirteenth entry on that list.

**It never rolls anything.** `GetMissileDamage` PERFORMS the roll
(`p_mobj.cpp:3274-3305`) - free for a literal, but a VMCall into the damage
function otherwise, which consumes the playsim RNG. Reading a number must not
change the game, so where the number is not already in a field this reports 0
and the table supplies it. Surveyed over the 62 measured damaging projectile
classes: **30 declare a literal** (free and exact), **6 use DamageFunction**
(rolled at impact, unreadable ahead), and 24 carry none of their own because
the damage is passed into the firing call.

**The cosmetic filter is measured, not a name list.** `csh_projectiles.txt`
holds the classes actually seen to deal damage. `Damage > 0` does not separate
them - `ArachnoArtyPlasmaBall` declares `Damage 0` and hurts from its Death
state. Measured live: **155 shots watched against 706 cosmetic ignored**, which
is the 3-of-4 ratio the trace showed.

**Addressing is now sprite-first.** A table row's `index` is a POSITION, so an
inserted state shifts every row after it. Where a row carries a sprite name the
loader SEARCHES the label's chain for the state drawing it - which is exactly
what `KeyForClass` hashes, so it cannot be shifted. Measured on a 1001-row
table: **683 rows by sprite, 318 by position** (those being invisible dispatch
frames with no art to match). `index` stays in the file as the fallback, so no
field moved and no reader broke.

**The harness has its own arena.** `Addons/CUSTOM/intent_sim/maps/SIMARENA.wad`,
generated by `make_arena.py` - one empty sector, 8192 x 8192, ceiling 1024.
Stock maps have no open square big enough for the biggest monsters, and
`TestMobjLocation` checks headroom as well as floor: `PB_Juggernaut`,
`PB_Demolisher` and `PB_Mastermind` are radius 96 by height 100 and
`D3Maledict` stands 120 tall. Widening the search to 2944 units did not help on
MAP01 or MAP07, because searching wide only works if there is somewhere to
find. UDMF needs no node builder - GZDoom builds the nodes - so the map is 972
bytes of generated text. Linedefs must wind CLOCKWISE or the front sides face
outward and the player loads into the void.

**Two lifecycle traps worth not rediscovering:**

- Nothing touching sprites or textures can run at `OnRegister` - sprite data is
  not set up, so `ValidateSpriteFrame()` fails for every state and
  `CSH_TallyArt.FromState` returns `""`. Measured: the drift check had 352 rows
  to verify and reported 352 unnameable, so it could never fire, and nothing
  else about the load was affected, which is why it went unnoticed. The table
  load now runs at `WorldLoaded`, with a lazy call in `Lead()`.
- A debug-gated print cannot speak at `OnRegister` either: command-line
  `+cvar value` has not been applied yet.

**Gate:** `tools/audit_attack_table.py` - schema, bounds, duplicate addresses,
key-level identity collisions, coverage against the manifest. Exits 1. It
caught 6 lead-0 rows in the shipped table on its first run.

---

## 6r. The comic word - a fight-card word behind a punched monster

A fist landing hangs one big 1966-Batman onomatopoeia in the world BEHIND the
monster it hit, so the monster stands in front of the word and the word shows
above and to the sides. `csh_classes/comic.txt`, art and word table from
`tools/make_comic.py`.

### Identifying a punch, and why both obvious tests are wrong

`CSH_ScoreHandler.PunchByName` is an explicit allow-list of seven class names,
memoised like `StyleMoveFlags`. Measured against the four pk3s actually loaded,
not reasoned about:

| Allow-listed | From | Fired by PB_Fists |
|---|---|---|
| `MeleeStrike1` | `MELEE.dec:1651`, DamageType `Melee` | 19x |
| `MeleeStrike2Smash` | `:1686`, `Extremepunches` | 7x |
| `MeleeStrikeSuperHook` | `:1694`, `ExtremePunches` | 5x |
| `MeleeStrike2`, `MeleeStrike1Smash` | `:1671`, `:1678` | declared, unfired |
| `BloodPunchPuff`, `BPImpactPuff` | GK `BloodPunch.txt:5`, `:31` | charged fist |

**Not the damage type.** `Melee` is every melee-ish thing in the stack, and
`ExtremePunches` is carried by four KICK classes - `SuperKickAttack`
(`MELEE.dec:1570`), `SuperAirKickAttack`, `DropKickAttack`,
`SuperDropKickAttack` - as well as by **646** monster `Death.`/`Pain.` states
across PB (345), the monster pack (207+26) and GK (68).

**Not a substring of the class name.** `MeleeStrikeSuperRound` (`:1822`) is a
roundhouse KICK: it subclasses `SuperKickAttack` and plays
`player/cyborg/kick`. `"meleestrike"` would swallow it.

`MeleeStrike*` exists only in PB's own `MELEE.dec` - scanned, zero hits in the
monster pack, the GK patch or GK itself - so the list is complete and stable on
this stack.

**Adjacent, still open:** the comment at `core.txt:467` claims one `'Kick'` test
covers every kick variant. It does not. `KickAttackLow` is `LowKick`, the
stomps are `Trample`/`HeavyTrample`, and the berserk / air-super / drop kicks
are `ExtremePunches`, so `CSH_KICK` fires for 3 of 11 kick classes. Same fix:
identify melee by inflictor class name.

### Why it is a world sprite, and what that costs

Behind is the requirement, and a HUD draw cannot be behind anything - the 2D
layer is composited over the finished scene, so a monster can only ever be
UNDER a screen-space graphic.

The first build was a HUD draw: a ray burst whose core was punched transparent,
so the monster showed through a hole and stood against the colour. It worked
and was photographed working. It was replaced, because a hole is not the same
as being in front, and then the burst was cut outright - a ring around every
punched monster read as a targeting reticle rather than a comic panel.

**The cost of being in the world is that the world clips you.** Three traces
measure the space before the word is spawned, and the word shrinks into it.

**The width is measured as a DISC, not as a left/right pair, and that is the
whole fix.** The word is a camera-facing billboard: pinned in the world,
swinging to face the viewer. Two traces along the view-perpendicular describe
only the instant it spawned - and during the second it is alive the player
turns, so its ends sweep through whatever is around it. The first version fit
perfectly at spawn and then slid into a wall as the player strafed, which is
what "it clips through walls" actually was. Eight traces at 45 degrees, take
the narrowest: that is the radius it can rotate inside without entering
geometry.

The other two traces matter less than they look:

- The BACK trace almost never fires. A monster's own radius already holds its
  centre further from the wall than `csh_comic_depth` (20), so the word's
  anchor is in open space without help. It is kept for the small-radius case.
- The HEADROOM clamp was inert as first written: it asked for the full canvas
  half-height, 141 units for a Mancubus word whose INK is 34, so in any room
  shorter than 141 the guard failed and nothing moved. `make_comic.py` centres
  a band at most 96px tall in a 200px square, so the ink reaches 0.24 of the
  canvas either side of centre - that is the number to measure with.

`csh_comic_minsize` (0.65) floors the shrink. Following the traces all the way
down measured a Mancubus word at 40% of size in ordinary MAP01 geometry, and a
word that small is its own kind of broken. Below the floor the ENDS are allowed
into the wall, which is the least damaging place to lose a word: the middle,
the part you read, is still over open space.

`VisualThinker`, not an Actor. It takes a raw `TextureID`, so the word is
addressed as `"Graphics/comic/<x>.png"` and never becomes a sprite lump with an
8-character name to collide - 48 files in this mod already shorten to a name
something else shortens to. It is also a bare Thinker: no blockmap, no state
machine, no inventory.

Each word PNG carries a **grAb chunk centring its origin**. A sprite with no
offsets hangs down and to one side of its position (`hw_sprites.cpp:1700-1710`);
centring it in engine would mean fighting `VisualThinker.Offset` and the
billboard matrix. Offsets in the art are the Doom-native way to say "centred on
its actor", written by `save_centered` in the generator.

`Scale` is a straight multiplier on the texture's size in map units
(`hw_sprites.cpp:1683`), so `csh_comic_size` is a multiple of the victim's
height, divided by the canvas. `SPF_ROLL` is required or `Roll` is ignored;
fullbright needs **both** `SPF_FULLBRIGHT` and `LightLevel = 255`, because the
flag is the particle path's and `AdjustVisualThinker` reads the field.

`LineTrace`'s `offsetforward`/`offsetside` are measured along the TRACE angle,
not the actor's (`p_map.cpp:5095`) - `TRF_ABSOFFSET` is what makes them the
world delta this needs. `offsetz` stays relative to the actor either way.

### The stings, and why they needed conditioning

Three recordings the player supplied - the only non-generated audio in the 1.3
set. As delivered nobody could hear them, and the cause was measured:

| | length | peak | RMS |
|---|---|---|---|
| `batman-sting-1.mp3` | 1.19s | 0.981 | **-21.3 dBFS** |
| `batman-sting-2.mp3` | 1.10s | 0.924 | **-21.1 dBFS** |
| `batman-sting-3.mp3` | 0.78s | 0.962 | **-20.2 dBFS** |
| `arcade_kick.wav` (generated) | 0.20s | 0.720 | **-13.8 dBFS** |

Same peak, 7 dB less RMS - a transient at full scale over a body 20 dB down.
Peak normalisation is the wrong measure for a brass stab. They also carried
45-85 ms of leading silence, landing the sting two or three tics after the
punch.

`tools/make_stings.py` trims, drives to the generated set's RMS, soft-limits
with `tanh` (straight gain cannot work - any gain that lifts the body clips the
stab) and peak-normalises, reaching -14.8 to -15.1 dBFS. The mp3s live in
`tools/stings-src/`, which `pack.py` prunes; only the conditioned WAVs ship.
WAV also drops a codec dependency - the port ships `sndfile.dll` and no
`mpg123.dll`.

**The sting is raised by `CSH_Comic.Card`, not by `AnnounceSound`.** There is
no `CSH_PUNCH` row in `GetSting` any more. On the generic path a punch the
throttle refused still made a noise with no word behind it; now the two are
raised together or not at all. It plays with **ATTN_NONE** - it is a title
card, not a thing in the room, so every reason it might be quiet from 3D
falloff goes away - on **its own channel (114)**, so the shot stings on 102
cannot cut it, with its own volume `csh_comic_vol` on top of `csh_sting_vol`,
because this is the only sting that fires at the same instant as PB's punch
audio and a sound-replacement pack.

**No `$random` alias.** SNDINFO's `$random` is uniform and so repeats about a
third of the time with three sounds, and the same stab twice running reads as
the sound being stuck. `CSH_ScoreHandler.NextSting` offsets into the sounds it
did NOT just play - one draw, uniform over the n-1 allowed, no loop that can
spin. `comicSting` is ONE-BASED so 0 means "nothing yet". It tracks WHICH of
the three, not which weight: the weights are audibly different anyway, and
tracking them apart would let the same recording play twice across a weight
change, which does read as a repeat.

### Pinned to the monster, not to the spot

A punch THROWS its target - PB's fists apply thrust - so a word left at the
position the punch happened gets left behind and the monster sails out through
it. `CSH_ComicWord` follows the victim for its whole life.

**Followed by VELOCITY, never by writing `Pos`.** `VisualThinker.Tick` does
`Prev = Pos; Pos += Vel` (`p_effect.cpp:1127-1133`), so a direct write to `Pos`
leaves `Prev` equal to the NEW position and the thing stops interpolating - it
steps once per tic instead of gliding, which against a free framerate is a
visible stutter. Handing it a velocity gets the engine's interpolation and its
line-portal handling for free.

**The offset is a distance and a height, with the DIRECTION recomputed from the
viewer each tic**, not a fixed world vector. That is what keeps the word behind
the monster rather than merely near it: a rigid offset swings out to the
monster's side and then in front of it as the player circles. Recomputed, the
word holds the same screen position relative to the monster wherever the player
goes.

The back-trace is re-run each tic (one trace) because the monster is being
knocked into whatever is behind it. The lateral disc fit is NOT re-run - the
size stays as measured at spawn, since resizing mid-flight reads as pulsing.

Measured: **gap mean 20.0, worst 20.0, against a configured depth of 20**,
while the monster flew at up to 18 units per tic. No lag, because the velocity
closes the whole gap each tic. Means of 16.6-17.1 in some samples are the
back-trace pulling the word clear of geometry, which is the fit working.

**Probe trap, cost two wrong readings.** The first measurement reported a
625-unit gap, which was the tic the probe itself teleported a runaway monster
back - the word cannot follow a jump no punch caused. The second reported
380-540, which was the iterator measuring EVERY live word against one monster:
the probe's punches wake the map and the player hits other monsters too. Filter
on `w.victim == dummy` and exclude the teleport tic. The first version of the
test also reported a perfect gap while `monster speed up to 0.0` - a pin test
with nothing moving proves only that the word is rigid.

### Varying the sting

Three recordings became six sounds in two WEIGHTS, and which weight plays is
decided by the punch rather than by chance - variation that means something
beats variation that is only noise.

- **light** - the stab trimmed to 0.34 s, so it is gone before the next jab
  lands. Thrown by `MeleeStrike1` / `MeleeStrike2`.
- **heavy** - the whole decay with a synthesised low thud under the front,
  built from `make_sounds.py`'s own `sweep`/`env` rather than a second copy of
  them. Thrown by the berserk fists (`*Smash`, `MeleeStrikeSuperHook`) and the
  GloryKills charged fist. `CSH_Comic.HeavyPunch` reads the inflictor's class
  name, because `ExtremePunches` cannot answer it - four kick classes carry it.

On top of that, **the pitch is jittered** +/- `csh_comic_pitch` (0.06) on every
play, and a heavy punch is pitched a further 0.94x - weight reads as pitch.
`A_StartSound`'s pitch is a straight multiplier when above zero
(`s_sound.cpp:570`). Past about 0.15 a brass stab stops sounding like the same
instrument and starts sounding like a tape slowing down.

Measured, on the real stack: **36 plays, 0 immediate repeats**, weights
following the punch exactly (20 light / 16 heavy against a probe alternating
`MeleeStrike1` and `MeleeStrikeSuperHook`), all six files used.

**The pitch argument is honoured, not swallowed.** Proved by resampling rather
than by reading the source: the same 0.63 s sound at pitch 0.70 and 1.30 is
0.90 s and 0.48 s, so at 24 tics only the slow one may still run -
`slow=1 (want 1) fast=0 (want 0)`.

The two weights are also proved to be genuinely different files, not the same
one twice: at +18 tics `heavy=1 light=0`.

**How to tell a sting is really playing.** `IsActorPlayingSound` a few tics
after starting it proves a channel was allocated - a zero-length or failed
decode passes that too, and an early version of this check was reported as
proof when it was not. Ask at **+20 tics** instead and compare against a short
control: the conditioned stings are 0.63-0.70 s (22-24 tics) and must still be
running, while `csh/kick` at 0.20 s (7 tics) must have finished. Measured:
`punch=1 (want 1) kick=0 (want 0)`.

### The word set

All 84 of the 1966 series' own fight-card words, in `WORDS` in
`tools/make_comic.py`, drawn uniformly - one word per punch. Spelled as the
cards spell them, which is why `OW-ETH` and `ZAP-ETH` carry no exclamation
mark.

The colour follows the SOUND rather than the word's place in the list: metal
hits are silver and grey, wet ones blue and aqua, the electric Z words cyan and
violet, a cry of pain is warm. Named fills out of `PALETTE`, not triples at
each word - there are 84 words and 27 colours, and inline RGB hides which ones
are actually the same colour.

The hyphen becomes an underscore in the filename slug rather than being
dropped. `Z-ZWAP!` and `ZZWAP!` are two different cards, and dropping it
collapses both onto `zzwap` - one PNG overwriting the other and two switch
cases pointing at it. `main()` fails on a duplicate slug; the underscore is
what makes it pass.

There WAS a phrase layer here: a sustained beating sometimes spelled something
out one word per punch (OH / HI / MARK), eight of them, with per-player
sequence state on `CSH_ScoreHandler` and three cvars. Removed 2026-11-15 on
request. With 84 words the thing it was for - a run of punches not reading as
unrelated noise - is carried by the vocabulary itself, and the layer cost a
`PhraseArt` switch packed `p * 16 + i`, a 105-tic abandon window, and an opener
that consumed a punch to say nothing.

### One punch is not one damage event

Measured over `PB_Fists`' state block: a jab throws one `MeleeStrike1`, a hook
three (0, -25, +25 degrees), an uppercut four, all into the same monster in the
same tic. `csh_ComicGuard` (12 tics, `csh_comic_guard`) collapses them. It is
NOT `csh_burst_window`, which collapses a shot's pellets and is shorter.

`CSH_Comic.Card` returns void on purpose. An earlier shape returned whether a
word went up so the caller could fall back to the ordinary popup - and because
the guard outlives the burst window, a second punch inside it would have been
refused a word and handed a `PUNCH!` text popup instead, the feature failing
open into the clutter it exists to prevent. The punch is announced by the word
or not at all.

### Where it sits in the tier order

`CSH_PUNCH` is at tier 10, directly above `CSH_KICK`, so it outranks everything
a punch routinely lands alongside (`POINT BLANK` on every one, often
`CRITICAL`/`HEADSHOT`) and stands aside for the six rarer states. The word is
raised only when the punch is the loudest state, which is what lets a backstab
or glory kill delivered with a fist keep its own announcement.

### Receipts

- `-norun` against the real four-pack stack: exit 57, 1 `Script error` (PB's
  own `"translation" line 1`). Packed build in the full stack: 9 errors and 5
  warnings, the documented baseline.
- In-engine on that stack: `csh memo selfcheck: ... punch 7 yes / 5 no x2 |
  all agree` - all seven fist names admitted, all five traps refused, twice
  each so the memo's second answer is covered too.
- The sting fires on a REAL punch, not just when called directly: the probe
  spawns a `MeleeStrike1`, calls `DamageMobj` with it and checks
  `IsActorPlayingSound(102)` five tics later. 6 of 6.
- The fit was photographed working - `BOFF!` whole, in a corridor, with the
  victim's legs in front of it - and the readout shows it engaging
  (`width 80/123 fit`).
- **Not verified:** a real fists combo (needs a keyboard - the harness cannot
  inject input), and the GK blood-punch path.

**Harness trap, cost one false conclusion.** `comic_run.ps1` passed `-nosound`,
and with the sound system off `IsActorPlayingSound` returns false for
EVERYTHING. A run read "the new stings do not load" while a known-good
generated WAV was reading 0 in the same line. It now runs with sound enabled
and `snd_mastervolume 0` instead.

### Checking it without landing a punch

`netevent csh_comic_test` (Diagnostics -> Raise A Comic Word, alias
`csh_comictest`) puts a word behind the monster you are looking at.
`csh_debug_comic` prints every punch the allow-list admitted and every one the
guard swallowed.

---

## 6s. The threat panel - what is in the air, and how long you have

Three rows at the top of the screen naming the damaging projectiles closing on
you, soonest first, over one bar for how many monsters are aimed at you.
`csh_classes/threat.txt`, registered in `mapinfo.txt`.

### Three rows is a measurement, not a budget

MAP01, 100 monsters spawned from 25 classes sampled across the stack's 428
countkill classes, all force-aggroed, 133 alive, 700 tics sampled:

| | mean | p50 | p90 | p99 | peak |
|---|---|---|---|---|---|
| monsters aimed at you | 16.9 | 16 | 22 | 26 | 26 |
| damaging projectiles closing | 1.2 | 0 | 4 | 11 | 13 |
| **distinct attack names in the air** | **0.5** | **0** | **2** | **3** | **3** |

Never more than three, and none at all for 60% of tics. A panel built for
twenty rows would be empty most of the time and never more than a sixth full.

**Why it looks like twenty.** Counting everything flagged `+MISSILE` and moving
toward the player gives **105 distinct classes and a mean of 26.6 in flight** -
the top entry being `RocketSmokeTrail52`. Smoke trails, tracer effects and gore
all carry `+MISSILE`. Gated to the classes measured to deal damage, the same
fight has at most three. The screen really does have twenty things flying at
you; three of them can hurt you.

### Why it tracks projectiles, not attacks

Over the 1463 rows of `parry/csh_attacks.txt`, bucketed by what the player
actually takes:

| tier | rows | names | damage share | median lead |
|---|---|---|---|---|
| chip <15 | 354 | 22 | **2%** | 7 tics |
| hurts 15-49 | 620 | 57 | 12% | 5 |
| serious 50-99 | 194 | 36 | 10% | 7 |
| **LETHAL 100+** | 295 | 50 | **77%** | **3** |

**77% of all damage comes from attacks that give three tics of warning.**
Nothing can be warned about in 0.09 s, so an attack-event panel is impossible.
A projectile already in flight is trackable for its whole travel, which is long
enough to act on - so the panel reports objects, not events.

### The actionability floor

`csh_threat_minlead` (7 tics). Measured live: without it the soonest row was
almost always a `RIFLE BULLET` at **0.05-0.09 s**, because bullets travel 60
units a tic and the thing firing one is 220 units away. A countdown that has
expired before it can be read is the weather with a number on it. With the
floor the rows run 0.21-1.28 s and name things like `COMET` and `FIRE SHOT`.

It declines to NAME the shot, it does not hide it: one fired across a room is
listed for its whole approach and counts down through the floor; one fired
point blank never gets a row, which is correct.

### Two things that are NOT in this design

Both were designed and discarded on measurement, so do not re-add them:

- **Category bars (gunfire / melee / projectile).** Built to collapse a
  firehose that does not exist. There is nothing to aggregate at three rows.
  The split was also wrong: ten classes in the attack table carry "tracer" or
  "bullet" in the name without being PB bullets, and their median damage is
  **144** against PB's own **15** - they look like chaff and hit like artillery.
  `PB_EnemyProjectileDef` has exactly 12 subclasses and does declare the real
  boundary, but it misses the monster pack's own lineage entirely.
- **Aggregation by attack name with overflow.** Same reason. The vocabulary is
  107 names across 1463 rows, but only 7 distinct damaging projectile classes
  appeared across an entire 700-tic run.

### Dependencies and fallback

`csh_projectiles.txt` - the parry mod's 86 measured damaging classes - is read
**by lump name**, so this mod does not depend on it. Without it the fallback is
"something fired it and that something was a monster", which keeps loose gore
out but not trails. Deliberately not a name test: the class names lie.

Display names are de-camel-cased from the class (`PB_RifleBullet` ->
`RIFLE BULLET`) rather than read from the attack table's `move` column - 1463
lines to parse for a handful of names a session, and that file is the other
mod's.

### Two ZScript traps hit building this

- A local named `out` is a reserved word, and the error lands on the NEXT
  statement as `Unexpected 'out'`.
- A method `Damaging()` collides with a field `damaging` - ZScript identifiers
  are case-insensitive - and reports `Attempt to redefine`. Renamed
  `IsDamaging`.

### Receipts

- `-norun` clean, full gate green.
- Live on the crowd fixture: 86 damaging classes loaded, 70 populated samples,
  rows naming `COMET`, `FIRE SHOT`, `MONSTER MINIGUN TRACER`, minimum lead
  shown exactly 0.20 s against a 0.2 s floor, 0 VM aborts.
- **Not verified:** how it looks on screen in a real fight - the layout has not
  been photographed, only its data proved. Melee attackers are not in the row
  count, only inside the aimed-at-you figure.

---

## 7. Asset pipeline

All art and audio is **generated**, not hand-authored. `tools/` is source-side
only and excluded from the pk3. Never edit the PNGs or WAVs — edit the script
and rerun.

| Script | Output | Needs |
|---|---|---|
| `make_callouts.py` | 34 callout graphics | Pillow, `C:/Windows/Fonts/impact.ttf` |
| `make_font.py` | `CSHARCADE` — 45 glyphs + `fontdefs.txt` | Pillow, Impact |
| `make_icons.py` | 10 element icons + the results-grid OTHERS skull | Pillow + `fontawesomefree` |
| `make_sounds.py` | 21 WAVs | stdlib only |
| `make_comic.py` | 84 comic words, centre-offset via grAb, + `csh_classes/comic_words.txt` | Pillow, Impact; imports `make_callouts.render` so the two sets share one face |
| `make_stings.py` | 3 conditioned comic stings + `csh_classes/comic_stings.txt` | `miniaudio` (at `E:/tmp/pylibs`) |

**One exception, and it is deliberate:** the comic stings are recordings the
player supplied, not synthesis - a square-wave hit is not a brass stab, which
is the whole reason they exist. They are still generated output in the sense
that matters: the mp3 sources live in `tools/stings-src/` and
`tools/make_stings.py` conditions them into `sounds/comic/*.wav`. Edit the
script, never the WAVs.

Pillow and Font Awesome live at `E:/tmp/pylibs` — **a temp directory that may be
cleared.** Reinstall with:
`pip install --target E:/tmp/pylibs Pillow fontawesomefree`
Run scripts with `PYTHONPATH=E:/tmp/pylibs`.

Style spec was reverse-engineered by measuring the two original graphics:
200×200 canvas, content band ~190×38 at y=100, pure black outline ≈1.6× the
fill's pixel count, fills sampled exactly (`(34,255,4)` green, `(255,4,4)` red).

Font Awesome Free is **CC BY 4.0 / SIL OFL 1.1** — attribution is in
`credits.txt` and must stay if icons ship.

Font glyphs are deliberately **solid white with no baked outline**: the black
ring is applied at draw time so GZDoom's colour translation cannot tint it to
dark brown.

---

## 8. Known-open items

- **Powerup keybind — diagnosed.** The earlier guess (a stale `bulletdodge`
  alias on `V`, and that `defaultbind` cannot apply to an existing config) was
  wrong on both counts. `defaultbind` *does* get its chance: KEYCONF runs at
  `d_main.cpp:3421`, after `DoKeySetup` at `3300`. It refuses only when the key
  is taken or the command is already bound elsewhere (`c_bind.cpp:535-545`),
  and keysection binds from every loaded mod share one global table. In the
  live config `V` is `wave1`, so that default landed on an occupied key and was
  silently refused. A refused defaultbind prints nothing, so an unbound action
  always means the key was taken.

  **The `B` half of that diagnosis does not hold up.** Re-checked against the
  config: `b` is bound to nothing, and `bullettime` appears nowhere - its
  keysection is present but empty. Counting free keys also needs scoping to the
  table `DefaultBind` actually checks: Doom's main bindings plus every mod
  keysection, which share one table. `Doom.AutomapBindings`,
  `Doom.DoubleBindings` and the `Heretic.*` sections are separate tables, and
  counting them made `C` and `T` look taken when they are free. In the right
  table 92 keys are bound and `B`, `C`, `T`, `U`, `Z` are free, so the current
  defaults (`Z`, `C`, `T`) will bind - and so will BTX's own `b`, which §6c
  depends on.
- **Difficulty is in par now** (§6h), which moves a 16k run up one or two
  rungs on the harder skills but does not fix the item below it.
- **The grade is rebuilt** (§6k): performance not completion, F at the floor,
  a reference-chain par instead of a flawless one, and the top ranks gated on
  clearing. Replaces the item that used to be here.
  **CALIBRATED 2026-11-10.** The rebuild fixed the ladder's STRUCTURE - F
  exists below D, and completion cancels out of `Performance` so D means
  "played badly" rather than "did not finish" - but left the calibration
  alone, and the calibration is one number: `csh_rank_refchain`, the reference
  chain every rung is a ratio against.

  At 15 that bar was a mean multiplier of x2.47, which demanded a **twelve**
  kill average chain for a B and graded anything under eight a D. A player
  fighting in ordinary rooms rather than one long slaughter sat at the bottom
  permanently - which is what the old note was describing, correctly, without
  knowing where it came from.

  Now 10: breaking every two kills is still F and every three still D, while a
  4-to-8-kill chain reaches C and 9+ reaches B. The cvar carries the full
  table and the rejected alternatives; `E:/tmp/grade_cal.py` regenerates it.
  Archived, so an existing config keeps 15. Still unplaytested - this is the
  arithmetic of the bar, not a judgement about how a real map plays.
- **Slow motion was too brief, and it was arithmetic, not perception.** The
  duration was capped by the fuel gain, not by the duration slider, so every
  slowdown ran 1.2s against a slider that said 2.5s (§6c). Decoupled: a
  trigger costs flat fuel and runs the full duration, measured at 1.2s -> 3.1s
  under the user's own archived cvars. The tint and pitched sting stay, but
  they are no longer carrying the effect on their own, and the slowdown now
  outlasts the stagger so the cancelled monster thaws inside it. Unverified in
  play.
- **A cancel now marks its target** (§6d): measured brackets plus a pulsing
  light for the length of the stagger. This was the other half of the same
  complaint - the callout scatters away from the crosshair and the stagger
  freezes the monster, so nothing pointed at what you had just cancelled.
  Unverified in play.
- **The stun freeze is still a design question.** Brackets and a light say
  *which* monster; they do not make the monster move. If the moment still does
  not read, the honest fix is to stop freezing the cancelled monster during a
  slowdown and let it move slowly instead - a change to the cancel mechanic,
  not to the slowdown.
- **Progress saving was losing whole sessions and is newly fixed.** It ran only
  at `WorldUnloaded`, so quitting out of a map discarded the run's lifetime
  total and its entire summary; two confirmed sessions were lost that way. It
  now also runs at `OnUnregister` and on the `csh_record_autosave` throttle,
  copying War Trophies (`WT_Data.zsc:218-252`). `SaveProgress` **adds** rather
  than sets, so it banks what it has already contributed and adds only the
  difference - without that, every extra call would inflate the lifetime score.
  One case it does not cover: `bankedScore` is serialised with the handler, so
  loading a mid-map save and replaying re-adds the overlap, because the save
  restores the old banked figure while the cvar keeps the later total. Inherent
  to a lifetime counter that is written during play; noted, not fixed.
  Unverified.
- **The results screen is one screen, in the arcade font, before the engine's
  tally, with the kills drawn as enemy sprites** (§6e). Three placements to
  get there. Unverified in play - the layout arithmetic is measured across
  nine resolutions and the sprite round-trip is checked against DOOM2.WAD, but
  nobody has looked at it.
- **A perfect cancel now triggers Bullet Time X rather than standing down**
  (§6c), by sending the key event BTX already listens for and pressing it
  again when the window is up. Unverified in play, but the handoff is
  simulated against BTX's own logic and every load order compiles clean.
  The one external dependency is BTX's key being bound.
- **Style scoring is in** (§6f): variety of damage source per chain, three
  named melee moves, and taunt / dash / slow-motion kills. Unverified in play.
  Run `csh_debug_style` on a real PB map first - the fingerprints are the one
  thing that cannot be checked without it.
- **Transforming into a monster at a chain tier: investigated, declined.**
  Not worth re-deriving, so the findings:

  - **Project Brutality cannot do it.** One `PlayerClasses` line in the whole
    mod (`zmapinfo.txt:109`, `PB_PlayerPrawn`, with `NoRandomPlayerClass`),
    three `PlayerPawn` subclasses (base, marine, voodoo doll), and **zero**
    references to `MorphPlayer`, `MorphProjectile`, `MorphedMonster` or
    `A_Morph`. Scanning 77 archives under `Addons/GAMEPLAY` found only marine
    variants and a third-person fatality player. The monster-named classes in
    PB that look promising are gore corpses inheriting `CurbstompedMarine`.
  - **The engine constrains it.** `MorphPlayer` takes a
    `class<PlayerPawn>`, so the target must be an authored playable
    character, not a monster actor. And monsters have no first-person art,
    so a morph reads as "my gun vanished" unless third person is forced.
  - **God Complex does have it** (`Mods/God Complex/`):
    `Demon_LegendaryRevenantUV`, `Demon_HellFireCyberdemonUV`,
    `Demon_SaiyanMorph` as `PlayerPawn` subclasses, 225 morph references in
    `9. GodComplex-GZ_1.2.0.4.pk3`. It would have hooked cleanly through the
    existing `FindOptionalActor` pattern - no compile-time dependency, no
    assets copied.

  **Declined because it would tie a reward to one niche mod stack.** The
  reward only ever functions in a God Complex session, which is the wrong
  shape for a catalogue entry. Revisit only if a monster-player mod becomes
  common enough that the reward is not dead weight for most players.
- `Addons/CUSTOM/Axel_Arcade_Doom_1.3.pk3` is a stray archive with a nested
  top-level folder (so GZDoom would not load it correctly). Not ours.
- **The MAP destination's 3D view was unreachable, and its marks were two
  pixels.** Reported from play as "there's no way to make it 3D, only panning
  works" and "the little dots are unclear". Both were measured rather than
  guessed, and neither was a broken mechanism:
  - The toggle worked. `TypedChar('v')` returned true and flipped the view,
    and a sweep of the whole window for a point where a click flips it found
    one - a box **64 x 16 pixels in a 2032 x 1113 window**, drawn at 35%
    alpha in the bottom-right corner. The controls line beside it named the
    pan, the zoom and the fit and **never named the view**, so the screen
    stated a complete-looking set of controls that omitted the only one
    nobody could find. It is a labelled button now (`V 3D` / `V FLAT`), the
    controls line leads with the key in both views and in the short form, and
    `csh_map_3d` ships **true** - the flat view is the one the engine's own
    automap already gives you.
  - The marks were `max(2.0, 3.0 * u)` squares - two pixels at 1600x900 -
    and the same square for a monster, a pickup and a key, so colour was the
    only channel. A key draws in its OWN colour (`Key.GetMapColorForKey`),
    which can be the monsters' amber, so colour could never have been enough.
    They are shapes now: triangle alive, square pickup, cross key, on the
    panel's own ground so the wireframe does not run through them, and the
    3D view puts the same glyph on the head of each stalk. `Mark()` is one
    copy and the legend chips call it, so a chip cannot come to mean
    something the map does not draw. Size is `csh_map_markscale`.
  - `CSH_MapOverlay` seeded `csh_map_overlay_view` on a rising edge whose
    flag was only ever written on the drawing path, so `wasOpen` went true at
    the first automap of a session and never came back: the setting was read
    **once per launch**. The edge is taken before the early returns now.
    Source-verified; the live automap path is not captured by the harness
    (`togglemap` is dropped at startup - it needs `gameaction == ga_nothing`,
    `am_map.cpp:260-266`), though the overlay draws through the same
    `DrawBody`/`DrawStrip` the captures exercise.

  Captures at `E:/tmp/mapframes_*`, probe at `E:/tmp/map_shot`. Unverified in
  play.
- **The MAP screen gave the map a third of its own window.** Reported as
  "we want more real-estate". Measured at 2032x1113: the caption cost 166
  pixels in three rows, the panel was capped at 1.6x its own height and
  centred - 1040 of an available 1767 - and the floor was a hardcoded
  `H - 150 * u` that both overran `REG_CONTENT`'s bottom by 20 pixels AND
  left 50 unused above the footer. Panel 1040x650 -> **1767x810**.
  - The caption is one row: name, the percentage in gold, secrets, misses.
  - The width cap is gone. Its argument - a Doom level is about as wide as it
    is tall, so a wide box leaves the level in a stripe - was protecting the
    wrong thing: the 2D fit is `min(vw/spanX, vh/spanY)` and already centres a
    tall level, while a level WIDER than it is tall was being shrunk to fit a
    box that had room. A tall level does now sit in a stripe; that is the
    trade, and it zooms.
  - The floor is `REG_FOOTER`'s own top, from the layout. A constant of our
    own is the duplicated geometry PDA_Layout exists to stop, and it had
    already drifted. **Six other tabs still carry `H - 150 * u`.**
  - **`FOV3D` is now the VERTICAL angle, and that is load-bearing.** `focal`
    scales with whatever dimension it is taken from, so a horizontal FOV tied
    the projection's scale to the panel's WIDTH: widening 1007 -> 1725 would
    have scaled the level 1.71x inside a box that grew 1.25x and burst it out
    of the frame. 46.4 degrees is the vertical angle the old 70-degree
    horizontal one subtended at the panel ORBIT_FIT was tuned against, so the
    framing is preserved exactly and the level now grows with the height. The
    old framing was also **cropping the level sideways** - measured, the
    geometry touched both panel edges before and does not now.
- **The view picker and an orbit dial, in the map's bottom-left.** The picker
  started on the chip row and that row is one line of small text tall, so the
  control came out 19 pixels square - smaller than the text button it
  replaced. Both controls live in the panel now, which has the room.
  - Two cells, a plan and a wireframe cube, the one you are in lit. A cell
    PICKS its view rather than toggling. Measured by two sweeps, one from each
    state: flat cell x 252..288, 3D cell x 292..324, both y 844..876 - 72 x 32
    against the original 64 x 16 at 35% alpha.
    The cube replaced a first attempt that drew the map's OWN model, a rhombus
    floor with walls off it; a capture showed it as a bowtie at 17 pixels.
  - The dial is the orbit as a diagram: the ANGLE round the ring is where you
    are looking, the DISTANCE from the middle is the tilt - centre is straight
    down, rim is the horizon. Drag or click it; it is also a readout, since
    both values come off the camera every frame.
    **The inverse is exact, measured**: three pokes at different radii and
    bearings each solve back to the same centre to within 0.1 px
    (376.2/376.1/376.2, 859.9/859.8/859.9), and a poke 54.9 px out was
    correctly ignored by a dial that reaches 47.2. `E:/tmp/map_shot` act 5
    pokes it and the mod's own `csh_map_debug` VIEW line answers, because yaw
    and pitch are private.
- **The chassis rules were drawn across the map, and the chips did not read as
  switches.** Both reported from play off a capture.
  - `PDA_Chrome` placed its two rules at fixed insets - 250 and 190 design
    units - **figures from the layout where the tab strip was HORIZONTAL and
    sat on the top one.** With a vertical rail neither marks anything, and
    the first destination big enough to reach them got both drawn through it:
    measured at 2032x1113, the map's panel ran 138..960 and the rules fell at
    258 and 947. The old caption block happened to end at 266, which is why
    the top rule had looked like a deliberate underline for two years.
    The chassis is **told** its band now. `PDA_Layout` resolves `bandTop` /
    `bandBot` and insets `REG_CONTENT` from them by `bandGap`, so a rule means
    "content is between these" on every destination; `HEADER_H` and
    `FOOTER_H` are gone. All three callers pass their own band
    (`page`, `picker`, `CSH_MapOverlay`). **This is a framework change**: the
    other consumer, `Addons/CUSTOM/FuckableMonsters`, compiles clean against
    it and touches neither class.
  - `FOOT_BAND` 170 -> **124**. The footer's box ends 100 design units from
    the bottom, so 170 reserved seventy units of nothing - 175 pixels of band
    holding one 38-pixel button, which is the "huge footer area" from the
    same report. The bottom rule sits on this edge, so it was also what
    pushed the rule up into the map.
  - The layer chips were a coloured dash and a word, dimmed when off. Dimming
    is how this device says *unavailable* everywhere else, so a dash beside a
    word reads as a legend entry, not a switch. Each is a square cell now -
    **the same cell the view picker uses two of**, so the row and the toolbox
    say "control" in one language - lit with the layer's own tint when on,
    sunk and dim when off, with the sample drawn inside it.
  - The map's `FloorY` is `REG_CONTENT`'s bottom. The first fix had reached
    past it to the footer's top, arguing the CLOSE button only occupies one
    corner; that is the same mistake with a better excuse, because the
    region's bottom is where the rule is drawn.
- **The device now OWNS the title screen.** Asked for as "if you choose PDA
  from the menu, I want that to then own the ui - there shouldn't be a path
  back to the primary ui", and the button that was the path back is now the
  way forward.
  - `CSH_ResultsPage.Leave` returns true at `CTX_TITLE` without closing, so
    neither the footer nor Esc gets out. **Measured** rather than reasoned:
    `E:/tmp/guide_shot` act `guideshot_leave` calls the protected `Leave()` -
    the exact call the footer and `MKEY_Back` make - and reports
    `Leave() returned 1, ctx 4` with `still current = 1` a tic later.
    In a level and at an intermission the device is a GUEST and the
    framework's own leave is untouched.
  - The footer is **NEW GAME** at the title (a link: it focuses
    `CSH_TabNewGame`) and **CONTINUE** everywhere else. CLOSE was wrong on
    both screens - at the title it named the one thing the button must not
    do, and in a level the button does go back to the game with the mapset
    still in progress behind it. The framework gained
    `PDA_Page.FooterAct()`, which returns false by default and falls through
    to `Leave()`, so no other consumer changes.
  - **`tabs/quit.txt` exists because of that** (in the pda mod now, under
    `pda_classes/integrations/arcade/`), and the user
    confirmed it was wanted. Taking the back door away without putting the
    front one in is a trap: QUIT is the one row the device lacked against the
    menu it replaces. It runs the ENGINE's confirmation -
    `Menu.SetMenu('Quitmenu')` dispatches `C_DoCommand("menu_quit")` and
    returns false (`doommenu.cpp:262-265`), so the player gets the game's own
    quit message, in their language, honouring `m_quickexit`.
    Order **990**, because SETTINGS is 800 and SAVE/LOAD are 900/910 - 900
    put it in the middle of the framework's own, which only a capture shows.
  - Icon: power-off (`0xF011`), picked by rasterising seven candidates at
    both sizes and looking, which is the discipline `make_icons.py` already
    records. circle-xmark and xmark say CLOSE; the doors are a slab with a
    dot at 18px; power-off keeps its ring and gap at 22.2% coverage and
    collides with no tab on the rail.
  - `CSH_Tab.Button` draws the one control on the device with a consequence.
    It was written for two - QUIT was going to be the second - but QUIT ended
    up asking for a keypress rather than offering a plate, so LAUNCH is the
    only caller. Its word scales with its plate (`BTN_TEXT` at `BTN_H`); a
    fixed 0.34 left LAUNCH drawn small inside a box half again as tall.
  - NEW GAME's hint line stopped promising `ESC BACK`. `Back()` unwinds the
    skill list to the episode list, and on a one-episode stack there is no
    episode list, so the key now does nothing there.
- **NEW GAME, reworked 2026-11-17** — all four things the user asked for, plus
  what it now says about the thing it starts.
  - **The regular difficulty is selected on arrival.** The engine picks a
    default two ways: a skill marked `DefaultSkill` in MAPINFO, else the
    MIDDLE of the menu list (`doommenu.cpp:1152-1155`). **Neither
    `DefaultSkill` nor `LastSkill` is exposed to ZScript** — measured, no
    declaration of either anywhere in `uzdoom.pk3`'s zscript — so the middle
    is the only one of the two a mod can reproduce. On this stack they agree:
    PB marks `Skill normal` DefaultSkill and it is index 2 of 5
    (`zmapinfo.txt:57-59`), which is also what the engine's own `skill` cvar
    holds at startup. That cvar is `CVAR_SERVERINFO|CVAR_LATCH`, not archived
    — measured absent from `Game_Config/project_brutality.ini` — so reading it
    instead would have tracked the last skill played within a session, which
    is the engine menu's behaviour and not what was asked for.
  - **LAUNCH is 64 units tall, up to 420 wide, and centred on the page.**
    It was 40x240 and sat BELOW the content box in the footer band, level
    with the device's own corner button. It belongs to the page rather than
    to either column now, so both columns stop above it.
    - **WHERE THEY STOP IS THE WORST CASE, never the current one.** The
      description panel hugs its content, so placing the button under the
      SELECTED one moved it by the difference between NIGHTMARE's ten lines
      and HURT ME PLENTY's three — a control that jumps out from under the
      pointer. Measured after the fix: the LAUNCH plate is pixel-identical
      between the two selections (`E:/tmp/btn_rows.py`, ink 2642 vs 2642,
      zero rows moved).
    - The skill LIST is measured alongside the description, because on a
      stack with more skills than this one it is the taller of the two — at
      1080p it is 320px against the worst description's 319.
    - `tools/audit_statscreen_bounds.py` gained `ng_column` for the budget:
      at 1080p the box is 744px and the whole screen needs 455. Clean at all
      12 resolutions.
  - **The corner footer is gone on this destination.** `FooterLabel()`
    returning `""` is now no footer at all in the framework — no plate, no
    click target, the same way an empty `pda.tab` descriptor is no
    destination. On every other title-screen destination it still reads
    NEW GAME and still focuses this one.
  - **The title bar says what LAUNCH would start**, asked for as
    "Doom II: Entryway" — `DOOM 2: Hell on Earth   MAP01   ENTRYWAY` on the
    live stack. The framework gained `PDA_Tab.HeaderText()`, which returns
    `""` by default and lets the open destination speak for the bar; the line
    it replaces names the map being PLAYED, which at the title is nothing.
    Three measured sources, none of them guessed:
    `Wads.GetLumpContainer` + `GetContainerName` for the FILE the start map
    lives in (**`GetContainerName` takes a container index, not the lump
    index its parameter is named for** — handed a lump it returns ""), the
    engine's own `iwadinfo.txt` for that file's proper title when it is an
    IWAD, and `LevelInfo.LookupLevelName` for the map. **`LevelName` is the
    wrong field**: it is the raw MAPINFO value, and for the IWAD that is a
    LANGUAGE key with no `$` on it (`HUSTR_1`). On the live stack that reads
    `DOOM 2: Hell on Earth` over `MAP01   ENTRYWAY`. The episode's own name
    is a third line, dropped when the pack line already contains it — a
    mapset with no episode of its own leaves the IWAD's, so for stock Doom 2
    both lines would say "Hell on Earth".
    - A map nested as a whole wad under `maps/` in a pk3 is **not found by
      `CheckNumForName` at all** (measured: PB's TITLEMAP), so `SourceFile`
      walks the same two shapes `CSH_MapIdent.ScanMapset` does.
    - `LevelInfo.GetLevelInfoCount()` is **not** a map count and is not shown:
      measured 43 on DOOM2 + PB, against 32 maps.
    - Resolved when the target changes, not per frame — it reads a lump and an
      18 KB table, and a Menu draws at frame rate.
    - The episode's own name and the map's author stay in the BODY, under the
      description and over the button, each dropped when the pack line
      already says it. Neither is drawn on this stack.
- **The header says the same thing about a game IN PROGRESS** (user, same
  session: "it should be in sync with a game in progress as well").
  - `CSH_ResultsPage.HeaderText` was field 0 of `csh_last_summary`, which is
    the lump of the map that last **ENDED** — so in a level it named the
    PREVIOUS map, and on the first map of a session it named nothing
    (measured: `csh_last_summary[0]` is empty on a fresh MAP01).
  - It is `CSH_MapName.Pack()` + `Line()` now, both published by
    `CSH_MapIdent` on WorldLoaded, so the header costs two cvar reads at
    frame rate rather than a lump pass. Measured in a level: header reads
    `DOOM 2: Hell on Earth   MAP01   Entryway`.
  - **The same line is drawn above the CONTINUE button**, asked for. It goes
    in the band between the bottom chassis rule and the footer plate — the
    strip `PDA_Layout` reserves so no destination may draw there, 24 design
    units against a 14-unit line — so it is safe over every tab rather than
    over the ones that happen to end short.
- **THE INHERITED-NAME TEST WAS STRIPPING THE IWAD'S OWN NAMES.** Measured
  when the in-level header came back as bare `MAP01`: `OwnTitle` asked only
  "is this the name the IWAD gives this slot", which is true for Doom 2's own
  MAP01, so Doom 2 lost "Entryway" everywhere the title is read — the map
  card and `RecordTitle` included.
  - A map that IS the IWAD's own borrows nothing, and `SourceFile` +
    `IWadTitle` can now tell. One rule, one home:
    `CSH_MapName.OwnTitle(lump, title, file)`, used by the handler and by the
    NEW GAME screen, with `Inherited` moved beside it.
  - The mapset half is untouched: Equinox MAP01 still loses "Entryway",
    because its file is not an IWAD.
  - **`ZScript has no Trim` was wrong.** `String.StripLeftRight()` with no
    argument strips `isspace`: the empty default is caught in the binding and
    routed to the no-charset overload (`stringformat.cpp:595-607`,
    `zstring.cpp:839`). The hand-rolled 26-line `Trim` is gone.
  - `tools/audit_statscreen_bounds.py` **had been failing outright** since the
    framework moved into `zscript/widgets/`, `shell/` and `screens/` — every
    geometry constant it reads was behind a stale path. Fixed, plus a
    `field_from_source` for PDA_Layout's gaps, which are fields and not
    consts.
- The `csh_` naming no longer matches the project name. Outstanding debt: a
  cvar rename needs the 204 configured `csh_*` keys in
  `Game_Config/project_brutality.ini` rewritten in the same pass, which is a
  script, not a blocker.

---

## 9. Process notes

Things that went wrong and cost time. The first three are from the build
session, the rest from the audit and feature session after it.

- **Silent string replacements.** Several patches used `.replace()` without
  verifying the anchor matched. Three HUD blocks (glory-kill readout, banked
  powerups, cooldown ring) were silently lost this way and shipped missing for
  multiple builds. One replacement landed at line 1 and clobbered the top of
  `core.txt`. **Always assert the anchor exists and verify afterwards.**
- **Hooking before reading the engine.** Both the headshot radial bug and the
  glory-kill non-detection came from assuming an API's behaviour. The engine
  source is in `Repos/VkDoom` and `Repos/gzdoom-rt` — read it.
- Uninitialised enum: an int field defaults to `0`, which was a valid enum
  value (`CSH_FIN_EXECUTION`), pre-marking every monster. Initialise explicitly.

- **"It compiles" was treated as a receipt three times, and was wrong three
  times.** The slow-motion system compiled, loaded and did nothing, because it
  scaled `tics` and `vel` once instead of continuously - a 4-tic frame at x3
  bought 0.34s of a 1.2s window and the rest ran at full speed, and walkers
  move on `Speed` and `TryMove` so dividing `vel` never touched them. The fix
  was already visible in Bullet Time X (`slowActor:736-741`), which had been
  read and cited in the same change. **Exit 57 proves the mod loads. It proves
  nothing else.**

- **A regex excision broke the build and the check missed it.** Removing dead
  code with `.*?\t\t\}` matched the for-loop's closing brace instead of the
  method's, leaving an orphaned `return true; }`. Grepping for the removed
  names passed, because the names really were gone. Structure has to be
  checked, not just absence: brace balance and first line, every file, after
  any structural edit.

- **Debugging by reading code failed; reading the user's config worked.** Two
  rounds were spent theorising about why slow motion "was not triggering". The
  console showed it firing on 131 actors on the first perfect cancel. The
  archived cvars in `Game_Config/*.ini` are a free record of what a session
  actually did - records written, stats banked, which debug cvars were on -
  and should be the first thing read when something is reported broken.

- **A readout that only speaks on success cannot report a failure.** The first
  slow-motion readout printed only after a perfect cancel, so "nothing
  happened" produced silence and taught nothing. It now prints on every
  cancel, perfect or not.

- **A rule enforced at every call site is a rule that gets forgotten.** The
  on-screen cap was the spawner's responsibility and 2 of 13 spawners
  honoured it (§6g); every feature added since simply did not know it
  existed. Moving it into the chokepoint everything already goes through
  fixed eleven paths at once. Worth checking for the same shape elsewhere:
  anything the comments describe as "callers must" is a latent version of
  this.

- **Test the stack the mod is for.** Running GloryKills without Project
  Brutality produced 42 errors that looked like a regression; GK subclasses
  PB's monsters. Confirmed by running GK alone without this mod and getting
  the identical 42.

User preferences observed: wants loud arcade presentation but *legible* data;
dislikes redundant numbers (the multiplier is stated once, on the HUD);
likes popups scattered widely and overflowing panels; wants a tight chain
window; prefers real geometry over hand-drawn approximations. Pushes back on
either/or answers and is usually right to - the Bullet Time X conflict turned
out to be about overlap in time, not about both being installed.

---

## 10. Where to start

1. Read `CLAUDE.md` beside this file first. It binds the ways of working.
2. Run the self-test on a real map: `csh_selftest 1`, or Options -> Josh's
   Arcade Doom -> Diagnostics. It writes to `csh_selftest_result`, which is
   archived, so it can be read straight out of the ini afterwards. Nobody has
   run it yet.
3. Read the user's config under `Game_Config/` before believing a bug report.
   The record table, the lifetime stats and every debug toggle are in there.
4. The highest-value open item is the grade ladder reading D on good runs
   (§8). The highest-risk code is `csh_SlowMark`'s restore path - if a monster
   is ever left permanently slow, that is where it happened.
