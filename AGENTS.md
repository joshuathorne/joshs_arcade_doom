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
Originally a small mod that multiplied damage on headshots, critical counters
and backstabs. It is now an arcade scoring layer: shot states, a chain
multiplier, grades, persistent records, banked powerups, elemental statuses and
glory-kill integration.

- **Source of truth:** `Addons/CUSTOM/joshs_arcade_doom/`
- **Shipped build:** `Addons/GAMEPLAY/joshs_arcade_doom.pk3` (repackaged from
  source, with `tools/` excluded)
- **Pristine ancestor:** `Addons/CUSTOM/Axel_Arcade_Doom_1.2/` and
  `Addons/GAMEPLAY/AxeL_Arcade_DooM_1.2.pk3` — untouched, byte-identical to the
  original release. Use them to diff against the original behaviour.

**Target stack:** UZDoom 5.0.3 + Project Brutality (`Repos/Project_Brutality`)
+ GloryKills add-on (`Addons/GAMEPLAY/PB/GK_PB_Staging-11-1-26.pk3`).
Degrades to vanilla cleanly; every cross-mod hook is optional.

Internal class and cvar prefixes remain `csh_` from the Critical Shots lineage.
That was deliberate — renaming the cvars would silently reset every tuned
setting in the user's config.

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

Also verify with the real stack, because load order and cross-mod classes matter:

```bash
-file "Repos/Project_Brutality" \
      "Addons/GAMEPLAY/PB/GK_PB_Staging-11-1-26.pk3" \
      "Addons/CUSTOM/joshs_arcade_doom"
```

**Expected baseline noise:** exactly one error,
`Script error, "translation" line 1: Missing token`. That is **Project
Brutality's own**, present with PB alone. Do not chase it.

**Limits of the harness:** `-stdout` logging stops once the game window opens,
so this only proves load-time correctness. `+logfile` produced no file in this
environment, and `+map X +"wait N" +quit` quits before the map loads, so
in-game `Console.Printf` probes could not be captured. Runtime behaviour needs a
human playing.

Keep scratch files on `E:\tmp`. **The C: drive is full (0 bytes free).**

---

## 3. Architecture

~7,000 lines. Load order is set by `zscript.txt`; `mapinfo.txt` registers the
event handlers.

| File | Lines | Role |
|---|---|---|
| `csh_classes/score.txt` | 999 | `CSH_ScoreHandler` — scoring, chain, grades, records, powerup banking, glory kills, equipment detection |
| `csh_classes/feedback.txt` | 962 | All UI effects: callouts, floating text, pips, hitmarkers, popup placement |
| `csh_classes/core.txt` | 624 | `csh_Brain` (per-monster, sees every damage event) and `csh_critController` (counter windows) |
| `csh_classes/score_hud.zsc` | 391 | HUD block, cooldown ring |
| `csh_classes/hitlocation.txt` | 319 | Hit resolution + shot-state registry |
| `csh_classes/elements.txt` | 273 | Elemental classification, finisher classification |
| `csh_classes/powerups.txt` | 208 | Reward catalogue |
| `csh_classes/profiles.txt` | 199 | Per-monster head-zone profiles |
| `csh_classes/SBS/` | 555 | Lewisk3's HUD projection library — **unmodified, do not touch** |
| `menudef.txt` | 438 | Options menus |
| `cvarinfo.txt` | 148 | 104 cvars |

`csh_Brain` is an `Inventory` attached to every `bISMONSTER` actor on spawn. It
already intercepts every damage event, which is why the hit-zone, element and
burst logic all live there rather than in a separate system.

---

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
| Equipment use | `FlameBelchReady` / `IceBombReady` token taken | `BaseWeapon_Glorykill.zsc:420,438,455` |

**Traps already hit here — do not repeat:**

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

---

## 5. Audit targets - resolved

An audit pass worked through the list below. Five defects were found and
fixed; each is recorded with the measurement or source citation that settled
it, so none of this has to be re-derived.

| Defect | Was | Now |
|---|---|---|
| Counter windows | The `curState == MissileState` test could only ever see 17 of PB's 106 attack entries (16%) - a zero-duration frame is consumed inside one `SetState` call (`p_mobj.cpp:533-616`, and `tics = 0; continue;` at 609 for A_Jump) so a per-tic poll cannot observe it | 92 of 106. `MF_JUSTATTACKED`, set by the engine at the missile commit (`p_enemy.cpp:2658`) and cleared on resuming chase (`2533`), covers all 71 missile entries; `State.Tics`/`State.NextState` (`doombase.zs:584-586`) walk the zero-duration run to the first held frame, covering 21 of 35 melee. The 14 that remain are melee-only windups that open with a zero-duration A_Jump, and the engine sets no flag on the melee commit (`p_enemy.cpp:2642` is a bare `SetState`) - there is nothing left to hook |
| Burst collapse | `burstTic` was refreshed by every hit, making it a sliding window that never expired under sustained fire. The chaingun fires every 4 tics (`weaponchaingun.zs:31`) against a 6-tic window, so 3 seconds of accurate fire scored **once** | Anchored to the burst start. The same fire scores 13 times; shotgun pellets in one tic still collapse to one |
| Grade curve | Par is linear in monster count, score is not, so perfect play scored 3.2x par at 25 monsters and 398x at 3200 - the grade reported map size, not play | `EffectivePar()` divides out the mean multiplier for the map's size against `csh_rank_refmonsters`. Perfect play now grades the same on every size. All 12 rungs are cvars |
| Banked powerups | `ForTier` returned `CSH_PWR_NONE` (= 0) for a tier set to "Nothing", which passed every `t < 0` guard and banked a dud the HUD displayed and the key spent for nothing. Reachable from the options menu (`menudef.txt`, `cshPowerList` offers `0, "Nothing"`) | Returns `-1`. `BestBanked`/`TotalBanked` skip slot 0 so an old config's duds are ignored too |
| Record scope | Records were keyed on the bare lump name, so the 94 mapsets in the library that ship a MAP01 all shared one record and a BEST appeared on maps never played. `Wads` exposes no container accessor (`base.zs:877-888`), so `MapKey()` fingerprints the map from its own data-lump lengths instead. Measured over the library: 94 mapsets to 92 keys for MAP01, and both remaining pairs are the same map shipped twice with byte-identical lumps - zero real collisions. Behind `csh_records_permapset` | — |
| Displayed BEST | The HUD read `mapHighScore`, which has to track the live run so the right figure is persisted - so the instant you passed your record the BEST line became a second copy of the score above it, permanently gold, and the number you beat was gone. `mapPrevBest`/`mapPrevRank` are read at load and never touched during play; past the record the line shows the margin instead | — |
| Set records | There were none - only per-map. `SetTotals()` sums the best on every map tagged with the loaded set's fingerprint, which `map_titles` publishes as `maptitles_setkey`. Derived from the per-map table, not stored in a parallel one: a second table drifts the first time a per-map record is evicted, and a running session total double-counts a replay. Read through `CVar.FindCVar` so the arcade mod still loads without `map_titles` | — |
| Record legibility | A fingerprinted key is correct but unreadable - `MAP01#1A2B` does not say which of the 94 MAP01s it is. The map's title is now stored as a fourth field, `;=:|` stripped and capped at 24 chars because a level name is free text and those are the table's own delimiters | — |
| Record table | `Mid(len - 3500)` cut at whatever character fell on the boundary; a cut inside a score left a parseable entry under a truncated map name, a phantom record that then occupied the table forever. ~200 maps is roughly six mapsets | `EvictToFit` drops whole records, lowest score first, never the current map, capped by `csh_records_max` |

Still open, ranked by how likely they are to be wrong.

1. **Projectile hit zones** (`hitlocation.txt`). The lateral measure projects
   the hit point onto the axis across the line of fire, which is exact for
   hitscan and melee - the perpendicular component is the aim offset itself.
   For projectiles the across-axis comes from `source.AngleTo(mo)`, the
   *current* bearing, not the projectile's travel direction. Any drift between
   firing and impact injects `sin(theta)` into `radialFrac`: a dead-centre hit
   reads 0.34 at 20 degrees of drift and 0.50 at 30, against head radii of
   0.58 (Mancubus) to 0.88 (Demon). Using the missile's own angle when
   `inflictor.bMISSILE` would make it exact. Not yet done.
2. **Ladder spacing.** Size dependence is fixed, but the rungs are now
   visibly uneven: a flawless chain is 23x par, so ANNIHILATOR is 78% of
   perfect while C is 2% of it. The bottom half of the ladder is nearly free.
   All 12 are sliders under Grades & Par - this wants play, not analysis.
3. **Scoring balance.** Every point value, bonus and threshold is still a
   guess. They are all cvars with menu entries now, which is the precondition
   for fixing that, not the fix.
4. **`csh_Brain` cost.** Attached to every monster. `DoEffect` early-returns
   on a counter and only walks the element array every `csh_elem_decay` (24)
   tics, so the per-tic cost is three comparisons; the rest is the engine's
   own inventory iteration, which the design cannot avoid. Not profiled, but
   no longer the obvious suspect.
5. **Melee counter windows on 14 PB entries.** See the table above. Needs an
   engine-side signal that does not exist; revisit only if the engine gains
   one.

---

## 6. Not verified — assume broken until played

Most of this is still unplayed. Compile-clean ≠ correct.

**Run the self-test first.** `csh_selftest 1` (or Options → Diagnostics →
Self-Test On Map Load) reports, for the map you are standing on: monster and
class counts, raw and corrected par, how many classes can open a counter
window and how, how many allow headshots, whether the PB and Glory Kill
classes are present, and the score each grade needs here. It writes the same
line to `csh_selftest_result`, which is archived — so it can be read straight
out of the ini afterwards without the console. That channel exists because
`-stdout` dies when the window opens and `+logfile` never executes under
`-norun`; the record table already proved a cvar round-trips.

**Confirmed working in play** (from screenshots only): callouts, floating score,
HUD block, records/BEST, `NEW RECORD`, AIRSHOT, REVENGE, OVERKILL, HEADSHOT.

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

**Never confirmed in play:**

- Elemental statuses and every combo (SHATTER, OVERLOAD, MELTDOWN, INFERNO,
  PRISM). The damage types are verified; the *stacking, decay and pips* are not.
- Glory kill / Brutality *scoring and presentation*. The signal arriving is
  settled above; what the chain, bonus and callouts do with it is not.
  `csh_debug_finishers` prints each one as it lands.
- Equipment callouts (Flame Belch / Ice Bomb).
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

## 6c. Slow motion

`csh_classes/slowmo.txt`. Only the world slows; the player is untouched, which
is a design choice that also removes the hardest part - Bullet Time X scales
200 weapon PSprite layers to keep a slowed player's gun in step
(`BulletTime.zs:809-845`), and none of that exists if the player is left alone.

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

**Bullet Time X always wins, and it is not optional.** Both scale the same
tics and velocities, so whichever restored second would restore from a number
the other had changed. Ours never starts while BTX is running, and
`CSH_SlowMo.ClearAll()` hands back everything it holds if BTX starts
mid-effect. Detection is the `PostTickDummyController` actor BTX spawns on
start and destroys on stop (`PostTickDummyController.zs:27-30`), found by name
at runtime and looked up on statnum 126 so the check costs nothing. Sampled
once per `WorldTick`, because the HUD calls `SlowMoAvailable()` from ui scope
and ui has no business walking the thinker list.

Residual: BTX will have scaled one tick's worth of our actors before we
notice, so a tick of its slowdown is lost on them. It corrects on their next
state change, and it beats fighting over the restore.

## 6b. Optional integrations

| Mod | How | Breaks without it? |
|---|---|---|
| **map_titles** | `CVar.FindCVar('maptitles_setkey')` / `maptitles_mapcount`, read at `WorldLoaded`. Drives per-mapset record totals and the intermission's set line | No. FindCVar returns null and the set features switch off |
| **DamNums** | `language.txt` only - DamNums looks up `DAMNUM_TYPECOLOR_<type>` in LANGUAGE (`damnum.txt:147`), which its author documents as the dependency-free hook. No ZScript at all | No. The strings are inert |

Neither may be referenced by class name. A global identifier for another mod's
cvar, or a literal cast to its class, resolves at compile time and would make
this mod refuse to load without it.

DamNums needs no help to show damage-over-time: its tracker polls
`owner.health` every tic (`events.txt:90`) and reads `owner.DamageTypeReceived`,
which the engine sets on every damage call (`p_interaction.cpp:1429`). Only the
colour mapping was missing.

## 7. Asset pipeline

All art and audio is **generated**, not hand-authored. `tools/` is source-side
only and excluded from the pk3. Never edit the PNGs or WAVs — edit the script
and rerun.

| Script | Output | Needs |
|---|---|---|
| `make_callouts.py` | 28 callout graphics | Pillow, `C:/Windows/Fonts/impact.ttf` |
| `make_font.py` | `CSHARCADE` — 45 glyphs + `fontdefs.txt` | Pillow, Impact |
| `make_icons.py` | 8 element icons | Pillow + `fontawesomefree` |
| `make_sounds.py` | 17 WAVs | stdlib only |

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
  live config `B` is `bullettime` (`[Doom.BulletTimeActions.Bindings]`) and `V`
  is `wave1` (`[Doom.BrutalDoomInteractions.Bindings]`) — so both defaults
  landed on an occupied key and were silently refused. 95 keys are bound on
  that stack; `C`, `T` and `Z` are free, and the defaults are now `Z`, `C`, `T`.
  A refused defaultbind prints nothing, so an unbound action always means the
  key was taken.
- `Addons/CUSTOM/Axel_Arcade_Doom_1.3.pk3` is a stray archive with a nested
  top-level folder (so GZDoom would not load it correctly). Not ours.
- The `csh_` naming no longer matches the project name. Renaming cvars would
  reset the user's settings; renaming classes is churn. Left deliberately.

---

## 9. Process notes

Things that went wrong in this session and cost time:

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

User preferences observed: wants loud arcade presentation but *legible* data;
dislikes redundant numbers (the multiplier is stated once, on the HUD);
likes popups scattered widely and overflowing panels; wants a tight chain
window; prefers real geometry over hand-drawn approximations.
