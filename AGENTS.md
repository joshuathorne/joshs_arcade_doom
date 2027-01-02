# Josh's Arcade Doom: architecture and state

Reference for editing this mod. Player-facing behavior is in [README.md](README.md); working rules, gates and the compile loop are in [CLAUDE.md](CLAUDE.md). The PDA framework is documented in `../pda/`.

## Overview

An arcade scoring layer: named shot states, a kill/shot chain multiplier, per-map grades, persistent per-map records, banked powerups, elemental statuses, glory-kill and parry scoring.

Every cross-mod part resolves the other mod by name at runtime and goes inert when it is absent (see [Cross-mod contracts](#cross-mod-contracts)).

| Item | Location |
|---|---|
| Source | `Addons/CUSTOM/joshs_arcade_doom` |
| Shipped build (what the launcher loads) | `Addons/GAMEPLAY/joshs_arcade_doom.pk3` |
| Pristine ancestor | `Addons/GAMEPLAY/AxeL_Arcade_DooM_1.2.pk3` (pk3 only) |
| Companion mods | `Addons/CUSTOM/parry`, `pda`, `thermal`, `satans_recall`, `meteor_smash`, `cook_grenades`, `dash`, `first_person_rolling`, `elements`; each ships as a pk3 in `Addons/GAMEPLAY` |
| Target stack | UZDoom 5.0.3 + Project Brutality + GloryKills (`Addons/GAMEPLAY/PB/GK_PB_Staging-11-1-26.pk3` and `-11-15-26.pk3`) |
| Other games | Doom without PB, Brutal Doom Platinum, Heretic, Hexen, BlooM, Doom 64: Unseen Evil, Doom 64 Retribution, Brutal Wolfenstein, Ashes, Total Chaos, Siren, The Golden Souls, the Doom 2016 family (D4D, Embers of Armageddon, Death Foretold, Titan, Argent, Zion, Doom 4 Vanilla); the weapon mods over Doom II (Russian Overkill, Guncaster, Trailblazer, Painslayer, MetaDoom, Hideous Destructor, Beautiful Doom); see [Games](#games) |
| Engines | GZDoom 4.12.2-4.14.2, UZDoom 4.14.3, VKDoom, UZDoom 5.0.3; ZScript `version "4.12"` (`zscript.txt`). Calls absent from 4.12 go through `CSH_EngineCaps` |

## Build

| Step | Command or fact |
|---|---|
| Pack | `python tools/pack.py <src> <out.pk3>`; output goes to `Addons/GAMEPLAY/joshs_arcade_doom.pk3` |
| Pack exclusions | `.git`, `tools`, `__pycache__`, `.gitignore`, `.gitattributes`, every `.md` outside `KEEP_DOCS` (`README.md`) |
| Developer module | `Addons/CUSTOM/joshs_arcade_doom_dev`: self-test, stack report, loadout probe, comic test, `csh_defaults.txt`. Test runs load it after the arcade; no pk3 ships it. See [Diagnostics](#diagnostics) |
| Source edits | Take effect in the stack only after repacking |
| Compile check | See CLAUDE.md. Mod alone: exit 57 (measured). Full-stack baseline noise: PB's `Script error, "translation" line 1: Missing token` |
| Harness limits | Exit 57 proves the mod loads. `-stdout` stops once the window opens; `+logfile` never runs under `-norun` |
| Headless evidence | `csh_selftest_result` cvar (developer module), the player's `Game_Config/project_brutality.ini` (record table, lifetime stats), Python simulation of the arithmetic |
| Line endings | `SBS/*.zsc` and `compat/*.txt` may be CRLF; count with `tr -dc '\r' < f \| wc -c` before patching |

## Load order and handlers

`zscript.txt` sets include order: `draw`, `mapname`, `engine/*`, `game`, `names_bloom`, `store`, `profiles`, `hitlocation`, `loadout`, `acsmodes`, `service`, `skillsguide`, `powerups`, `elements`, `champions`, `pbscale`, `cancel/*`, `core`, `delayer`, `handler`, `visuals`, `slowmo`, `feedback`, `comic_*`, `threat`, `titlecard`, `records`, `score`, `species`, `replay`, `pspguard`, `score_hud.zsc`, `weaponlog`, `compat/*`, `SBS/*`, `handler_HUDEffects.zsc`.

`mapinfo.txt` registers 14 handlers: `criticalShotsHandler`, `csh_compatHandler`, `CSH_UIEffects`, `CSH_ScoreHandler`, `CSH_ScoreHUD`, `csh_PBScale`, `CSH_PSpriteGuard`, `CSH_Replay`, `CSH_ThreatPanel`, `CSH_TitleCard`, `CSH_WeaponLog`, `CSH_MapIdent`, `Cancel_Attach`, `Cancel_IntentChain`. It sets no `statscreen_single`: the PDA's `CSH_StatusScreen` draws the results in either load order, and without the PDA the game's own tally shows.

Handlers run in ascending Order, ties in registration order (VkDoom `events.cpp:285-292`). `CSH_PSpriteGuard` calls `SetOrder(1000000)` to run last.

## Subsystems

| Subsystem | Files | Key classes |
|---|---|---|
| Game identity | `game.txt`, `names_bloom.txt` | `CSH_Game` (`Id`, `PB`, `BDP`, `FistHit`, `HeavyFist`, `CleaveHit`, `CleaveWord`, `KickHit`, `ThrowHit`, `MisnamedMove`, `PawnStrike`, `BleedOut`, `Credited`, `Goomba`, `StatusTick`, `Frozen`, `MinionOwner`, `Refuel`, `RoComboTrigger`, `WeaponMod`, `AirKicks`, `DropKicks`, `SwingWords`, `SlideHit`, `Sliding`, `Dashed`, `Kicks`, `Slides`, `AttackTable`, `ProjectileTable`), `CSH_BloomNames` |
| Theme | `theme.txt`, `textcolo.txt` | `CSH_Theme` (`Role`, `Name`, `Art`, `Word`, `Hud`, `Title`, `Ink`, `Decode`, `RingColor`, `SlowWash`, `Bracket`, `Panel`, `Plate`); see [Themes](#themes) |
| Per-monster hit hook | `core.txt` | `csh_Brain` (Inventory) |
| Monster attach | `handler.txt` | `criticalShotsHandler` gives `csh_Brain` to every `bISMONSTER` spawn |
| Inherited 1.2 puff compat | `handler.txt`, `compat/finaldoomer.txt` | `csh_compatHandler.CheckReplacement` (Final Doomer's `FDBulletPuff`) |
| Shot states, hit zones, hit geometry | `hitlocation.txt` | `CSH_ShotStates`, `CSH_Zones`, `CSH_HitLocation`, `CSH_ParryOutcome` |
| Species head profiles | `profiles.txt` | `CSH_Profiles` |
| Scoring, chain, grade, style, tally, parry, BTX | `score.txt` | `CSH_ScoreHandler`, `CSH_PlayerScore`, `CSH_TallyArt` |
| Cancel system | `cancel/*.zs` | `Cancel_Controller`, `Cancel_IntentTracker`, `Cancel_IntentChain`, `Cancel_Attach`, `Cancel_Art` |
| Elements and finishers | `elements.txt` | `CSH_Elements`, `CSH_Finishers` |
| Champions bonus | `champions.txt` | `CSH_Champions` |
| PB zone multipliers | `pbscale.txt`, `csh_pbscale.txt` | `csh_PBScale` |
| Banked powerups | `powerups.txt` | `CSH_Powers`, `CSH_Power_*`, `CSH_Give_*` |
| Slow motion | `slowmo.txt` | `CSH_SlowMo`, `csh_SlowMark` |
| Loadout snapshot | `loadout.txt`, `acsmodes.txt`, `acs/CSHMODES.o` | `CSH_Loadout`, `CSH_LoadoutInfo`, `CSH_Gear`, `CSH_AcsModes` |
| On-screen effects | `feedback.txt`, `handler_HUDEffects.zsc` | `CSH_Feedback`, `CSH_TimedEffect`, `CSH_Effect_*`, `CSH_UIEffects` |
| HUD projection (vendored, Lewisk3) | `SBS/sbs_base.zsc`, `SBS/sbs_3D.zsc`; `UIEffect`, `Effect_HitCombo` in `handler_HUDEffects.zsc` | `CSHSBS` |
| Score HUD | `score_hud.zsc` | `CSH_ScoreHUD` (`Label`, `Adv`; `Figure` abbreviates from `csh_score_abbrev`) |
| Drawing primitives | `draw.txt` | `CSH_Layout`, `CSH_Rect`, `CSH_TextDraw` |
| Comic words and stings | `comic.txt`, `comic_words.txt`, `comic_stings.txt` | `CSH_Comic`, `CSH_ComicWord` (VisualThinker), `CSH_ComicWords`, `CSH_ComicStings` |
| Incoming threat panel | `threat.txt` | `CSH_ThreatPanel` |
| Engine differences | `engine/caps.txt` | `CSH_EngineCaps` (callers use this), `CSH_CapsNative` (UZDoom 5), `CSH_CapsPortable` (4.12 API) |
| Map identity, title card | `mapname.txt`, `titlecard.txt` | `CSH_MapName`, `CSH_MapIdent`, `CSH_TitleCard` |
| Records and tables | `records.txt`, `store.txt` | `CSH_Records`, `CSH_Table` |
| Species names, roster | `species.txt` | `CSH_Species`, `CSH_SpeciesKeys`, `CSH_Tiers`, `CSH_Roster`, `CSH_RosterService` |
| Per-weapon log (ARMORY) | `weaponlog.txt` | `CSH_WeaponLog` |
| Services | `service.txt`, `skillsguide.txt` | `CSH_Service`, `CSH_SkillsGuide` |
| Replay highlights | `replay.txt` | `CSH_Replay` |
| Moves from other mods | `partners.txt` | `CSH_MeteorSmashListener`, `CSH_CookGrenadesListener`, `csh_CookMark`, `CSH_ElementsAsk` |
| Elemental and weapon-mod kills | `elements.txt`, `game.txt`, `score.txt` | `CSH_ElemKill`, `csh_ChainMark`, `CSH_ModKill`; `CSH_ScoreHandler.ElemKill`, `ModKill`, `TrackHooks`, `TrackCombos`, `FlushKills` |
| PSprite and Speed guard | `pspguard.txt` | `CSH_PSpriteGuard` |
| Self-test, stack report, probes (developer module) | `../joshs_arcade_doom_dev/zscript/joshs_arcade_doom_dev/` | `CSH_DevTools`, `CSH_Diagnostics`, `CSH_Report`, `Cancel_SelfTest` |
| Hit delayers and guards | `delayer.txt` | `csh_Delayer` subclasses |

## Data flow

| Stage | Where | What happens |
|---|---|---|
| Hit | `csh_Brain.ModifyDamage` | Runs once per pellet, returns unless the source is a PlayerPawn. Builds a shot-flag set from geometry (`CSH_HitLocation`), PB zone (`CSH_Zones`, `PBRuled`), a landed cancel (`Cancel_Controller.landedTic`), style moves, punch, parry mark, revenge, elements, loadout bits |
| Multiplier | `csh_Brain.ModifyDamage` | Bonuses sum, then `1 + (csh_damage_maxmult-1)*(1-exp(-bonus/csh_damage_curve))` (cap 12x, curve 3.0); quiet bits apply `CSH_ShotStates.QualifyMult` |
| Burst | `csh_Brain` `burstTic` | A burst expires after `csh_burst_window` (6 tics, 0.17 s): sustained fire scores repeatedly, one-tic pellets collapse to one award |
| Award | `CSH_ScoreHandler.AwardShot`, `RegisterHit` | Points per state (`CSH_ShotStates.GetScore`) times chain multiplier into `sc.score` |
| Chain | `CSH_ScoreHandler.AdvanceChain` | The only writer of `sc.combo`. Sets the timer from `ComboWindow`; a crossed tier calls `ChainBank`, which banks each tier the chain holds `csh_powers_killstep` kills per rung for, once per chain (`chainKills`, `chainPaid`, cleared by `BreakChain`) |
| Callout | `CSH_Feedback.Announce` | Loudest state (`CSH_ShotStates.TierAt`) becomes the callout; label is cancel route/move or loadout label |
| Effects | `CSH_UIEffects.PushEffect` | Every effect passes the caps here |
| Death | `CSH_ScoreHandler.WorldThingDied` | `SlayerOf` files each death as player kill, infight or environment; kill value, style kill, tally, finisher credit |
| Map end | `CaptureResults`, `CaptureTally`, `CaptureElements`, `CaptureZones` | Write `csh_last_summary`, `csh_last_tally`, `csh_last_zones`, `csh_last_elements` |
| Persist | `SaveProgress`, `CommitRecord` | Records, lifetime stats, bestiary into `nosave cheat` table cvars |
| Display | `CSH_ScoreHUD` or PDA tabs | Read handler state during play; read only the `csh_last_*` cvars at the intermission (the score handler is destroyed before it) |

## Shot states

`enum CSH_ShotState` in `hitlocation.txt` is a bit set; `CSH_ShotStates.TierAt` orders the announced states (`TIER_COUNT` 28).

| Fact | Detail |
|---|---|
| Tier order (top) | GLORYKILL, STAGGER, JAMMED, PERFECT, METEOR, RETURNED, PARRYKILL, PARRY, SOULPUNT, JUGGLEHEAD, JUGGLEGROIN, SMASH, BACKSTAB, OVERKILL, COOKED, THROWN, KNIFE, PUNCH (tier 17), SLIDE, KICK, HEADSHOT, then CANCEL (`CSH_CRITICAL`, tier 21) and below. A cancel landed by a move shows the move's callout; the route and attack label and the denied-attack weight (`DeniedWeight`) apply only when CANCEL or PERFECT is the callout (user, 2026-12-16) |
| Juggles | A kick or slide hit (`CSH_KICK`/`CSH_SLIDE`, not a smash) stamps `csh_Brain.kickTic`. `KickLive`: within `csh_kickdown_window` (105 tics, 3 s) of it and, in PB, the victim holds `IsDown` (by name; PB's `Pain.Kick` gives it with `ThrustThingZ` 30 and `A_Recoil` 15, `GetUp` takes it, ZombieMan.zc:461-512). `KickLaunched`: live and off the floor (`pos.z > FloorZ`) with the AIRSHOT exclusions. A shot then (no move flag, no `Cancel_Controller.SwingHit`) is JUGGLE HEADSHOT (`CSH_JUGGLEHEAD`, `csh_val_jugglehead` 250) on a headshot, else JUGGLE NUTSHOT (`CSH_JUGGLEGROIN`, `csh_val_jugglegroin` 300) in PB's `Dick` zone; behind `csh_style_moves`. Readout `csh_debug_style` (`csh kick`, `csh juggle`) |
| Spider squash | A punch or kick (`CSH_KICK`, `PunchFlags`; no slide) on a monster `CSH_Game.Clinging` reads as clinging pays SPIDER SQUASH (`SpiderSquashed`, `csh_style_spidersquash`) once a cling: `csh_Brain.squashed` holds until the monster's NOGRAVITY clears (`DoEffect`). Clinging: a class that falls by default held up with NOGRAVITY 24 or more above its floor, the ceiling or a wall within 24 (PB's imp on a wall, `Imp.zc` WallLatch states; its older imps on the ceiling, `IMPS.dec` CeilingLatch) |
| Quiet bits | `CSH_THERMAL`, `CSH_NIGHTVIS`, `CSH_ALTFIRE`, outside `TierAt`: never the callout, no points, no escalation; pay through `QualifyMult` (vision x1.15 `csh_vision_mult`, alt fire x1.25 `csh_altfire_mult`) |
| Internal names | Callout CANCEL! is `CSH_CRITICAL`; cancel cvars keep the `csh_critical_*` prefix. Meteor Smash's METEOR! is `CSH_SMASH` (art `csh_smash*`, `csh_supersmash*`, `csh_slidesmash`); Parry's METEOR!, a shot kicked back from the air, is `CSH_METEOR` |
| Point values | 27 shot-state `csh_val_*` cvars (plus `csh_val_elempair` for element pairs); `GLORYKILL` scores 0 there and executions pay `csh_gk_score` (300) |
| Named moves | `StyleMoveFlags`: SLIDE first in every game (`CSH_Game.SlideHit`: types `Sliding`/`Slide`, classes `MeleeAttackSlide`/`SlideAttack`/`BerserkSlide`, PB's `KickAttack`/`SuperKickAttack` while the kicker holds `IsSlideKicking` or PB's kick layer, -999, runs `SlideKick` through `LowerKick`: the swing fires once more the tic `LowerKick` takes the token, and that kick lands with the leg out; PB starts the slide kick itself as a slide crouches in, `BaseWeapon.zc:590`). Outside Doom, `CSH_Game.CleaveHit` is KNIFE and `ThrowHit` THROWN. Then KICK from damage type `Kick` or `LowKick`, else from the inflictor class: `kick` in the name, `MeleeStrikeSuperRound`, or BDP4's `MeleeAttack`/`MeleeAttackAir` is KICK, `knife` KNIFE, `thrown` THROWN; kick wins; gated by `csh_style_moves` |
| Moves from other mods | SMASH: the inflictor is Meteor Smash's `MeteorSmash_Blast` (`SmashHit`), which also rules out headshot, backstab and alt fire. `meteorsmash.start` (`SmashStart`) resets the tally and marks a slide smash: trigger `ledge`, or a launch within `csh_style_window` of the slide's last tic (`slideTic`). Its hits score as they land, each also SLIDE on a slide smash (`SmashSlid`), show no callout of their own, and are told once at the impact (`NoteSmash`, `SmashImpact`, `CSH_Feedback.Smash`: "N HITS" in the element's color over art named by level and element, `CSH_Feedback.SmashArt`: METEOR, INFERNO, CRYO, ELECTRO or TOXIC METEOR (user's words, 2026-12-17) from the impact's `$MSM_*` label, SUPER before it when the impact's power is 1, which only the super smash reaches (move.zs `Power`; the combat smash stops at `meteor_single_power` 0.75). The super smash pays `csh_style_supersmash` (1000) on its callout; a slide smash pays `csh_style_slidesmash` (800) as its own SLIDE METEOR style callout, `PayStyle`). A dive that never lands leaves its hits to the next start. COOKED: the inflictor carries `csh_CookMark`, given by `GrenadeCooked` when Cook Grenades reports a cook past `csh_cook_share` (0.5) of the fuse. Both behind `csh_style_moves`. Meteor Smash's status ticks (`MeteorSmash_Status`, `SmashStatus`) return before scoring, like PB's sourceless burns. PB's `'Avoid'` (1 point as a grenade comes to rest, ThrownGrenades.zs Death) is no hit |
| Punch | `PunchFlags`: `CSH_Game.FistHit` (the held weapon plus its damage type), then `PunchByName`, a memoised allow-list: `MeleeStrike1`, `MeleeStrike2`, `MeleeStrike1Smash`, `MeleeStrike2Smash`, `MeleeStrikeSuperHook`, `BloodPunchPuff`, `BPImpactPuff`. Damage type fails (`ExtremePunches` is on four kick classes); a `meleestrike` substring fails (`MeleeStrikeSuperRound` is a kick). The developer module's `CSH_Diagnostics.MemoCheck` prints `punch 7 yes / 6 no x2` |

## Hit zones

| Fact | Detail |
|---|---|
| PB zone | PB's `GetLimbDamage` replaces the damage type with Head/Arm/Leg/Dick (plus variants such as `MinorHead`, `Decapitate`); `CSH_Zones.Classify` maps four zones, no torso |
| Trust gate | `PBRuled`: inflictor descends from `PB_Projectile` (resolved by name, `DescendsFrom` walks `GetParentClass`) and type classifies as a zone. Brutal Doom's same-named types stay on the geometric path |
| PB head | `csh_zone_trusthead`: PB Head is a headshot and `csh_zone_headbonus` (1.5, giving x2.0 of a body hit) replaces `csh_headshot_factor_*` x head scale. `csh_zone_strict`: a PB non-head verdict vetoes the geometric head band. `tools/audit_headshot_balance.py` prints the table |
| Geometry | `CSH_HitLocation.Across`: across `inflictor.angle` for missiles, across `source.AngleTo(mo)` for hitscan, raw distance with no source. Projectile path is unplayed |
| Splash | `csh_headshot_nosplash` (true): splash never headshots |
| Tuning | `csh_debug_hitzones`, `csh_headshot_zbias` (GZDoom 4.13+ sprite scaling, ZDoom issue 2759), `csh_headshot_radius`; console only |
| Output | `NoteZone` counts; `csh_last_zones`; results draw per-zone HITS lines |

## Cancel system

Lives in `csh_classes/cancel/` and names nothing from parry. `Cancel_Attach` gives `Cancel_Controller` to monsters. A cancel that lands stamps `landedTic`, and `csh_Brain.ModifyDamage` scores only that.

| Fact | Detail |
|---|---|
| Window | `Cancel_IntentChain` (StaticEventHandler) counts down to each attack's hit from learned leads, pre-seeded from `csh_attacks.txt` (`LoadTable`, gated by `csh_intent_table`). Unseen attacks fall back to `MF_JUSTATTACKED`/state test with `csh_critical_window` (26 tics, 0.74 s), gated by `csh_cancel_intent` |
| PERFECT | Intent path: last `csh_cancel_perfect` 4 tics (0.11 s). Fallback: band opens `csh_perfect_lead` 9 tics (0.26 s) in, lasts `csh_perfect_window` 4 tics (0.11 s) |
| Payout | x`csh_critical_factor` (1.25), PERFECT x`csh_perfect_bonus` (1.15) more; stagger `csh_critical_stuntime` (50 tics, 1.4 s); denied-attack weight `DeniedWeight` |
| Routes | `CancelRoute`: with `csh_cancel_deliberate` (the gate) a cancel needs a move whose switch is on (`MoveAllowed`): melee (`csh_cancel_on_melee`: the knife, and `CANCEL_MELEE`), punch (`csh_cancel_on_punch`), kick (`csh_cancel_on_kick`), air kick (`csh_cancel_on_airkick`: PB's `AirKickAttack` family, BDP4's `MeleeAttackAir`, Siren's `FlyingKickAttack` through `CSH_Game.AirKickHit`), dropkick (`csh_cancel_on_dropkick`: PB's `DropKickAttack` family, a kick out of a dash), slide (`csh_cancel_on_slide`: `CSH_Game.SlideHit`, tested first), or a groin hit, PB type `Dick` (`csh_cancel_on_groin`). Without PB, `MeleeMove` adds `FistHit` (PUNCH) and `CleaveHit` (KNIFE, named by `CleaveWord`; `KnifeWord` names PB's `KnifeSwing` family KNIFE in every game), and a hit within `csh_cancel_close` (128 map units) is `CANCEL_CLOSE` (`csh_cancel_on_close`). In every game, after the name rules, a hit from the `bMeleeWeapon` in hand is `CANCEL_MELEE` (`SwingHit`: PB's axe and chainsaw, Doom's chainsaw); a projectile by its class default (the engine clears `+MISSILE` on the actor at its explosion, `p_mobj.cpp:1689`, Hexen's flechette at rest), radius damage (`DMG_EXPLOSION`), a status the victim carries and Meteor Smash's blast stay out |
| Groin roll | `GroinTakes` threshold `csh_cancel_groin_chance` (40%); the roll is `random[CshGroin]` in play-scope `ModifyDamage`. `CancelRoute`/`GroinTakes` are `clearscope static` so `Cancel_SelfTest.CancelRoutes` checks them without consuming gameplay RNG |
| Parry link | Parry sets `args[2]` on `Cancel_Controller` when a returned shot hits its sender; `doEffect` services and clears it, opening `csh_cancel_parry_open` (20 tics, 0.57 s; 0 unlinks) |
| Light | `initStun` attaches PulseLight `csh_cancel` (gold perfect, pale blue otherwise, `csh_mark_glowsize` 112 map units radius, 0.4 s) when `csh_mark_glow`; `endStun` removes it; the death branch tests `stunTime \|\| isStunned` |
| Rewards | `RewardCancel`: slow motion on PERFECT, 1 Crucible charge on PERFECT (`csh_cancel_crucible`), GK belch/bomb cooldown cut (`csh_cancel_equip*`, 1.5 s / 4.0 s perfect; GK counts whole seconds, so `PayCooldown` carries the fraction to the next cancel); in MetaDoom the same seconds as tics of each held item's `InventoryFuel_` counter (`CSH_Game.Refuel`, user, 2026-12-19; the counter gains one a tic and the item fires only full, `actors/inventory/core.zsc:14-32`, `actors/player/metadoomplayer.zsc:349-376`); `csh_debug_slowmo` prints it |
| Config | 31 cvars under the Cancel banner in `cvarinfo.txt`; menu page Cancels (7 rows); SKILLS page `cancel`; sounds `cancel/clang`, `cancel/perfect` |

### Attack table (`csh_attacks.txt`)

| Fact | Detail |
|---|---|
| Contents | 2200 rows over 225 classes, measured at the stand-off placement on a 636-monster / 443-countkill roster: PB 11-1-26, the 06-Oct-26 monster pack, GK 11-1-26 and its patch |
| Per game | `CSH_Game.AttackTable` and `ProjectileTable` name one pair per game, all measured at the stand-off placement with `--no-corpus` (PB with the corpus). Rows / classes / damaging projectiles: Doom 85/23/10, Heretic 66/16/8, Hexen 92/22/12, BlooM 1031/164/41, Doom 64 105/26/13, Retribution 78/19/10, Golden Souls 156/41/24, Total Chaos 2966/28/6, Ashes 2063 89/16/6, Ashes Afterglow 277/51/18, Brutal Wolfenstein 989/162/37, Siren 292/25/12, Brutal Doom Platinum 685/84/34 (`BDP` is tested first, since it runs as Doom), D4D 222/36/14, Embers 196/30/23, Death Foretold 217/36/29, Titan 66/17/7, Argent 65/17/7, Zion 70/17/10, D4V 84/17/7, MetaDoom 369/54/23, Hideous Destructor 173/30/15, Beautiful Doom 128/17/8, PB 2200/225/109; Russian Overkill, Guncaster, Trailblazer and Painslayer fight Doom's monsters and read Doom's pair. Names: `csh_attacks_<key>.txt` from `CSH_Game.TableKey`; every game has its pair. A game without one loads none: `LoadTable` and `LoadDamaging` return on the missing lump, silently, so cancels time from learned leads and the fallback window, CANCEL names no attack, and the threat panel takes any monster's shot. Regeneration: `intent_sim/README.md`, The batch |
| Generator | `Addons/CUSTOM/intent_sim/make_table.py` (also writes `csh_projectiles.txt`); `intent_sim/build_corpus.py` writes `csh_pbscale.txt`. The `move` column is the canceled attack's name on the CANCEL callout (`csh_cancel_name`), from `intent_sim/names.py`; after a names.py change, `make_table.py --rename <tables>` rewrites that column alone |
| Separate mod | `intent_sim` stays a separate mod: the engine parses every CVARINFO lump loaded (VkDoom `d_main.cpp:1639`) and a duplicate declaration is fatal |
| Schema | `class\|label\|index\|lead\|dmg_med\|dmg_max\|projectile\|damagetype\|samples\|sprite\|move\|pfactor\|dmg_nominal`. `dmg_med` includes the player's DamageFactor; `pfactor` `-` marks an attack harmless to the player |
| Addressing | `class\|label\|index`; a row with a sprite (`f[9] != '-'`) is found by art (`FindByArt` via `Cancel_Art.FromState`). `KeyForClass` hashes the per-run FName index, and FState exposes no label at runtime, so rows are generated offline |
| Load time | `WorldLoaded`, with lazy calls in `Lead()` and `RowsFor()`; sprite data is unset at `OnRegister`. A debug print at `OnRegister` cannot fire: `+cvar` values are not yet applied |
| Refusals (counted in `csh_intent_debug`) | `TABLE_MAXINDEX` 200 walk bound; lead outside 1-`MAX_LEAD` 45 (`tableInert`); class absent (`tableForeign`); label moved (`tableMissed`); sprite not in chain (`tableDrift`); a frame of the class's See or Spawn loop (`tableIdle`, 263 of 1736 rows, 235 of them the loop itself). Harmless rows (`tableHarmless`) are counted and kept |
| Roster drift | With `csh_intent_debug`, `LoadTable` warns once when the table's `# roster` count differs from the live stack |
| Measurement limit | Damage measured at skill 3, point blank, full-health non-player dummy; low-health branches are unexercised |
| Arena | `intent_sim/maps/SIMARENA.wad` from `make_arena.py`: one UDMF sector 8192x8192, ceiling 1024; linedefs wind clockwise |
| Label source | `tools/extract_intent.py` matches a hand list of damaging calls and misses PB's own (`PB_SkullAttack`) |

## Games

`CSH_Game.Id()`: Hexen and Heretic from `gameinfo.gametype`; each conversion by a class only it declares, held in a Name variable (`Loaded` takes any class: D4D's marker is a Service, Embers' a StaticEventHandler); else Doom. PB is `PB_Projectile` loaded. Research with citations into each conversion's pk3: `E:/tmp/gamesprop/<game>/facts.md`; the Doom 2016 family, Retribution and Golden Souls cite their archives in `game.txt` and `powerups.txt` (survey reports `E:/tmp/arc_d4a`, `E:/tmp/arc_d4b`). The weapon mods over Doom II follow `PDA_Presence.Game`'s order after every conversion, play Doom's maps (`Label` stays Doom, so Doom's themes follow) and cite their pk3s, byte-identical cuts of `Repos/` (research `E:/tmp/weaponmods/arcade/<key>.md`). Russian Overkill, Guncaster, Trailblazer and Painslayer fight Doom's monsters and read Doom's tables; MetaDoom, Hideous Destructor and Beautiful Doom replace them and read `metadoom`, `hd`, `bdoom`.

| Game | Detect by | Fists (`FistHit`) / heavy (`HeavyFist`) | Swing (`CleaveHit`, word) | Throw (`ThrowHit`) | Rewards (`CSH_Powers.OwnItem`) |
|---|---|---|---|---|---|
| Doom | default | `Fist` / `PowerStrength` | PB classes, KNIFE | PB classes | Doom classes |
| Brutal Doom v21 | `Shot_Gun2` (`BD21`; runs as Doom) | `MeleeStrike1`, `MeleeStrike2`, their Smash, Fatality and Realism forms (`Bd21Punch`) / `Melee_Attacks` with `PowerStrength` | axe `AxeAttack` family CLEAVE, chainsaw `SSawPuff` kin and `SawDamage*` SAW (`Bd21Swing`) | `Throwed*`, the fatality trophies, `HandGrenade` kin, `FragGrenadeExplosion` | Doom's item's replacement |
| LiTDoom | `MiseryDoomer` (`LitDoom`; runs as Doom; v21's paths through `Bd21Family`) | the jab `MeleeStrikeNormal`, `MeleeStrike2`, `MeleeStrike1Smash`, `MeleeStrike1Fatality`, skill 12's Realism twins, and the uppercut, a kick class thrown while `HeavyStrikeUpward` is held (`LitPunch`) / `Melee_Attacks` with `PowerStrength2` | knife `KnifePuff` kin KNIFE (also `quickknife` from any weapon), axe `AxePuffs` and `AxeAttack` kin CLEAVE, chainsaw v21's SAW (`LitSwing`) | v21's, `FakeGrenade`, the thrown knives, the vials, the hellfire burst, flares | its own: `LifeSphere` ... `HeavyArmor`; `BerserkPack`, since its fists read berserk as `PowerStrength2` |
| Brutal Doom Black Edition | `BEWeapon` (`BDBE`; runs as Doom) | `MeleeStrikeNormal`, `MeleeStrike1`, `MeleeStrike1Berserked`, `MeleeStrike1Fatality`, `MeleeStrikeSuperHook`, and `KickAttack`/`SuperKickAttack` thrown without `Kicking` (`BdbePunch`) / `PowerStrength` | machete `KnifeSwing`, `SuperKnifeSwing` MACHETE; chainsaw `SSawPuff` to `SSawPuff3` SAW (`BdbeSwing`) | `ThrowedBarrel`, `FragGranadeExplosionz` and its cooked `Self` twin | Doom's item's replacement |
| Project MSX | `msx_player` (`MSX`; runs as Doom) | `punch_impact`, the guns' bash `meleepuff` (`MsxPunch`) / the power punch `megapunch_lvl1` to `megapunch_MAX` and its `*_Blast` shockwaves (`MsxHeavy`) | none | `frag_grenade`, `pow_frag-l1` to `pow_frag-MAX` with a player source | Doom's item's replacement |
| Pandemonia | `PandInsWeapon` (`Pand`, Insurrection's weapons; runs as Doom) | the fist combo's jabs, `FistPuff` with `Pand_Fist` held (`PandFist`) / `FistPuffStrong` (berserk) | chainsaw `SawPuff` with `Pand_Chainsaw` held, SAW | none | Doom's item's replacement |
| Heretic | `GAME_Heretic` | `Staff` / `StaffPowered` | `Gauntlets`, GAUNTLET | none | artifacts, used on spend (`bInvBar`); menu `cshPowerListHeretic` |
| Hexen | `GAME_Hexen` | `FWeapFist` / third punch (`HammerPuff`) | axe, hammer, mace, CLEAVE | `HammerMissile`, `ThrowingBomb` | artifacts, used on spend; menu `cshPowerListHexen` |
| BlooM | `BlooMClass` | `Fist_`, `BeastHands` / `PowerStrength`, claws | `PitchFork`, SKEWER | `Dynamite`, `HandGrenade` | Doom's item's replacement (`Berserk_` morphs Caleb) |
| Doom 64: Unseen Evil | `D64UE_Player` | `D64UE_Weapon_Fists` / `PowerStrength` | none | none | Doom's item's replacement |
| Brutal Wolfenstein 7 | `DefaultBWgun` | `PunchInTheFace` / `PunchAttack2` | knife, axes, spear by class, BLADE | `ThrownAxe`, `HandGrenade2` | `MegaMedikit` ... `HeavyArmor` |
| Ashes 2063, Afterglow | `Ashesmap`; episode 2 `AshesBlueCard` | `crowdamage` with `Crowbar`, `Crowbar2`, `Lantern` / `bAltFire` | boot knife by name, KNIFE | `PipeBomb*` by name | stims, `Firstaid`, leather and metal armor; per episode |
| Total Chaos | `tc_player` | `ChaosDamage` with a blunt tool or shotgun butt / `bAltFire` | edged tools, SLASH | six throws by class | props dropped at the feet (`DropClass`) |
| Siren, Episode One | `Siren_BasePlayer` | none | `KnifeAttack`; kicks `KickAttack`, `FlyingKickAttack` (`KickHit`) | `FragGrenadeExplosion` | `SuperSyringe` ... `Helmet` |
| Doom 64 Retribution | `64Unmaker` | `64Fist : Fist` / `PowerStrength` | none | none | Doom's item's replacement |
| The Golden Souls | `ZGSPlayer` | `FistDMG` (`Fist_HitBox`) / none | none | none | Doom's item's replacement (`MedikitHeart`) |
| D4D | `D4ReplaceService` | `FistPuff` / `BerserkPuff`, `PowerStrength` | `ChainsawPuffDiagonal`, SAW | `D4FragGrenade`, `D4SyphonGrenade` | `D4Regeneration` ... `D4BlueArmor`, by name (its handler picks at random) |
| Embers of Armageddon, Eternal | `EOA_StaticEventHandler`; Eternal `EOAE_FragGrenadeProjectile` | `EOA_MeleePuff` / `EOA_BerserkFist`, `EOA_InfiniteBerserkFist` | Eternal's Hell Breaker `HammerStunProjectile`, HAMMER | `EOA_FragGrenadeProjectile`, `EOAE_FragGrenadeProjectile` | `EOA_MegaHealth` ... `EOA_LargeArmor`; the `EOA_AmmoCrate` prop (`DropClass`) |
| Titan | `Titan_Player` | `W00Puff`, `Meleepuff` / `D4_Fists` with `PowerStrength` | `W10puff`, SAW | `DBTGrenade05` | Doom's item's replacement |
| Death Foretold | `Doom4PlayerDMWeps` (after Titan) | `FistPuff`, `CoopFistPuff`, berserk puffs / `PowerD4Strength` | `ChainsawPuffDiagonal`, SAW | frags, `FragShrapnel`, syphon, tesla rocket, kinetic mine | `D4SoulSphere` ... `D4BlueArmor` |
| Argent | `ArgPlayer` | `ArgFistPuff` / `ArgFist` with `PowerStrength` | `ArgChainsawPuff`, SAW | `ArgFragGrenade` | `ArgSoulsphere` ... `ArgArmorBlue`; Doom's backpack |
| Zion | `Dumb4Player` | `MeleePuff` 'Melee', `SuperPunch` / `SuperPunch` | `ChainsawPuff`, SAW | `ThrownGrenade1` | `Dumb4SoulSphere` ... `Dumb4BlueArmor`; Berserk `DoomSphere`, BlurSphere `HasteSphere` |
| Doom 4 Vanilla | `D4V_Shotgun` | `DH_Fist : Fist` / `PowerStrength` | `DH_Chainsaw` 'Melee', SAW | none | Doom's item's replacement (`DH_Berserk`) |
| Russian Overkill | `ROPlayer` | `FistPuff`, `MartyPunchPuff` families, `TankExplosivePunch` family, by exact class / `BerserkerFist` in hand | `RazorPuff` SAW, `PorzygunPuff` MACE, `BoomJack` family CABER, `ExcalibatSwirlyDamage` BAT (the bolts are shots); kicks `MartyKickPuff` family, `MartyNullPuff` | sticky bombs, dumbbells, `TankRock`, Alosha's revolver, satchels, `CRT` | `SupremeHp` ... `AssaultShield`; Berserk's spot is upgrades, so `REDsphere`; INVULN `ShieldSphere` |
| Guncaster | `Guncaster` | `PawnchPuff`, `PowerPunchPuff`, `DeadmakerPunchPuff`, `DeadmakerSwipePuff`, `ZscriptPowerPunch` kin, Skypunch's `Magic*CloseCombat`, `MeteorfistImpact` / `DergfistSupreme`, `PowerBerserkDamage` | `BrimstonePuff` BLADE, `ThreadcutterKnife1` kin KNIFE; kicks `ZscriptKick`, `GCKickPuff` kin on +zoom | TNT, Eyepatch sticks and mines, thrown barrels and pods, propane | `Soulsphere2` ... `AssaultArmor`; `Berserk2` used on spend; OVERDRIVE `QuadDamage`, INVULN `InvulnerabilitySphere2` |
| Trailblazer | `Trailblazer` | `PunchCracker` (+zoom from any weapon) / `FlamePunchCracker` | `MacheteSharedPuff` kin, MACHETE | `MacheterangProjectile` kin, spikebombs | `SoulsphereItem` ... `BodyArmor`; OVERDRIVE `QuadDamageItem`, INVULN `InvulsphereItem`, ADRENALINE `BlazingsphereItem` |
| Painslayer | `PK_PainkillerPlayer` | none | `PK_PainkillerPuff`, BLADE (the flung Killer is a shot) | none | `PK_GoldSoul` ... `PK_GoldArmor`; Medikit keeps Doom's; INVULN `PK_Pentagram` |
| MetaDoom | `MetaDoomPlayer` | `MetaMeleePuff`, `MetaBerserkPuff` (metadoom_melee) / berserk puff, fists, timer | `MetaAxePuff` CLEAVE, `MetaChainsawMeleePuff` and the chainsaw's `A_Saw` SAW | inventory throwables, dog bombs, Soul Cube | `MetaSoulsphere` ... `MetaBlueArmor`; OVERDRIVE `MetaQuadDamage`, INVULN `MetaInvulnerabilitySphere`, ADRENALINE `MetaHasteSphere` |
| Hideous Destructor | `HDPlayerPawn` | `HDFist` in hand: the player as inflictor, `bashing`/`jointlock`, and `HDFistPuncher` / `HDZerk` past its cool-off | `Lumberjack` `cutting`, SAW; kick `kickchecker` on +use | a gun thrown out of every hand (an unowned `Weapon`) | carried items; the spheres keep Doom's |
| Beautiful Doom | `BD_WeaponPickupControl` | fist puffs of all three sets and the shotgun stock, by exact class / `PowerStrength`, Modern heavy and uppercut | `BD_ChainsawPuff`, `BD_ModernsawPuff`, SAW; kicks `BD_KickPuff` kin on +user1 | none | Doom's item's replacement (`BD_Berserk`) |

- Brutal Doom v21 (`CSH_Game.BD21`, by `Shot_Gun2`, its slug shotgun, which no other archive declares: v22, the Call of Doom builds and Schism share its `BrutalWeapon` base) runs as Doom and reads its own measured tables, `csh_attacks_bd21.txt` and `csh_projectiles_bd21.txt` (`TableKey`; roster `intent_sim/rosters/bd21.txt`, 27 classes from 8 census passes; 169 rows, review `E:/tmp/sim3_tables/REVIEW_bd21.md`; installed 2026-12-19 at the user's word). Research with citations: `E:/tmp/weaponmods/arcade/bd21.md`. Every melee hit is a projectile, so `StyleMoveFlags` asks `CleaveHit`, `ThrowHit` and `MisnamedMove` for it as for a game of its own. Platinum's paths hold where the classes match: the KickAttack family, `kickem`, `AirKickAttack` air kicks, `SlideAttack` and `BerserkSlide` (`SlideHit`); `Sliding` reads the weapon layer's KICK frame L or later on the floor, since the slide takes `Kicking` on its first frame. `MisnamedMove` keeps its Kick-typed vehicle crashes (`HitSides` kin), treads (`TnkTreadsDamage` kin), launcher grenade (`GrenadeMissile`) and the execution puppet's kick out of KICK. Finishers: `Fatality` punches by type; the ground execution, an `A_Die("Vanish")` while the player holds an `ExecuteDowned*` token (`CSH_Finishers.Executioner`); the stealth kill, the victim exploding itself as `Melee`. Its crawling `Dying*` actors are no monsters, so a curbstomp scores no kill. The hand grenade's blast is `Shrapnel`, BLAST in `WeaponTypes`. Names: `tools/names/bd21.tsv` (`TESTED`, `Bd21Monster`).
- LiTDoom 0.5 Beta (`Mods/LiTDoom/LiTDOOM 0.5 Beta.pk3`; `CSH_Game.LitDoom`, by `MiseryDoomer`, its Survivalist class, which no other archive declares; it also declares v21's `BrutalWeapon`, `Doomer2` and `TacticalDoomer`) is Brutal Doom v21 Gold with its own weapons, items and the XV117 Monster Expansion. It runs as Doom. Research with citations: `E:/tmp/weaponmods/arcade/litdoom.md` (section 10 checks every v21 path). `CSH_Game.Bd21Family` (v21 or LiTDoom) carries the paths that hold there: kicks, air kicks, the slide by the KICK frame, `kickem`, the meat shield and MEAT MISSILE, the `Vanish` ground execution, the self-exploding stealth kill, the `Throwed*` throws, v21's misnamed kicks. Its own: punches by class with the uppercut's kick classes held as a punch (`LitUppercut`, kept out of KICK by `MisnamedMove`); berserk is `PowerStrength2 : PowerStrength`, found as a subclass (`HeavyFist`); the combat knife is KNIFE, its quick slash `quickknife` (`KnifeCommand`), and its thrown knives THROWN with no cancel; the crawling `Dying*` bodies are friendly monsters (`Crawler`); imps, civilian zombies and Nazis take the stealth kill as `A_Die("Stealthy")`, the player given their `SK*` token first (`Finisher`, `CSH_Finishers.Executioner` with `stealth`); the claymore blast names no source, so a game of one player gets it (`Credited`, `LonePlayer`); sentry gun and Sentrybot kills are the player's by `FriendPlayer`, though the Sentrybot flickers `FRIENDLY` (`MinionOwner`); ACID adds the acid vial's `Acid` and the stab's `Poison` (`WeaponTypes`); rewards are its own items (`CSH_Powers.OwnItem`). Tables `csh_attacks_litdoom.txt`/`csh_projectiles_litdoom.txt` (`TableKey` "litdoom"; roster `intent_sim/rosters/litdoom.txt`, 116 classes from the census and the research; 723 rows, 114 classes; review `E:/tmp/sim3_tables/REVIEW_litdoom.md`). Names: `tools/names/litdoom.tsv` (`TESTED`, `LitDoomMonster`). Left as LiTDoom runs them: Survival Instinct pulses a `PowerTimeFreezer` while the arcade's timers run at the normal rate; the civilian zombies', Nazis' and chaingunners' ground executions end with no death; the stab's poison ticks carry no inflictor, so they score the kill alone.
- Brutal Doom Black Edition 3.37 (`CSH_Game.BDBE`, by `BEWeapon`, its weapon base, which only 3.37 and 3.38 declare) runs as Doom and reads its own measured tables, `csh_attacks_bdbe.txt` and `csh_projectiles_bdbe.txt` (`TableKey`; roster `intent_sim/rosters/bdbe.txt`, 18 classes; 163 rows, review `E:/tmp/sim3_tables/REVIEW_bdbe.md`; installed 2026-12-19 at the user's word). Research with citations: `E:/tmp/weaponmods/arcade/bdbe.md`; its moves: punches by class, and `KickAttack`/`SuperKickAttack` without the `Kicking` token kickem's script 301 gives (the fists' Alt-fire and qmelee punch through them; `MisnamedMove` keeps them out of KICK); the combo kicks' `MeleePuff` (`KickHit`); air kicks `AirKickAttack` kin; no slide; kick `kickem`, quick punch `qmelee` (`QuickPunch`); the glory kill, `GloryKillPuff`'s `GloryKill`, is an execution (`Finisher`). Its stealth kill scores as the punch's kill: the death state's `A_Die("Stealthy")` meets a body Die has made unshootable (`p_interaction.cpp:385`, `:743`). Names: `tools/names/bdbe.tsv` (`TESTED`, `BdbeMonster`). Proof: gameprobe gp_direct, 12 hits (`E:/tmp/gp_bdbedir1-4.log`).
- Project MSX 0.2a with Project Malice Update 5 (`CSH_Game.MSX`, by `msx_player`; `CSH_Game.Malice`, by `PMMonsterBase`, Malice's monster base, a randomizer that loads in any game) runs as Doom. Its tables `csh_attacks_msx.txt` and `csh_projectiles_msx.txt` were measured with Malice, whose spawners fill every Doom slot (`TableKey` "msx"; roster `intent_sim/rosters/msx.txt`, 84 classes; 470 rows; review `E:/tmp/sim3_tables/REVIEW_msx.md`; installed 2026-12-19 under the user's pre-approval). Research: `E:/tmp/weaponmods/arcade/msx.md`. Its evade holds `EvadingPlayer` 20 tics (`Dashed`; no key of its own, so SKILLS says it in a TEXT line); no kick, slide or blade. `MisnamedMove` keeps Malice's `PM_WhiplashKnife`, `PM_InfestedThrownMaggots` and `PM_HSpawnThrownChunk`, the player's only off the MAX punch's reflection, out of KNIFE and THROWN. Elements: BLAST `frag_explosion`, `SlugImpact`, `concussion_blast` (Classify reads "concuss" as BLAST). Names: `tools/names/malice.tsv` (`TESTED`, `MaliceMonster`), Malice's untagged maggots, swarms, mimics and sleeping horrorspawn; its garbled Tags ("V?ID F??AT?R") stay, the author's. Proof: gameprobe `E:/tmp/gp_msxdir1.log` (6 direct hits, 8 guns scoring; the probe now levels the aim each shot).
- Pandemonia 2.5.4.2 with Anarchy Weapons and Monsters, Insurrection and Renovation, as `roms/Doom - Pandemonia.zdl` loads them on GZDoom 4.12.2 (UZDoom 5 rejects `PandZS/Menu/MonsterMenus.txt:43`, an implicit `class<Actor>` to `class<PandMonster>` push). `CSH_Game.Pand` (`PandInsWeapon`) is the player's side, `CSH_Game.PandMonsters` (`PandMonster`) the monsters' in any game. Tables `csh_attacks_pand.txt`/`csh_projectiles_pand.txt` (`TableKey` "pand"): its spawners pick by a Game Level that rises per map, so the roster is the 170 classes the research reached, not an arena census (`intent_sim/rosters/pand.txt`; 882 rows, 167 classes; review `E:/tmp/sim3_tables/REVIEW_pand.md`; installed 2026-12-19 under the user's pre-approval). Research: `E:/tmp/weaponmods/arcade/pand.md`. The fist combo's third hit, the `Kick` label's chain, is a KICK (`PandFist`, `KickHit` with its `source`); citation only, the probe taps fire. Elements: FIRE `Fire|AbyssFire`, ELEC `Plasma`, ACID `Plague|Poison` (`OwnType` reads `Plague` in this game), BLAST `Explosive`. Insurrection colors its weapons' Tags at spawn (`PandIZS/BaseActors.txt:162`), so `CSH_Loadout` strips them (`CSH_ModKill.Plain`). Names: `tools/names/pand.tsv` (`SpiderOmegaSparkFake`). Proof: `E:/tmp/gp_panddir1.log`.
- After Doom v8 (`Mods/After Doom/After-Doom-v8.pk3`; `CSH_Game.AfterDoom`, by `SinReIncarnate`, which only After Doom's archives declare: v8, v5.3 and the Compendionium's volume C) is a map set, MAP33-MAP41 and MAP39B, with 126 monster classes of its own placed by editor number beside the stack's. It runs as Doom. Under PB it reads `csh_attacks_afterdoom.txt` and `csh_projectiles_afterdoom.txt` (`TableKey`), PB's rows plus its monsters' measured with After Doom loaded first; without PB it reads Doom's tables, which hold no rows for its monsters. `tools/names/afterdoom.tsv` names the 35 without a Tag and corrects misleading ones (`Thamuz` inherits "Cyberdemon"; `SinIncarnate` is tagged "the Icon of Sin"). Loaded first, as its profile does, it takes `ZombieScientist`, `FemaleScientist`, `AracnorbQueen` and `Director` from PB and the Ultimate Monster Pack, whose copies the engine renames `Name@archive@path`; `CSH_Species.NameOf` names a renamed class by the part before the "@". Its four Icon of Sin forms are 3D models whose sprites are blank placeholders: the arcade gives them no picture, and the PDA draws their model's outline (its MODELDEF reader takes a quoted Path with spaces, "models/Icon of Sin"). Proof: `E:/tmp/afterdoom/run.ps1` (probe `E:/tmp/afterdoom/probe`, `adp_names`, `adp_live`, `adp_dump`) ran every map on the PB stack with each monster killed by the player and the map exited, 0 aborts (2026-12-28).
- Project Brutality Extended (PBX, `Mods/Project Brutality Extended/pbx-*.pk3`, user 2026-12-31: "make arcade compatible with PBX") is a PB add-on, no game of its own: `PB()` holds and PB's tables serve, since it adds no monsters. It needs a PB with the add-on equipment slots (PB 958633162, 2026-12-23). Its `PBX_ChainsawEdited` saws with `PB_SawAttack` and slashes with `ZerkSwing`/`SawSwing` (Chainsaw_Edit.dec:283, :887), so `SawPart` takes it as PB's chainsaw: SAW, SLASH, RIP AND TEAR. Its shoulder cannon `PBX_ShoulderCannon`, given only without GloryKills, keeps its readiness in fields, so FLAME BELCH and ICE BOMB come from its own overlay layers appearing, 51 and 69 with the cannon as caller (`CSH_ScoreHandler.CannonFiring`; Zscript/Items/ShoulderCannon.zs); SKILLS lists SHOULDER CANNON with both pages while one can be had (`CSH_SkillsGuide.CannonEntries`: bit 2 of `PBX_SPAWN_FLAGS_ITEMS` clear or `PBX_CVAR_SC_START`). `Nuke` (its nuke launcher) is BLAST, `IceShatter` (a frozen monster bursting) ICE. Its grenades are `PBX_Thrown*Grenade` and score THROWN by name (`StyleMoveFlags`). Proof 2026-12-31: `E:/tmp/pbx/gprun.ps1` with `E:/tmp/pbx/gameprobe` fired all 61 slotted weapons with no VM abort; `sawprobe` SawPart 0 to 1/2 with the PBX saw held (PB_Chainsaw on PB alone unchanged); `skprobe` one callout per firing and the SKILLS group, none of either without PBX.
- Project Brutality's chainsaw (user, 2026-12-21): `CSH_Game.SawPart` tells its teeth (A_Saw through `SSawPuff2`/`SSawPuff3`), and its alt-fire slashes (`ZerkSwing`, `SawSwing`), with `PB_Chainsaw` in hand since those puffs and swings are shared; its sawed-off quick shot (`SAW.dec` `SSGFlash`) is reached by nothing in PB, so SAW SHOT was removed (user, 2026-12-21). Teeth and slashes are the swing state, `CSH_KNIFE`, worded SAW and SLASH (`CleaveWord`, `StyleMoveFlags`); the `csh_saw_ripandtear`th kill by the teeth in one rev is `CSH_MK_RIPANDTEAR` (RIP AND TEAR, `csh_style_ripandtear`), a rev ending after `csh_saw_rev_gap` tics with no saw hit (`TrackSaw`). Proof: `E:/tmp/sawtest/wcap.ps1` with `E:/tmp/sawtest/probe`.
- Brutal Doom's own moves (2026-12-19): v21's stealth kill is `CSH_FIN_STEALTH` (STEALTH KILL, `csh_gk_stealth` over `csh_gk_score`), as is Platinum's on its chaingunner and Ubersoldat (`CSH_Game.Finisher`); v21's crawling `Dying*` bodies finished by your kick pay CURBSTOMP (`CSH_Game.Crawler`, `Curbstomped`), as do PB's dying bodies (every class with `Dying` in its name or starting `Brutalized`, monsters among them; since 2026-12-31, user: "can we extend that functionality to PB?"); a monster's hit on the held `MeatShield` pays HUMAN SHIELD (`ShieldBody`, `Shielding`, `ShieldBlocked`, up to `csh_style_humanshield_max` a body); `CSH_ModKill` names SHIELD KILL (a kill while holding a body), MEAT MISSILE (`ThrowedZman` kin, or a head box one struck, marked `csh_BodyMark`: v21's head boxes pass a blow on as themselves, `Head_Sys.txt:1-41`), and Platinum's BACKSMACK (`CSH_Game.Backsmack`, stamped `csh_Brain.backsmackTic`), UPPERCUT (`MeleeAttackUppercut`) and ROADKILL (a `VehBase` as its own inflictor; `CSH_Game.Credited` gives a vehicle's blows to the nearest player within its reach, the driver held at the seat); Platinum's landing `FootstepStrong` is GOOMBA STOMP. Platinum's ground executions, fatalities, curbstomps and meat shield are unreachable in its code. Probe `E:/tmp/arc19/run.ps1 -Game bd21|bdp`, each trial with a control.
- Slides (`CSH_Game.Sliding`): PB by `CanSlideKick` or `IsSlideKicking`; Brutal Doom Platinum 4 (`BDP`, detected by `MeleeAttackSlide`, runs as Doom) by `Kicking` with `IsCrouching`; Brutal Wolfenstein by the weapon layer's `SLKC` sprite, the only state that shows it (`DefaultWeapon.txt:232-380`; `SlideExecute` is taken on the slide's first tic). Dashes (`CSH_Game.Dashed`, `DashCommand`): PB by `PlayerDashed`; D4D by its dash overlay (layer 20010) in `Overlay.Dashing` or `Overlay.DashWait`; Embers Eternal by `PowerDash`. Brutal Doom Platinum's `+user3` is Dual Wield.
- The Doom 2016 games' quick melee punches from any weapon (`CSH_Game.QuickPunch`): `FistHit` takes their puffs, and the CANCELS KEYS row names it PUNCH. Their glory kills score as executions and their chainsaw kills as `CSH_FIN_SAW`, an execution with its own callout SAW GLORY KILL! (`CSH_Game.Finisher`, through `CSH_Finishers.Classify`; user, 2026-12-15 and 2026-12-16), and GLORY KILLS shows its scoring page there (`CSH_Game.GloryKills`).
- Zion's monsters carry a `Pain.Stun` of their own (an `IsStunned` token, 35 frames of 5 tics); `Cancel_Controller.initStun` staggers every monster through `Pain`, so it never enters one.
- `CSH_Game.OwnsMoves` (Siren, Total Chaos) stops `StyleMoveFlags`' name rules after the game's own tests: Siren's flamethrower fires `Flamesthrown`, Total Chaos's monsters throw `BottleThrownAi`.
- A game whose scripts hand out weapons in no slot (Total Chaos) gives `tools/names/<game>_weapons.tsv` a third column, the slot; `CSH_GameNames.WeaponList` publishes them through `CSH_ThemeHandler` as `csh_game_weapons` for the PDA's ARMORY, and the PDA withholds loadouts there.
- Monster names and weapon words for the conversions without Tags: `tools/names/<game>.tsv` and `<game>_weapons.tsv`, generated by `tools/make_game_names.py` into `CSH_GameNames` (a game's function stem names no class of that game: `ROWeapon`, `GuncasterWeapon`, `MetaDoomWeapon`, `HDWeapon` and `PainMonster` are theirs); Hideous Destructor's hostile operators tag themselves Anonymous (`mob_operator.zs:140-145`), so `hd.tsv` names every one; Titan's, Retribution's and Golden Souls' tables name their untagged roster classes (`intent_sim/rosters/<game>.txt`). `CSH_Species.NameOf` reads the table before the Tag, so a row also corrects an inherited Tag that misnames a class: D4D's spectres read Pinky, Argent's `ArgSpectre` and Golden Souls' `Bloodfiend` and `Lurker` read Demon. Brutal Wolfenstein's and Total Chaos's tables are their whole roster (`CSH_GameNames.Roster`): `CSH_Species.Enemy` scores no kill outside them, since both flag props as monsters, so a roster table lists tagged monsters too (Brutal Wolfenstein's Doom monsters, `BWArchvile` and the rest, added 2026-12-16: their kills scored nothing before). Brutal Doom Platinum runs as Doom, so its table (`tools/names/bdp.tsv`: evil marines, tanks) is picked by `CSH_Game.BDP()` (`TESTED` in the generator) and passed over when it lacks the class.
- Night vision beyond `PowerLightAmp`: `CSH_Game.NightPower` (`PowerInfrared64`, `PowerNightVision`). The Torch of Hexen and Heretic is no vision device.
- `CSH_Game.Transit`: Doom 64: Unseen Evil's `64UEMID*` and `64UECREDITS` maps and Retribution's `MAP00` and `INTER01`-`INTER14` show no title card.
- Hub: `CarryBank` writes `CSH_BankCarry` when the exit stays in the hub; `TakeBank` restores it at `WorldLoaded`, after `FinishTravel` (`g_level.cpp:1475`). Hexen, Afterglow and Total Chaos have hubs.
- The reward menu lists Doom's names in every conversion (`IfGame` tells only IWAD games apart); the callout names the game's own item.
- Siren needs `Mods/Siren/siren_uzdoom5.pk3` directly after it on 4.14 and UZDoom 5 (its `PDAMenuHandler.zc:99-100` fails there; source `Addons/CUSTOM/siren_uzdoom5`); alone it loads on GZDoom 4.12.2. The arcade's headshot switch is `csh_headshots_enabled`: Siren declares `csh_headshot_enabled`, inherited from Critical Shots.
- The weapon mods (user, 2026-12-19): a game with several swings tells their words apart by the hit's inflictor (`CleaveWord(inflictor)`, through `Cancel_Controller.KnifeWord` and `CSH_ShotStates.SwingWord`); each word with art of its own shows that art, `csh_<word>.png`, in every game that swings it (Hexen's CLEAVE and Brutal Wolfenstein's BLADE too; any other word shows KNIFE): MACE, CABER, BAT and SAW in Russian Overkill, BLADE and KNIFE in Guncaster, MACHETE in Trailblazer, BLADE in Painslayer, CLEAVE and SAW in MetaDoom, SAW in Hideous Destructor and Beautiful Doom (`CSH_Game.SwingWords` lists them for the SKILLS Moves row). Skypunch and Rachmaninov's Punch, Beautiful Doom's shotgun stock are fists. Guncaster's automatic uppercut and Darkpath telefrag score as plain kills. `CSH_Game.MisnamedMove` keeps Guncaster's TNT blasts after a kick (`DynamiteBerserkKick` kin) out of the name rules' KICK, in `StyleMoveFlags` and `MeleeMove`. `CSH_Game.PawnStrike` keeps hits that strike as the player (MetaDoom's BFG and Tesla zaps, Guncaster's Sigil and Drain, Painslayer's Steps of Thunder) out of `SwingHit` and BACKSTAB. A carried weapon striking as itself reaches the hooks as its owner (`CSH_HitLocation.Striker`): Hideous Destructor's Lumberjack. Guncaster's Goomba stomp and Apocalypse strike with the pawn as the inflictor and the pawn's own target, the last monster that hurt the player, as the source; `CSH_Game.Credited` counts them for the player (`csh_Brain.ModifyDamage`, `WorldThingDamaged`), so they score and their kills are the player's.
- Hideous Destructor's bleed-out (`CSH_Game.BleedOut`: type `bleedout`, the victim its own inflictor) scores by its kill alone (`csh_Brain.ModifyDamage` returns). A wound bleeds with the source of whoever opened it (`wounds.zs:31`, `:290`), so the lethal tick's source is the slayer, a monster's wound included (an infight); with the source gone, as `hd_nokillcount` leaves a player's lethal blow (`mob_damage.zs:92-99`), the kill goes to `csh_Brain.woundedBy`, the last player whose damage reached it. A player's bleed-out is a plain kill: its value, no chain multiplier, style, element or champion bonus (`WorldThingDied`). The Realistic and Hardcore presets set `hd_nokillcount` (`keyconf.txt:101-102`), so there every killing blow loses its source and scores no shot state (`ModifyDamage` returns at a null source); `SlayerOf` still credits the kill through the bullet's `target`.
- Read through each mod's own rule (user, 2026-12-19, two rounds): Russian Overkill's double jump through its `BlastJumpActor` (BLAST JUMP) and its named combos through their trigger items (COMBO), Guncaster's Goomba stomp through `gotSatOn` (GOOMBA STOMP), Painslayer's stake pin (PINNED), freezer (SHATTER), Demon Morph (DEMON) and named combos by class (COMBO), MetaDoom's meathook (MEATHOOK), Trailblazer's returning Macheterang (BOOMERANG); see Style. Left for the user's next round: Russian Overkill's jet thrusters, Trailblazer's double jump and jetpack, Guncaster's dash kick, glide, Zoom+Crouch stomp and ground pound, Hideous Destructor's grenades as THROWN (their fragments `HDB_frag` carry no grenade; they count as BLAST), its knockdowns, time-freeze kills, Beautiful Doom's saw deaths.
- Elements of the weapon mods: each mod's own damage types in that game alone (`CSH_Elements.OwnType`): Hideous Destructor `hot` FIRE and `cold` ICE, Guncaster `Matriarch`, `Propane`, `Baaah` BLAST and `Tiberium`, `BlueTiberium` ACID, Trailblazer `Patriarch` BLAST and `Radiator` ACID, Russian Overkill `Superweapon` BLAST and `Gas` ACID. `CSH_Elements.ByHit`: Hideous Destructor's blast fragments (`HDB_frag` kin) are BLAST, and in the seven weapon mods untyped radius damage (`'None'` with `DMG_EXPLOSION`) is BLAST; Doom, PB and every other game keep theirs. `csh_debug_elements` adds `by hit (<inflictor>) -> <element>` to its line when the hit supplies the element.
- Statuses that hurt as the player: Russian Overkill's, Trailblazer's and Guncaster's affliction effects (`ROAfflictionEffectBase`, `TBAfflictionEffectBase`, `GCAfflictionEffectBase`, `CSH_Game.StatusTick`) score by element alone, as Meteor Smash's do: `csh_Brain.ModifyDamage` returns before scoring, and `WorldThingDamaged` counts their element and credits their kill. `csh_debug_elements` prints `csh status:` for each tick.
- Painslayer removes a demon form's victim in its own `WorldThingDied` (`pk_events.zs:360-373`, `pk_systems.zs:468-483`, `pk_main.zs:261-307`), so in Painslayer `CSH_ScoreHandler` takes Order -1 at `OnRegister` and runs before it (VkDoom `events.cpp:279-300`); before this, those kills counted for nothing.
- Minions (user, 2026-12-19): in the seven weapon mods, a kill by a friendly actor whose `FriendPlayer` or master chain names a player (`CSH_Game.MinionOwner`: Russian Overkill's Warpocalypse tank and its turrets, Guncaster's Draugh) is that player's plain kill, as a bleed-out is. MetaDoom has no living minion (its dogs become weapons and bombs); Russian Overkill's Domination converts and Guncaster's sheep, Spirit Cannon and void army carry neither pointer: the sheep and the cannon strike as the player already, the converts' kills stay infights.
- Night vision in the weapon mods: Hideous Destructor's goggles by their `VisorLight`, whose `args[3]` HD sets to 256 while worn (`CSH_Loadout.HdGoggles`, `liteamp.zs:274-302`), at every `hd_nv`; Guncaster's Dergovision (`PowerVeilvision`) earns nothing (user, 2026-12-19).
- Engines: Russian Overkill loads on GZDoom 4.13.1 and later and on UZDoom, Guncaster on GZDoom 4.14.0 and later and on UZDoom; neither loads on GZDoom 4.12.2 or VKDoom (their own errors; `engine_matrix.py --before <pk3>`, 2026-12-19).
- Engines: Brutal Wolfenstein and both Ashes episodes compile clean with the arcade on UZDoom 5.0.3, which their launcher profiles name since 2026-12-10 (the player adds the arcade to them). Saves from 4.11.3 may refuse to load.

### Adding a game

Questions that decide the work, answered from the game's own DECORATE/ZScript before any code:

| Question | Where it lands |
|---|---|
| How is it told apart? `gameinfo.gametype`, or a class only it declares, checked against every archive under `Mods/` and `Addons/` | `CSH_Game.Id()`, a new `CSH_GAME_*` value, `Label`, `TableKey` |
| Does it replace `BulletPuff`? A puff's DamageType overrides `'Melee'`/`'Hitscan'` (`p_map.cpp:4776`) | `FistHit`, by damage type or by puff (`inflictor`) |
| Which weapons are fists, swings, kicks and throws, and by class or by damage type; which command throws the quick melee, and whether it punches | `FistHit`, `HeavyFist`, `CleaveHit`, `KickHit`, `ThrowHit`, `CleaveWord`, `OwnsMoves`, `KnifeCommand`, `QuickPunch` |
| Does the player slide or dash, what does the slide's hit deal, and what marks the slide or dash while it lasts (a token, the player's height, a weapon sprite, an overlay's state) | `SlideHit`, `Sliding`, `Dashed`, `Kicks`, `Slides`, `KickCommand`, `SlideMove`, `DashCommand` |
| Does it execute monsters of its own (glory kills, chainsaw kills), and what are the damage type, inflictor and victim at the killing blow | `CSH_Game.Finisher`, `GloryKills` |
| Do its copies of Doom classes inherit Doom's (BlooM's `Fist_`, every D64UE monster do not) | every Doom class test, the headshot blacklist in `profiles.txt` |
| Do monsters and weapons carry a Tag, and does an inherited one misname a class | when not, or when it does, `tools/names/<game>.tsv` and `make_game_names.py`; a roster game when props carry monster flags |
| Intermissions and hubs | `CarryBank`/`TakeBank` in `score.txt`; `CSH_Game.Transit` for maps without play |
| Powerups to bank | `CSH_Powers.OwnItem`; a menu list under `IfGame` for an IWAD game |
| Light amp and weapon tags | `CSH_Game.NightPower`, `CSH_Loadout.NightVision`, `CSH_Loadout.WeaponWord` |
| Does a hit strike as the player itself (the inflictor is the source), or as the pawn with another source | `CSH_Game.PawnStrike`, `CSH_Game.Credited` |
| Does a class name misname a move (a blast named like a kick) | `CSH_Game.MisnamedMove` |
| Does a status or wound hurt as the player, or kill later with no source | `CSH_Game.StatusTick`, `BleedOut` and `csh_Brain.woundedBy` |
| Which command punches | `CSH_Game.PunchCommand` |
| Its own elemental damage types, untyped blasts, fragments | `CSH_Elements.OwnType`, `WeaponTypes`, `ByHit` |
| Kills worth a word of their own, minions | `CSH_ModKill`, `CSH_ElemKill`, `CSH_Game.MinionOwner`; art in `make_callouts.py` |
| Its own quad damage, invulnerability and haste | `CSH_Powers.OwnItem` rows for `CSH_PWR_DAMAGE`, `INVULN`, `SPEED` |
| Player copy | `skillsguide.txt` (`Moves`, `Fists`, `CancelKeys`, `StyleKeys`, `PageGlory`) |
| Which theme it wears on Follows Theme | a theme's `theme.for` naming its `CSH_Game.Label()` |
| A cvar it declares that the arcade also declares | rename the arcade's (a duplicate is a fatal load error) |

Measured tables come from `intent_sim`: stage a folder, `build_manifest.py --only`, `run_sim.sh` with `IWAD`/`PACKS`/`MOD` (and `EXE` for another engine), `make_table.py --no-corpus --projectiles <file>`. `intent_sim/run_batch.sh /e/tmp/sim_batch/all.txt` runs every game's sweep. Add the files to `CSH_Game.AttackTable`/`ProjectileTable`.

Live proof: `E:/tmp/gameprobe_run.ps1 -Iwad <wad> -Extra <pk3;...> -Pawn <class>` loads `E:/tmp/gameprobe` (a probe that spawns monsters from `gp_pool` and prints scoring lines). Its `csh_selftest 1` runs only with `Addons/CUSTOM/joshs_arcade_doom_dev` loaded after the arcade. Compile every game with `E:/tmp/arc_compile.sh all`.

### Not supported

| Game | Why |
|---|---|
| Doom III | out of scope |
| Age of Hell | fails to start on 4.12.2 and 5.0.3 |
| Blade of Agony 3.1 | its own IWAD, which warns that any PWAD breaks the game; it compiles on UZDoom 5 only with `Mods/Wolfenstein - Blade of Agony/boa_uzdoom_compat.pk3` |
| Sonic: Lock & Load | ships its own score handler and style system |

Plutonia, TNT and Legacy of Rust run as Doom; on UZDoom 5 Legacy of Rust's monsters and weapons are the engine's tagged `ID24*` classes.

## Themes

A theme is a Service (`csh_classes/themeservice.txt`): any Service that answers `GetStringUI("theme.name")` offers one, the arcade's own included (`CSH_ThemeFacet` "Facet", `CSH_ThemeGhost` "Ghost", `CSH_ThemePraetor` "Praetor", each after the PDA theme of its name; Doom is the arcade's default, as BARE-ASS IN HELL is the PDA's); Grimoire (Hexen, Heretic), Charnel (BlooM) and the other game themes ship in `../arcade_themes` (`arcade_themes.pk3`), the authors' example module, so without it those games wear Doom's. Services answer in ui scope only (`engine/service.zs`), so `CSH_ThemeHandler.UiTick` resolves the worn theme when the choice, `pda_skin` or the game changes and publishes its roles to `csh_theme_active`; every `CSH_Theme` reader parses that cvar (`CSH_Theme.Role`), in any scope. Choice: `csh_theme_choice` by name, default `"Doom"` (user, 2026-12-30: Follows Theme off), set by the `CshTheme` menu row (`OptionMenuItemCshTheme`) or the PDA's UI tab (`CSH_Service` answers `"themes"`). Follows Theme (`""`, `CSH_ThemeRegistry.Follows`): the theme whose `theme.skin` names `pda_skin` while a loaded Service offers that skin (`SkinOffered`: a stale `pda_skin` leaves the PDA on its default), then the one whose `theme.for` names `CSH_Game.Label()`, else Doom. A `csh_theme_choice` no loaded theme answers to follows the same way. Themes list in `CSH_ThemeRegistry.Rank` order after Follows Theme and Doom, the PDA's order (the user's, 2026-12-21), then any other by name. A Service that answers a request with the request's own text answers nothing (`CSH_ThemeRegistry.Ask`): D4D's `D4ReplaceService` echoes every request it does not know.

The contract for authors (requests, roles, art names, rules): `../arcade_themes/DEVELOPING.md`; a change to a request or role changes there in the same edit. Where the arcade reads each role:

| Role | Value | Read by |
|---|---|---|
| `set` | art folder under `graphics/callouts/`, `comic/`, `cshicon/`, `panels/` | `Set`, `Art`, `Panel` |
| `hud` | FONTDEFS face | `Hud` |
| `title` | `hud` puts the map title in the HUD face; unset keeps BIGFONT | `Title` |
| `ink.white`, `ink.gold`, `ink.gray`, `ink.red` | TEXTCOLO range names | `Ink` |
| `decode` | `figures` or `type` | `Decode` |
| `motion` | `glitch` | `CSH_Effect_Callout_GFX.Init` |
| `ring` | `hot,mid,cool` as RRGGBB | `RingColor` |
| `wash` | RRGGBB | `SlowWash` |
| `bracket` | `perfect,cancel` as RRGGBB | `Bracket` |
| `panels` | `1` when the set ships `cshstrip.png` | `Panel` |
| `words` | `file:WORD,...`: the callouts whose art reads another word, by file name without `.png`; the renderer's `WORDS` without the `!` (`tools/theme_plugin.py` `check_words`, run by `make_callouts.py`) | `Word`, through `CSH_ShotStates.Word` for the SKILLS pages |

Every set is drawn by a renderer with the hooks in `tools/theme_plugin.py`: the arcade's own under `tools/themes/` (`BUILTIN`), a module's under its own `tools/themes/`. Ghost and Praetor are worn on Follows Theme while the PDA wears GHOST or PRAETOR, Facet while it wears FACET and in Siren, Praetor also in the seven Doom 2016 games (`theme.for` `D4D,Embers,Death Foretold,Titan,Argent,Zion,D4V`); Retribution and Golden Souls wear Doom's. The module's themes by their game's `theme.for`: Grimoire (Hexen, Heretic), Charnel (BlooM), Castle (Brutal Wolfenstein), Wasteland (Ashes), Decay (Total Chaos); Grimoire, Charnel, Castle and Wasteland also while the PDA wears the theme of that name.

The arcade's own themes; the game themes are in `../arcade_themes`:

| Role | Doom | Facet | Ghost | Praetor | Applied in |
|---|---|---|---|---|---|
| Callouts | `graphics/*.png` | `graphics/callouts/facet/` | `graphics/callouts/ghost/` | `graphics/callouts/praetor/` | `CSH_Theme.Art`: `CSH_Effect_Callout_GFX.Init` |
| Comic words | `graphics/comic/` | `graphics/comic/facet/` | `graphics/comic/ghost/` | `graphics/comic/praetor/` | `CSH_Comic.Card` |
| Element icons | `graphics/cshicon/` | `graphics/cshicon/facet/` | `graphics/cshicon/ghost/` | `graphics/cshicon/praetor/` | `CSH_Effect_ElemPip` |
| HUD font | CSHARCADE | ATFACET (Jura 500, plain) | CSHGHOST (Chakra Petch SemiBold, plain) | ATPRAE (Saira 500, width 112, plain) | `CSH_Theme.Hud` through `CSH_Art.Arcade`; cancel label; no-PDA results screen; map title (Doom keeps BIGFONT) |
| Text colors | CR_ as given | `ATFa*` (ice, blue, slate, copper) | `CshGh*` (ice, amber, steel, alert) | `ATPr*` (white, amber, steel, red) | `CSH_Theme.Ink` in `CSH_ScoreHUD.Label`, `CSH_TextDraw`, `CSH_TitleCard.Centered`; maps only white, gold/yellow, gray and red, so element, reward and heat colors keep their meaning |
| Panels | dimmed rectangles | `graphics/panels/facet/` | `graphics/panels/ghost/` | `graphics/panels/praetor/` | `CSH_Theme.Plate` with `Panel` (inset 20) behind the score card and the threat panel; corners scale with screen height |
| Ring, meter, brackets, slow wash | as before | coral, copper, blue | alert, amber, cyan | red, flare, steel | `RingColor` (chain-tier heat over x4 kept), `Bracket`, `SlowWash` |
| Motion | none | none | text decodes from figures (`Decode`: map title); callouts jitter in with a fading echo (`CSH_Effect_Callout_GFX.glitch`, first 0.16 of their life) | none | `theme.txt`, `titlecard.txt`, `score_hud.zsc`, `feedback.txt` |

Every class named like a cvar fails a read of that cvar (`CSH_Theme` beside a `csh_look`: "Invalid global identifier"), hence `csh_theme_choice`; `audit_name_collisions.py` checks it.

### Adding a theme

Base a theme on a PDA theme, or build one of its own as the module's game themes do, and import any PDA fonts and art generators read-only (`../pda/tools/`, `../pda_themes/tools/`); `../pda/CLAUDE.md` "Themes so far" holds the user's verdict on each. Doom's own theme stands for DEFAULT (`pda/pda_classes/shell/doom93.txt`). `pda_skin` holds the theme's `NAME`/`THEME` string.

| Step | Files |
|---|---|
| The Service | a `Service` answering `theme.name`, `theme.for`, `theme.skin`, `theme.roles` (the arcade's own: `themeservice.txt`); a new role is a reader in `theme.txt` and a row in the table above |
| Ramps | `textcolo.txt`: four ramps for white, gold/yellow, gray, red; glyphs need relief or a ramp flattens them |
| Art | a renderer `tools/themes/<set>.py` with the hooks in `tools/theme_plugin.py` (`WORDS` for words that do not fit, named again in the Service's `words` role; `FACE` for the font), its set added to `BUILTIN`, its typefaces to `tools/fetch_fonts.py`; then `make_callouts.py`, `make_comic.py`, `make_font.py` (writes the set's `fontdefs.txt` section) and `make_themeart.py` (icons, plate `cshstrip` 160x64 inset 20), each with `--set <name>` then `--sheet DIR`; inspect the sheets |
| Motion of its own | a `decode` or `motion` value, read in `Decode` (`theme.txt`) and `CSH_Effect_Callout_GFX.Init` (`feedback.txt`) |
| Menu | none: the `CshTheme` row and the PDA's UI tab list every offered theme |
| Docs | the table above, README "Themes", `credits.txt` for any imported face |

Draw no new widget with `Font.FindFont("CSHARCADE")`; use `CSH_Theme.Hud()`. A hardcoded face is how CANCEL kept the default font. Grep for `FindFont(` after adding a widget.

Live proof: `E:/tmp/lookrun.ps1 -Iwad DOOM2.WAD -Map MAP01 -Out <name> -Set "+set csh_theme_choice <name>"` saves a frame per probe shot to `E:/tmp/lookshots/<name>/` (callouts, comic words, score card, threat panel). A run that also reads the self-test or the stack report loads `Addons/CUSTOM/joshs_arcade_doom_dev` after the arcade. Read the frames; a clean compile proves only that the art loads. Then compile with `E:/tmp/arc_compile.sh`, run the audits, and pack.

## Chain and grade

| Fact | Detail |
|---|---|
| Window | `ComboWindow(mult) = clamp(csh_combo_window + csh_combo_grace*(mult-1), base, csh_combo_window_max)`: 50 tics + 15 per tier, max 210 (x1 1.4 s, x2 1.9 s, x6 3.6 s, x12+ 6.0 s). HUD ring divides by the same function |
| Rungs | 3 hits x2, 8 x3, 15 x4, 25 x6, 40 x8, then +1 every `csh_combo_growth` (4) to `csh_combo_maxmult` (999); `csh_combo_breakondamage` |
| Par | Each spawned monster adds `ParValue` (`KillValue` + `csh_rank_refbonus` 150, `csh_rank_refbonus_pb` 500 under PB) and `ComboMult(1 + (n-1) % csh_rank_refchain)` (refchain 12). `EffectivePar = mapPar x ParScale() / SkillFactor()`. Measured 2026-12-30 (`E:/tmp/rankpar`): recorded PB clears score 490-3,100 a kill on maps averaging 9-65 kill value a spawn, so kill value alone graded 28 of 33 clears OMEGA or APOCALYPSE and every partial clear A. `netevent csh_stats` prints spawns, par earned, scale, skill, effective par, performance and cleared |
| Skill factor | `1 + csh_rank_skill_dmg*(DamageFactor-1) + csh_rank_skill_aggr*Aggressiveness + csh_rank_skill_fast` (weights 1.0/0.6/0.15), clamped 0.25-4. The engine stores `1 - Aggressiveness`, and 1 for an undeclared skill (`g_skill.cpp:77,179`); `SkillFactor` inverts it. PB: ITYTD 0.25, HMP 1.00, UV 1.35, NM 1.95. Off with `csh_rank_skillscale` |
| Performance | `score / (EffectivePar x parEarned/mapPar)`, `parEarned` summing `ParValue` of the player's own kills |
| Ladder | F below D 0.5, C 0.7, B 0.9, A 1.1, S 1.35, SS 1.7, SSS 2.1, SLAYER 2.7, WARLORD 3.6, DEMIGOD 5, ANNIHILATOR 7, APOCALYPSE 10, OMEGA 14 (`csh_rank_*`) |
| Clear cap | `GradeFor`: under `csh_rank_minclear` (10%) cleared the grade is "-"; to `csh_rank_clearreq` (75%) the cap climbs D, C, B, A (`csh_rank_clearcap` 5) in equal steps; then it lifts |
| Calibration | `tools/grade_dials.py` grades the player's recorded full clears under candidate `csh_rank_refbonus_pb` values; PB 500 spreads the PB clears D to WARLORD, median S |
| Bank | `BankPower` adds one charge; `csh_powers_maxbank` (3) caps all kinds together, and a full bank trades `LowestBanked` for a higher `CSH_Powers.TierRank`. `BestBanked` spends the highest tier rank. Execution milestones (`csh_gk_bankevery`) bank through the same cap |
| Campaign | `CSH_Records.SetTotals` returns set total, maps scored, best grade index, grade-index sum; summary fields 18-19 |

## Style

| Fact | Detail |
|---|---|
| Fingerprint | `RegisterStyle`: lowercased damage type plus `/inflictor class` when the inflictor is not the shooter; smash/slide/kick/knife/thrown collapse to `move/smash`, `move/slide`, `move/kick`, `move/knife`, `move/thrown` (a cooked grenade is `move/thrown`) |
| Chain key | Appends `CSH_LoadoutInfo.StyleKey` (fire mode, wield); the per-map list excludes it |
| Pay | `csh_style_value` (150) x chain multiplier from the second source; `csh_style_max` (24) per chain; per-map list capped at 256 |
| Stylish kills | `StyleKill`/`PayStyle`: taunt (PB `RequestTaunt` netevent, 300), dash (`CSH_Game.Dashed`: PB's `PlayerDashed` arriving, D4D's dash overlay, Embers Eternal's `PowerDash`; 150) within `csh_style_window` (70 tics, 2 s); slide (`CSH_Game.Sliding` starting arms it, 300) during the slide or within the window after its last tic, one kill a slide; any kill in slowdown or BTX pays `csh_style_slowmo` (200) silently. `TrackMoves` reads dash and slide each tic. Each pays only for the player's own killing blow (user, 2026-12-19: a slide paid for monsters dying on their own): `csh_Brain.blowTic` (stamped in `ModifyDamage` past status ticks and bleed-outs) and the lethal `lastHurtBy` are the player's on the death tic; a death by a burn, wound or status keeps them armed. `csh_debug_style` prints each payment and each kill without a blow |
| Elemental kills | `CSH_ElemKill.Classify` at each player kill, one kind, in order: LI-ION PUNCTURE (`csh_style_liion` 350): Elements' answer `elements.lithium` on the inflictor, a punctured lithium-ion bank going up (its blast, fragments, fire and jets, and burning they lit directly; user's word, 2026-12-16). CHEMICAL FIRE (`csh_style_chemfire` 200) and TOXIC SMOKE (`csh_style_toxicsmoke` 150; user's word, 2026-12-16: "chemical fire isn't the same as acrid smoke"): Elements' answer `elements.chemfire` on the inflictor, 1 its flame (a burning crate or wreck, a burning tank's vent, lit goo; Fire), 2 its smoke (Disintegrate). The same answer at a monster's first hit from each shows its callout without points: `CSH_ScoreHandler.WorldThingDamaged`, once a monster each through the `csh_Brain.chemSeen` bits, asked only for Fire and Acid hits; readout `csh_debug_elements`. CHAIN REACTION (`csh_style_chainreaction` 400): the inflictor is an exploding object's blast and the object carries `csh_ChainMark`, given at its own death when its killer was a blast. Doom's rule first: an exploding object is a dead, once-shootable non-monster non-missile (a barrel, a pod), its blast from its own body (`A_Explode` on BEXP; PB `Barrels.zsc` ExplosiveDeath); then Elements' answer `elements.blast`. SHORT CIRCUIT (`csh_style_shortcircuit` 300): the victim in its `Pain.Stun` run (PB's stun; `InStateSequence`, measured straight in 18 of PB's 19) or Elements' `elements.shorted`. SPREAD FIRE (`csh_style_spreadfire` 250): Elements' `elements.spread` on the inflictor; Doom and PB spread no fire. MELTED (`csh_style_melted` 150): the lethal type (`DamageType`, set before `WorldThingDied`, `p_interaction.cpp:1477-1500`) is Acid and the victim has its exact `Death.<type>` state (PB's Death.Disintegrate), or Elements' `elements.melted`. SCENERY (`csh_style_scenery` 100; user's word, 2026-12-16): an exploding object's blast the object set off any other way (`Blast` 1), last so the victim's state wins. SHATTER (`csh_style_shatter` 250, the combo's art; user, 2026-12-19): in Painslayer, a victim holding `PK_FreezeControl` (`CSH_Game.Frozen`), tested after CHAIN REACTION. Counted per player and kind, paid next `WorldTick` through `PayStyle`, value x count, "N KILLS" above the word; behind `csh_style_enabled`. Proof: `E:/tmp/elements/capc.ps1` (trials 1-5 under PB with Elements, `-Vanilla` trial 6 on Doom II), each with a control kill that pays nothing |
| Weapon-mod kills | `CSH_ModKill.Classify` at each player kill, one kind, beside the elemental kind, counted and paid as those are (`FlushKills`), behind `csh_style_enabled`; user's words, 2026-12-19. GOOMBA STOMP (`csh_style_goomba` 300): Guncaster's stomp landing, both its hits (`CSH_Game.Goomba`): the blow on the monster under the player, read in `WorldThingDamaged` as `gotSatOn` leaves at death, and the landing's blast, the pawn its own inflictor and source with `DMG_EXPLOSION` and the stomp's type (`Extreme`, `SuperShoelaces`, `SuperMidasShoelaces`) (`csh_Brain.stompTic`; user, 2026-12-19). MEATHOOK (`csh_style_meathook` 300): the monster MetaDoom's meathook pulled the player to, within `csh_style_window` of the pull (`TrackHooks`: each `MetaHookProjectile` from `WorldThingSpawned` in its `XDeath` pull with a monster tracer). COMBO (`csh_style_combo` 400, the combo's own name above it): Painslayer's combo shots by class, named by its Codex strings (`CSH_ModKill.ComboName`), and Russian Overkill's combos within `csh_style_combo_window` (140 tics) of the trigger item leaving the player (`TrackCombos`, `CSH_Game.RoComboTrigger`, names from RO's LANGUAGE; Domination names none; a random combo under `RO_ComboMode` takes no trigger and stays unnamed). DEMON (`csh_style_demon` 100): Painslayer's `PK_DemonWeaponPuff`. PINNED (`csh_style_pinned` 300): Painslayer's `PK_Stake` kin on a non-boss of mass 400 or less. BLAST JUMP (`csh_style_blastjump` 300): Russian Overkill's `BlastJumpActor`. BOOMERANG (`csh_style_boomerang` 250): Trailblazer's `MacheterangProjectile` kin with `tracer == target`. Readout `csh_debug_style` (`csh mod kills:`, `csh meathook:`, `csh combo:`, `csh minion:`). MEATHOOK and the window COMBO of Russian Overkill name only the player's own killing blow (`blow`, as the style kills). |
| Dodges | `Dodge`, each tic of a slide (`CSH_DODGE_SLIDE`), a First Person Rolling roll (`CSH_DODGE_ROLL`) or a jump or fall (`CSH_DODGE_JUMP`: off the ground, out of deep water, on neither): a shot `CSH_ThreatPanel.Dodgeable` (`IsDamaging`, plus a nonzero `Damage` without a measured list) fired by a hostile non-player, whose last move (`pos - vel` to `pos`, relative to the player's) crossed within `radius` sums of the player's axis. Slide and roll: its bottom between the player's top and `FullHeight`. Jump: its top under the feet at the crossing and above the floor beneath, its bottom under standing height there (After Doom's `IconQuake` and `HellfireWarlordFireBeam` floor-hug; user's ask, 2026-12-29). `WorldTick` runs before thinkers move (`p_tick.cpp:160-173`). A dodge waits `CSH_DODGE_WAIT` (6) tics in `waitShot` and pays in `SettleDodges`; a hit or burn on the player whose inflictor is that shot (`WorldThingDamaged` -> `ShotHurt`) calls it off, and a shot that hurt the player in the 6 tics before it crossed pays none: After Doom's `IconBossDragonBreath` burns around itself as it flies (`A_Explode` each frame) and still hurts a slider it passes over. `csh_style_dodge` (400), `csh_style_rolldodge` (400), `csh_style_jumpdodge` (400), once a tic, `csh_style_dodge_max` (3) a move; `dodgedShot` keeps a shot from counting twice. `csh_debug_slide` prints slide edges, hits, kills, slide and jump dodges and each Meteor Smash's slide verdict; `csh_debug_roll` roll dodges |
| Readout | `csh_debug_style` |

## Elements

| Element | Damage types (`CSH_Elements.Classify`) |
|---|---|
| Fire | Fire, Flames, Burn, Incinerate, GreenFire, FallInLava, FireExplosion, Flare (BlooM's flare gun) |
| Ice | Ice, Freeze, Frost, IceExplosion |
| Electric | Plasma, SuperPlasma, Railgun, Electric, Stun |
| Acid | Disintegrate, Desintegrate (Brutal Doom Platinum's spelling), Slime (PB has no Acid type); Hexen and BlooM PoisonCloud by stem |
| Blast | ExplosiveImpact, Explosive, Explosives, Blast, QuadBlast, Shrapnel, Landmine, Kamikaze; BlooM Dynamite and CultistTNT by stem. Guncaster's Shrapnel is its guns' pellets and lead balls, a plain shot (user, 2026-12-19) |
| A weapon mod's own | `OwnType`, in that game alone: Hideous Destructor hot (Fire) and cold (Ice); Guncaster Matriarch, Propane, Baaah (Blast) and Tiberium, BlueTiberium (Acid); Trailblazer Patriarch (Blast) and Radiator (Acid); Russian Overkill Superweapon (Blast) and Gas (Acid) |
| By hit | `ByHit`, where the type names none: Hexen's `LightningZap` hits as `'None'` and is Electric; Hideous Destructor's `HDB_frag` kin are Blast; in the seven weapon mods untyped radius damage (`'None'` with `DMG_EXPLOSION`) is Blast |
| Other | Substring stem scan; Name compare is case-insensitive, so the String pass serves stems only |
| Species factors | `ProbeResist` at a species' first kill each map: per element the lowest and highest `ApplyDamageFactor` over `CSH_Elements.WeaponTypes`, the types that element's weapons deal in the game played (PB, Platinum, BlooM, Hexen, Heretic, Embers' Eternal stack, Death Foretold, Titan, Argent, Zion, Hideous Destructor; Guncaster, Trailblazer and Russian Overkill for Acid and Blast; else two spellings, which D4D, Embers' main stack, D4V, Retribution and Golden Souls keep, their weapons dealing no other elemental type). A type no weapon there deals would read the monster's normal factor, so the lists are per game. PB's and Platinum's BLAST is the explosion only, `ExplosiveImpact` and `Explosive` (user, 2026-12-16): their `Shrapnel` is fragments thrown beside it and PB's `Blast` is kinetic (ice spear, flak, javelins). RESIST is `LO/HI` per element, or one figure when they agree, `:`-joined (`ResistField`); `MergeBestiary` rewrites it from each map's kill |

| Fact | Detail |
|---|---|
| Count | Five (`CSH_EL_COUNT`); index anything per-element from it |
| Stacks | Threshold 3, max 6, one stack decays every `csh_elem_decay` 24 tics (0.69 s) |
| Combos | SHATTER (concussive into frozen, tested before `Classify`), INFERNO, OVERLOAD, MELTDOWN, FIRESTORM (explosion into burning), PRISM (3+ elements); other pairs `csh_val_elempair` (90) +0.5 per fact; `csh_elem_comboguard` per monster |
| Accounting | `CSH_ScoreHandler.WorldThingDamaged`: hostile monsters, null or PlayerPawn source; `elemTotal[]` into `csh_last_elements`; `csh_Brain.AddElemDamage` per monster |
| Pip | `CSH_Effect_ElemPip`: icon scale `clamp(300/dist, 0.25, 1) x csh_elem_pipscale`; number and bar gated by `PIP_NUM_MINPX` 9 / `PIP_BAR_MINPX` 2; range `csh_elem_pipdist` 1536 map units; cap `csh_elem_pipmax` 10; bar color from `CSH_Elements.GetRGB`, matching `make_icons.py`. `tools/audit_pip_legibility.py` |

## Parry scoring

| Hook | Detail |
|---|---|
| `Parry_Mark` on the inflictor | `IsParried` sets `CSH_PARRY` (`csh_val_parry` 220) |
| `Parry_Flash` spawn (on the player) | `ParryAct`: args[0] shots caught (clamped to `csh_parry_maxcount` 16), args[1] perfect, args[2] trigger `PARRY_BY_*` (1 kick, 2 punch, 3 quick melee, 4 axe, 5 thrown). Pays `csh_parry_score` (350) x caught, x`csh_parry_perfectbonus` (1.5), advances `csh_parry_chainsteps` (1) |
| `Parry_Impact` spawn (on the victim, per returned shot) | `ParryImpact`: outcome bits in args[3] (`CSH_ParryOutcome`: RETURNED, PARRYKILL, SOULPUNT, and the boss outcomes STAGGER 32, JAMMED 64, METEOR 128), x`csh_parry_boss_mult`, latched so one volley scores once; gated by `csh_parry_impact` |
| Readout | `csh_debug_finishers` prints each catch and impact |

## Finishers and GloryKills

| Fact | Detail |
|---|---|
| Classification | `CSH_Finishers.Classify` by damage type: Execution (glory kill), Fatality (PB), Crucible, BloodPunch; then `CSH_Game.Finisher`: D4D and Death Foretold `GloryKill` and D4D's `MeleePunchPuff` (Execution), `ChainsawPinata` (Saw); Embers' victim-as-inflictor `Melee` kill holding `GloryKillCounter` (Execution) or `ChainsawGloryKillCounter` (Saw), Eternal's `BloodpunchWave` (BloodPunch); Zion `SawSpecial` (Saw). Saw scores as an execution and calls out SAW GLORY KILL! (`csh_sawglorykill.png`). An execution calls out GLORY KILL! (`csh_glorykill.png`), or EXECUTION! (`csh_execution.png`) in PB without GloryKills or with its `be_ExecutionsON` off, PB's own word (`CSH_Finishers.Word`); the chain tag, results row, console line and SKILLS page follow it. Those carry the player as source, so their blow also scores as a shot |
| Detection | Caught in `WorldThingDamaged` and credited at death (A_Die passes null source and inflictor) |
| Refinement | `CSH_Finishers.Refine`, in `WorldThingDamaged` inside PB's `A_Die("Execution")` (PB and GloryKills share the path, `PB_ExecuteGK`): KICKDOWN EXECUTION (`CSH_FIN_KICKDOWN`, +`csh_gk_kickdown` 250) when the victim's `KickLive` holds, else WALL STOMP (`CSH_FIN_WALLSTOMP`, +`csh_gk_wallstomp` 150) by PB's own pick (`WallKick`): the zombieman family and the shotgun guy by exact name as PB's and GK's dispatchers list them, the player within 8 units of the floor, a wall within 120 along the aim. PB's `ExecutionAttackStompWall` and `FatalityPuff` are declared and never fired. Both read RIP AND TEAR from chain 5, as SAW does. Readout `csh_debug_finishers` |
| Scoring | `csh_gk_score` 300 on its own chain; chain 5 reads RIP AND TEAR; every 3 banks a reward; `csh_gk_holdchain` |
| Equipment | `CheckEquipment`: `FlameBelchReady`/`IceBombReady` present then absent = used; cooldowns `CoolFlameBelch`/`CoolIceBomb`; Crucible `CrucibleEnergy` |
| Dead code in GK | `GloryKillPuff` type `GloryKill`; detect Execution |

## Slow motion and Bullet Time X

| Fact | Detail |
|---|---|
| Scope | `CSH_SlowMo.Apply` slows live monsters and any `bMISSILE` within `csh_slowmo_radius` (0 = everywhere); never the player |
| Trigger | Every perfect cancel (`RewardCancel` -> `TriggerSlowMo`) runs `csh_slowmo_time` 3 s with monsters at quarter speed (`csh_slowmo_mult` 4) |
| Ramp | `csh_slowmo_ramp` 0.6 s; actor holds `index % (ramp+1)` extra tics (index-based, actor tics are game state) |
| Restore | `csh_SlowMark` (MaxAmount 1) restores its owner on expiry and in `OwnerDied`; tics put back verbatim when still on the stored state, else divided. A permanently slow monster indicates a fault in this path |
| BTX trigger | `StartBulletTime` sends BTX's toggle netevent `bt_activate` (BTX 1.3.1 `BulletTime.NetworkProcess`); needs `csh_slowmo_usebt`, else the built-in slowdown runs |
| BTX ownership | `btOurs` marks a bullet time this handler started; `btWait` 5 tics (0.14 s) grace, ownership dropped if BTX never starts; `btHold` expiry sends the toggle again; nothing is sent while BTX runs or is starting |
| BTX charge | `csh_slowmo_btcharge`: grants `BtAdrenaline` 2 + tics x 15 / `bt_adrenaline_duration` |
| BTX detection | `PostTickDummyController` on statnum 126, sampled once per WorldTick into `btRunning`; when BTX starts over the built-in slowdown `CSH_SlowMo.ClearAll` restores every marked actor |
| Legibility | `initStun` freezes the canceled monster (`tics = -1`); tint (`csh_slowmo_tint`, alpha `csh_slowmo_tintalpha` 0.22) and `csh_slowmo_sound` are unconfirmed in play |
| BTX side effects | BTX prints `Bullet Time!` per activation and binds B |

## Loadout layer

| Fact | Detail |
|---|---|
| Imagers | Night vision: `FindInventory("PowerLightAmp", true)` (covers PB `PowerTorch`, `RailgunInfrared`), except Hexen's Torch (`PowerTorch` in Hexen), BlooM's permanent Beast Vision and Guncaster's Dergovision (`PowerVeilvision`); Hideous Destructor's goggles by their `VisorLight` (`HdGoggles`). Thermal: `THV_Service` `GetInt("vision")` |
| Weapon word | `WeaponWord`: under PB the Tag's last word(s); elsewhere the whole Tag (HAMMER OF RETRIBUTION) |
| Alt fire | `CSH_Loadout.AltAttack`: `bAltFire` and no magnification (12 of PB's 29 AltFire blocks are sights) |
| Fire mode | 13 inventory-latch tokens in `CSH_Gear`, gated by `OwnerAt` on the weapon class fragment (`CarbineFullAuto` is a PB start item); 7 ACS readers (`CSH_RD_*`: ROCKET, SGL, SHOTGUN, MINIGUN, CRYO, SIDEARM, AKIMBO) over 9 fields. All 8 wheeled PB weapons readable. `tools/audit_loadout.py` |
| ACS channel | `CSH_AcsModes` calls `Level.ExecuteSpecial(84, weapon, null, false, -int(scriptName))`; `ACS_NamedExecuteWithResult` does not resolve from a handler. `modeknown` separates unreadable from unset |
| ACS return values | Missing String field returns pool index 0: test the raw int. Missing int returns 0: scripts offset answers from 1, ZScript calls only with the owning weapon in hand. `return` is illegal in an ACS script |
| ACS build | `tools/make_acs.py` compiles `tools/acs/csh_modes.acs` to `acs/CSHMODES.o`, checks all 7 script names, writes `loadacs.txt` |
| PB wheel tokens | 38 `tokentogive` tokens are transient requests; unreadable as state |
| Ammo | Raw for both slots; PB slot 1 pool, slot 2 magazine (untagged, so its label is the class name) |
| Callout label | Fire mode and powerup; `WeaponWord` serves readouts and self-test (PB shotguns share SHOTGUN) |
| Probe | `netevent csh_loadout` (alias `csh_loadoutprobe`, developer module) dumps items and the diff since last press; `csh_debug_loadout` |
| Status | Hit path unexercised in play; netplay determinism of ACS reads untested |

## Results, records and tables

| Fact | Detail |
|---|---|
| Screen | With the PDA: `CSH_StatusScreen` (`pda/pda_classes/integrations/arcade/statscreen.txt`) opens `CSH_ResultsPage` on `CSH_TabResults`. Without: the game's own tally |
| `csh_tally_page` | 0 off, 1 replaces the engine tally (default), 2 after it, 3 before it |
| Summary | `csh_last_summary`: 30 pipe-joined fields (0-29), append-only, field 9 dead, 15-17 and 20-22 empty. Removed 2026-12-17 at the user's word: 15 FLAWLESS ("there is no flawless"; banked maps still hold 0 or 1), and 20, the percent of the map's monsters dead, which THIS MAP's heading showed as CLEARED with no items or secrets counterpart and every death counted (infighting, environment); the MONSTERS row says the same. `Cleared` remains for the grade's clear gate (`csh_rank_clearreq`). Cleared with every `csh_last_*` at map start; readers require field 0 to name the map that ended. 18-19 set best/mean, 25 infights, 26 environment, 27 total monsters, 28 attacks canceled (`RewardCancel`), 29 times cleared (`mapFinishes`); banked maps before a field lack it |
| Finishes | `csh_score_table` FINISHED: one per exit taken (`WorldUnloaded`, which a level handler hears only from `ChangeLevel`, `g_level.cpp:801-807`), except a move between maps of one hub (`SameHub`). `SaveProgress(true)` counts it once a visit (`CountFinish`, `finishCounted`), after `CommitRecord` writes a first run's row; a map with no record row counts none, so a finish that scored nothing counts only on a map already recorded. Practice maps count none |
| Kill filing | `SlayerOf`: lethal source stashed this tic in `csh_Brain`, else inflictor if player/monster, else `inflictor.target`, else finisher stash within `csh_gk_stale`. A Hideous Destructor bleed-out goes to `csh_Brain.woundedBy` (Games). KILLS + INFIGHTING + ENVIRONMENT = monsters dead. Melee infight branch is derived from source, unobserved |
| Tally | Player kills of a real enemy (`AddTally`; `CSH_Species.Counts` gates KILLS, INFIGHTING, ENVIRONMENT and ARMORY kills); `CSH_Table` columns `SPRITE;NAME;KILLS;HP;TOOK;RESIST;CLASS` (RESIST: Elements, Species factors), sorted, `TALLY_ROWS` 200 |
| Species key | `CSH_Species.NameOf`: `CSH_BloomNames.Of` (174 BlooM classes, 105 names, `tools/make_bloom_names.py`), then `CSH_GameNames.Of` (the conversions, `tools/make_game_names.py`), else default Tag or class name, strip `PB_` and a GK suffix, split CamelCase, uppercase. `CSH_Species.Rekey` migrates old 18-char keys (`OLD_CAP`). `CSH_Roster.Build` skips a class another replaces |
| Bestiary | `csh_bestiary`, `BESTIARY_ROWS` 400 (312 species loaded); `MergeBestiary` on `SaveProgress` |
| Tally art | `CSH_TallyArt.FromLive` (first frame a brain saw), else `FromClass` walking Spawn/See/Missile/Melee/Pain/Raise/Death (24 states each); rejects `TNT1A0` and frames failing `ValidateSpriteFrame`. Measured on 443 countkill classes: Spawn frame 307, Spawn chain 362, +See 363. `csh_debug_tallyart` 1/2 (developer module) |
| Record key | `CSH_Records.MapKey` = `MAPxx#hhhh`, 16-bit fold of data-lump lengths (or nested `maps/<map>.wad`); behind the design constant `csh_records_permapset` |
| Record row | `csh_score_table`: `1\|KEY;SCORE;RANK;TITLE;SET;KILLS;MAXKILLS;ITEMS;MAXITEMS;SECRETS;MAXSECRETS;TIME;PAR;FINISHED\|rows`; FINISHED counts every finish, the rest describe the best run, except RANK on a row whose grade was "-" at map start: that visit owns it below the score (`rankFill`, `NoteFillRank`, `CSH_Records.FillRank`), a loaded save of it included; proof `E:/tmp/rankpar/probe3` (a lower run fills the blank, the next visit leaves it); title 24 chars; `csh_records_max` 200 (1-2000), lowest evicted, current map kept |
| Missing vs zero | `CSH_Records.GetHighScore` returns 0 for both |
| HUD BEST | `mapPrevBest`/`mapPrevRank` read at map load and when a save resumes. NEW RECORD needs a stored best to beat |
| Set totals | `SetTotals(setKey)` over rows tagged with the set fingerprint; `csh_set_records`. `CSH_MapIdent.InSet` leaves a map outside the set untagged, and `RetagSet` corrects stored rows once a session |
| Real enemy | `CSH_Species.Real`, shared with the PDA's `PDA_Monsters.Real`: an unfriendly class that the engine counts and that moves or is scenery; an immobile attacker, or a mobile uncounted monster, only with an `Obituary` no counted ancestor shares |
| Saving | `SaveProgress` at `WorldUnloaded`, `OnUnregister` and every `csh_record_autosave` s (min 5), banking deltas (`MarkBanked`) under `runMap`. `CSH_MapIdent` calls `Resume` on a loaded save, which re-reads the record and marks the save's figures banked |
| Table format | `CSH_Table` (`store.txt`): `version\|header\|rows`, FORMAT 1, columns by name at `Open`; `PackRows` hands headerless rows to the PDA |
| Table cvars | `nosave cheat string`: `csh_score_table`, `csh_bestiary`, `csh_weapons`. A `server` cvar resends its whole value per change; over `MAX_MSGLEN` 14000 is fatal. `tools/audit_store.py` |

## Map identity

| Fact | Detail |
|---|---|
| Class | `CSH_MapName` (`Title`, `SetKey`, `MapCount`, `MapLump`, `SourceContainer`, `FindIWad`); `CSH_MapIdent` publishes `csh_map_title`, `csh_setkey`, `csh_mapcount` at `WorldLoaded`; `ScanMapset` once per session |
| Inherited names | An IWAD's own maps keep their titles; others are checked against `csh_iwadnames.txt` (202 pairs) and a match shows blank |
| Source archive | `SourceContainer` returns the container of the lump `MapLump` picks, through `CSH_EngineCaps.ContainerOf`. `ContainerName` takes a container index; a lump index returns `""`, as does every engine below UZDoom 5 |
| Title card | `CSH_TitleCard` (`csh_mapcard`, `csh_mapcard_scale`); `CSH_MapCard` would collide with the cvar |
| Library stats | 14 sets / 258 maps inherit IWAD names; 365 of 709 replacements keep a `Level N:` prefix; AuthorName empty on 2737 maps |
| Map count | `ScanMapset` counts maps an episode reaches through next and secret exits. BlooM 11 (TESTMAP and TESTMAP2 are declared with no exits), Hexen 31, Doom II 32 (measured) |

## On-screen effects

| Fact | Detail |
|---|---|
| Push | `CSH_UIEffects.PushEffect` with a `CSH_TimedEffect` |
| Caps | Per kind (`CeilingFor`): callouts `csh_callout_max` 3, floaters `csh_floater_max` 6, pips `csh_elem_pipmax` 10, others 3; then total `csh_fx_max` 8 over non-persistent effects (`CapTotal`). Pips and cancel marks are persistent |
| Popup placement | `CSH_Feedback.PopupPos`: jittered R2 sequence around a fixed anchor (`csh_callout_jitter`), rejects `InAimZone`/`InHudZone` for 8 tries, clamps the final sample 180/120 in from the edges. A callout larger than that fits itself on screen as it draws, at its pop's peak: `CSH_Effect_Callout_GFX.Fit` (the tilted band and the count, label and points tags, from the theme font's metrics) and `CSH_TextDraw.Keep` for the text pops; measured clipping before it at 1.4x size, none after (`E:/tmp/arc_smash/run.ps1 -Set "+set csh_callout_jitter 4 +set csh_callout_scale 1.4"`) |
| Cancel mark | `CSH_Effect_CancelMark`: corner brackets from projected feet and head, arms 26% and thickness 3.5% of the smaller side, skipped under 6 px, `csh_mark_scale`, lives `csh_mark_time` 2 s, label from `CSH_ShotStates` when `csh_mark_label` |
| HUD text | `CSH_ScoreHUD.Label`, spaced by `Adv(fnt, scale)` |
| SBS cost | Per-call view rebuild in `ProjectToHUD`/`GetActorViewProj`: 0.0070 vs 0.0040 ms per frame at 30 props (measured) |

## Comic words

| Fact | Detail |
|---|---|
| Trigger | A punch that is the loudest state spawns `CSH_ComicWord` behind the monster and suppresses the popup; `csh_comic_enabled`. PB and Brutal Doom punches match by inflictor class (`PunchByName`): PB, BD v21/v22 and Platinum's classic fist fire `MeleeStrike*`; Brutal Doom Platinum 4 fires `MeleeAttackLeft`, `MeleeAttackLeftStrong`, `MeleeAttackRight`, `MeleeAttackUppercut`, heavy under `PowerStrength`; every other fist by `CSH_Game.FistHit`: Doom `Fist` and Hexen `FWeapFist` hit as `'Melee'`, BlooM `Fist_` as `'Melee'` and the Werewolf's `BeastHands` as `'ZBloodBullet'` (BlooM's `ZBBulletPuff` replaces `BulletPuff`). The chainsaw sends the same pair as the fist, so the held weapon decides. A punch that kills outright tops out at OVERKILL, so the Werewolf's claws never show a word |
| Guard | `csh_ComicGuard` (`csh_comic_guard` 12 tics, 0.34 s) folds one hook's several MeleeStrikes into one word; a guarded punch gets nothing |
| Fit | One depth trace (`csh_comic_depth` 20 map units) and eight 45-degree `TRF_ABSOFFSET` traces for width, floored at `csh_comic_minsize` 65% of the wanted width; headroom clamp with `inkFrac` 0.25 |
| Size and life | `csh_comic_size` 2.2 x victim height, raised `csh_comic_rise` 0.95 x height, `csh_comic_time` 38 tics (1.1 s) with pop-in and last-quarter fade |
| Follow | Sets `Vel` each tic (writing `Pos` breaks interpolation, `p_effect.cpp:1127-1133`), re-traces each tic, width fixed at spawn |
| VisualThinker facts | Roll needs `SPF_ROLL`; fullbright needs `SPF_FULLBRIGHT` and `LightLevel` 255; Scale multiplies texture size in map units (`hw_sprites.cpp:1683`); LineTrace offsets follow the trace angle unless `TRF_ABSOFFSET` (`p_map.cpp:5095`) |
| Stings | Played from `CSH_Comic.Card` at `ATTN_NONE` on channel 114, volume `csh_sting_vol` (Callout Volume) x the design constant `csh_comic_vol` 1.25, clamped 0-2, a second copy on 115 above 1.0. Light/heavy x3 (`csh/punchlight1-3`, `csh/punchheavy1-3`); `HeavyPunch` picks heavy (PB smash classes, else `CSH_Game.HeavyFist`: Doom and BlooM fists under `PowerStrength`, Hexen's `HammerPuff` third punch, every claw); `NextSting` never repeats the last; pitch +/- `csh_comic_pitch` 0.06, heavy x0.94 |
| Test | `netevent csh_comic_test` (alias `csh_comictest`, developer module); `csh_debug_comic` |
| Audibility check (manual) | `IsActorPlayingSound` at +20 tics against a short control (`csh/kick`, 0.20 s); `-nosound` makes it false for everything |

## Threat panel

| Fact | Detail |
|---|---|
| Content | Up to `csh_threat_rows` (3) damaging projectiles closing in, soonest first; aimed-at-you bar, full at 32 monsters aiming at the player |
| Sweep | Every `csh_threat_rate` 3 tics (0.09 s) within `csh_threat_range` 1400 map units (about 44 player widths); rows arriving in under `csh_threat_minlead` 7 tics (0.2 s) dropped |
| Placement | Stacks down from `csh_threat_y`, sliding up to end `EDGE` (8) design units above the bottom of the screen; text and bars are sized at 1080p and scale by `CSH_Layout.Fit()` on both axes, so any screen shape keeps their proportions |
| Filter | `IsDamaging` reads the game's measured list (`CSH_Game.ProjectileTable`; PB 111 classes, Brutal Doom Platinum 33 including its spawned melee actors, BlooM 39); without one it uses "fired by a monster/countkill". Name-based category tests misclassify (ten tracer/bullet classes deal median 144) |
| Row name | `ShotName`: the projectile class under PB, the shooter's `CSH_Species.NameOf` elsewhere. A quiet panel under `CSH_Art.Previewing` shows three sample rows named the game's way |
| Measured basis | 133 aggroed monsters on MAP01 had at most 3 distinct damaging kinds in flight; the attack tier dealing 77% of damage lands a median 3 tics after windup |

## PSprite and Speed guard

`CSH_PSpriteGuard` pins any stateless weapon layer back to Tics -1 in both `WorldTick` and `NetworkProcess`; Bullet Time X's release runs in its `NetworkProcess` before the next PlayerThink. Armers: BTX's tic floor and PB Gearbox's freezer (`gearbox/freezer.zs` `freezePlayer`, `thawPlayer`). The engine site is `PSprite.Tick` checking Caller and skipping CurState (`uzdoom.pk3 zscript/actors/player/player.zs:2835`). `csh_debug_psprites` logs each layer once and a per-level repair count.

It also watches every player's Speed (`ReportSpeed`): an exact 0 is restored to the class default; under `csh_debug_psprites` every change, and a low Speed carried from the previous map, is logged.

## Cross-mod contracts

| Partner | Mechanism | Contract |
|---|---|---|
| Project Brutality | `FindOptionalActor('PB_Projectile')`; damage-type names | Zone types Head/Arm/Leg/Dick; `Disintegrate` acid; fire mode via ACS fields |
| GloryKills | `FindOptionalInv` | `FlameBelchReady`, `IceBombReady`, `CoolFlameBelch`, `CoolIceBomb`, `CrucibleEnergy`; damage type `Execution` |
| Parry (`../parry`) | Class-name match; Name-variable cast | Arcade reads `Parry_Mark` (args[0] its trigger), `Parry_Flash` args[0-2], `Parry_Impact` args[1] (trigger) and args[3]. A slam (trigger 6, `CSH_ParryOutcome.BY_SLAM`: Meteor Smash catching shots on its way down) scores nothing: no catch, no return, no PARRY on its hits (owner's call, 2026-12-15). Parry writes `Cancel_Controller.args[2]` |
| PDA (`../pda`) | Cvars, `CSH_Table`, Services | PDA reads `csh_last_*`, `csh_bestiary`, `csh_weapons`, `csh_score_table` through `PDA_ArcData`/`PDA_Table.Open`; THIS MAP and PROGRESS are listed, BESTIARY adds kills and unlocks, and ARMORY adds kills, when `PDA_Presence.Arcade()` finds `csh_set_records`. Device screens (19 files) live in `pda/pda_classes/integrations/arcade/` and keep the `CSH_` prefix. Arcade names no PDA class; it reads `pda_watching` by name and draws its score card and threat panel while a bare PDA tab shows the game (`CSH_Art.Previewing`), and `pda_map_up` to hide its overlays while the PDA's map is up (`CSH_Art.MapUp`) |
| PDA LAYOUT | Cvars; Service `CSH_Service` (`layout.hud`, `layout.box`) | `CSH_Service` declares the threat panel and the score card (names, spans in the 1920x1080 position space, menus) and gives each one's box from its renderer; LAYOUT writes their position and size cvars, and the arcade draws both under it through `pda_watching` |
| PDA SKILLS tab | Service `CSH_SkillsGuide`, `guide.*` protocol | `guide.for` = `skills`, `guide.entries`, `guide.page`; group ARCADE (SCORING, COMBOS, BANKING POWERUPS, STYLE, ELEMENTS, BEATDOWNS, CANCELS, THEMES, INTEGRATIONS, REASONING, DEVELOPERS) and, under PB, GLORY KILLS: a group of GloryKills' moves (EXECUTIONS, BLOOD PUNCH, CRUCIBLE, FLAME BELCH, ICE BOMB, read from its `be_*`/`sv_*` cvars and item classes by name, each with a LINK to its `Glorykills` menu) plus SCORING while GloryKills is loaded, else the SCORING page alone at top level; pages for disabled systems are omitted; figures read live from cvars. SCORING lists each named shot behind its own switch, by the word its callout shows (`CSH_ShotStates.Word`: `GetName`, or the worn theme's `words` role). CANCELS plays the training range's `clips/cancel.ivf`, DEVELOPERS the arcade's `clips/arcade_developers.ivf`, a placeholder cut from the `E:/tmp/demo` arcade fight recordings with `../pda/tools/make_clip.py -o clips`. `CSH_TabSkills` in the PDA supplies no pages |
| PDA bestiary | Service `CSH_RosterService` | `GetStringUI("roster")`: `1\|SPRITE;NAME;CLASS;HAZARD;BAND\|rows`, built per call (2 ms) |
| PDA UI tab | Service `CSH_Service` | `GetStringUI("themes")`: every arcade theme choice in menu order, joined by `\|` |
| Thermal | Service `THV_Service` | `GetInt("vision", "", pnum) == 1` |
| Satan's Recall | Service `SatansRecall` (`CSH_Replay`) | `GetInt` requests `mode`, `score`, `hero`, `ready`, `arm`; arcade supplies points (chain tier, damage burst) that count inside the moment Recall picks (`sr_moment` window); Recall decides whether a replay plays (kills supply at least half its trigger, none without a kill) and picks framing, timing and the hero, which keeps the arcade's pick only when it dies in the moment. A running capture takes every chain tier and one damage burst (`burstSent`, cleared while Recall is idle): under PB nearly every kill is a burst of its own, and counting each takes 10 kills to interest 410. `csh_replay_recheck` spaces arming attempts. The hero is the monster with the most damage in the window (`AddHit`). Forced damage scores nothing; a probe drives the chain with ordinary player damage (`DamageMobj(pmo, pmo, n, 'None')`), as `E:/tmp/srt` case 2 does; `csh_replay_debug` |
| Meteor Smash (`../pb_meteor_smash`) | Service notices `meteorsmash.start` and `meteorsmash.impact` to `CSH_MeteorSmashListener` (any Service named like "MeteorSmash"); class names `MeteorSmash_Blast`, `MeteorSmash_Status` | Start, sent from `TryStart` before any hit: stringArg the trigger (`ledge` for a slide off a ledge, `crouch`, `punch`, `key`), objectArg the player. Impact: stringArg the element's LANGUAGE id (`$MSM_BLAST` to `$MSM_TOXIC`, names the art), intArg monsters struck, doubleArg the power (1 only for the super smash), objectArg the player, nameArg the damage type (`ExplosiveImpact`, `Fire`, `Ice`, `Plasma`, `Disintegrate`). The blast is the inflictor of the dive, shockwave and arcs; statuses hurt as the player. Its owner keeps these stable. `csh_debug_style` prints each impact |
| Elements (`../pb_elements`) | `CSH_ElementsAsk` asks `ServiceIterator.Find("Elements")` (its `Elem_ElementsService`) at each kill: `GetInt(request, "", 0, 0, actor)` | `elements.blast` (inflictor): 1 an exploding object's blast, 2 one another's blast set off; `elements.spread` (inflictor): 1 fire passed on from a burning monster; `elements.shorted` (victim): 1 held or shorted out by an EMP; `elements.melted` (victim): 1 melting in a toxic burst. Arcade takes the highest answer. Every kind also has a Doom or PB input, so the callouts run without Elements. `csh_debug_style` prints each payout |
| First Person Rolling (`../first_person_rolling`) | Service notices `fproll.roll` and `fproll.strike` to `CSH_FPRollListener` (any Service named like "FPRoll"); pulls `fproll.state` and `fproll.topup` from its `FPRoll_Service` through `CSH_MoveAsk` (agreed with its maintainer session, 2026-12-19) | `fproll.roll`: stringArg the kind (`forward`, `back`, `left`, `right`, `air`), intArg the roll's place in its chain (2 and on after dashes), doubleArg the push, objectArg the player; `RollStarted` arms ROLL KILL, DASH ROLL or DOUBLE DASH ROLL for a kill within `csh_style_window`. `fproll.strike`: stringArg `kick`, `melee`, `fire` or `altfire` (`equipment`, `cannon`, `crucible` arm nothing), intArg 1 out of a dash roll; `RollStrike` arms ROLL KICK, ROLL PUNCH or DASH PUNCH for the first melee hit within `csh_roll_strike_reach`. `fproll.state` (read each tic in `TrackMoves`, ORed with `dash.state`): 1 rolling, 2 untouchable, 8 bullet time, 16 upside down, 32 strike window, kind << 8, 4096 a Buzzsaw (`BUZZSAW`), 8192 one a dash powered (`DASHBUZZSAW`); ROLLING runs ROLL DODGE through `SlideDodge`, bullet time names ROLL SHOT and FLIP SHOT, a kill whose inflictor is the saw's puff (`BuzzsawBite`: PB's teeth through `CSH_Game.SawPart`, else `BulletPuff`) while BUZZSAW is set pays BUZZSAW `csh_style_buzzsaw` (400) or DASH BUZZSAW `csh_style_dashbuzzsaw` (600), every kill of the roll (user, 2026-12-21: "add the new attack to arcade"), and the strike bits key the style chain (`RollStyleKey`). `fproll.topup` 1 while its own extra DamageMobj runs: `csh_Brain.ModifyDamage` counts it as the blow and scores no hit. The tackle is damage type `FPRollTackle`, the pawn its inflictor and source (TACKLE, TACKLE KILL). Presence: `CSH_MoveAsk.Present`, a Service of another mod holding the word. `csh_debug_roll` prints notices, state changes, kills, dodges, strikes and top-ups. Probe `E:/tmp/arc19/run.ps1 -Game pb` (stand-in Services) |
| Dash (`../pb_dash`) | Service notices to `CSH_DashListener` (any Service named like "Dash"); pulls `dash.state` and `dash.topup` from its `Dash_Service` through `CSH_MoveAsk` | `dash.slide`: stringArg `dash`, or `revive` for a slide brought back within the tap; intArg the dash's count this slide; doubleArg its speed; objectArg the player. `DashSlid`, behind `csh_style_moves`, arms DASH SLIDE: the next kill within `csh_style_window` pays `csh_style_dashslide` (450) in place of the slide's kill, or DOUBLE DASH SLIDE `csh_style_doubledashslide` (700) when intArg is 2 or more (the meter's second charge). `dash.roll`: as `fproll.roll`, intArg 2 and on; `RollStarted` arms DASH ROLL `csh_style_dashroll` (450) at 2, DOUBLE DASH ROLL `csh_style_doubledashroll` (700) at 3 and on. `dash.strike`: as `fproll.strike`, intArg 1, `dashpunch` at a punch press after PB's dash; DASH PUNCH `csh_style_dashpunch` (400). `dash.state`: 4 a dash-chained roll runs (`DASHED`), 64 a dash strike's window is open (`DASHSTRIKE`, style key `+dashstrike`). `dash.topup` as `fproll.topup`. The module was Slide Dash (`slidedash.dash`, `CSH_SlideDashListener`, SLIDE DASH, DOUBLE DASH) and briefly Boost (`boost.*`) until the owner's call, 2026-12-19: "It needs to be a module called dash, and it needs to be called dash, not boost, everywhere, including arcade". `csh_debug_slide` prints each dash and its count |
| Cook Grenades (`../cook_grenades`) | Service notices `cookgrenades.throw`, `cookgrenades.blast` to `CSH_CookGrenadesListener` (any Service named like "CookGrenades"); `CookGren_Service` answers `guide.entries` | stringArg the kind, intArg tics burned, doubleArg the share of the fuse burned, objectArg the grenade; a blast is told before it explodes. SKILLS lists COOKED while the mod's own page is listed. `csh_debug_style` prints each cook |
| Bullet Time X | Netevent `bt_activate`; `PostTickDummyController`; `BtAdrenaline`; cvar `bt_adrenaline_duration` | See [Slow motion](#slow-motion-and-bullet-time-x) |
| Champions | `FindOptionalInv` | `champion_Token` (affix), `champion_Token2` (mutation); `csh_champ_score` 300, `csh_champ_elite` 750 |
| Gun Bonsai | Netevent `bonsai-level-up`, heard in `CSH_ScoreHandler.NetworkProcess` | args[0] 1 a weapon, 0 the player; args[1] the level its XP bar reached, sent before the pick (gun-bonsai WeaponInfo.zs:220-238, PerPlayerStats.zs:229, MODDING.md:63). It names no weapon: the one in hand. `BonsaiLevel` pays a weapon level `csh_bonsai_levelup` (500) through `PayStyle` with the LEVEL UP!! callout and the weapon's word and level above it, once a weapon class a level against the player's `csh_BonsaiMark` (the event comes again after a rejected pick, WeaponInfo.zs:273-283); a player level and a console `netevent` (`IsManual`) score nothing; single player only, since every node of a netgame sends its own copy tagged with its own player (VkDoom `events.cpp:381-395`); behind `csh_style_enabled`. `csh_debug_style` prints each |
| DamNums | LANGUAGE only | 55 `DAMNUM_TYPECOLOR_<type>` keys in `language.txt`; last LANGUAGE lump wins; ICE/PLASMA differ from DamNums' own. `tools/audit_damagetypes.py` |
| Target Spy | Presence only | Self-test reports `ts_EventHandler` |

`tools/audit_dependencies.py` lists every name-resolved class.

## Cvars

`cvarinfo.txt` is the only CVARINFO (a second one in a subdirectory of a directory-loaded mod is ignored).

| Half | Contents | Count (`audit_dials.py`) |
|---|---|---|
| PLAYER SETTINGS (top) | Feature toggles, positions, volumes, reward picks, runtime data cvars | 66 settings in the menu |
| DESIGN CONSTANTS (below the banner) | Thresholds, factors, windows, decay, point values, grade rungs; all `noarchive` so an ini value cannot override the file | 254 hidden |
| Total | 320 declared, 81 archived; the developer module declares 4 more | |

Measured tables are separate files: `csh_pbscale.txt`, `csh_attacks.txt`, `csh_projectiles.txt`; `training_range/rangemon.txt`.

| Tool | Role |
|---|---|
| `tools/audit_dials.py` | Fails on a constant in the menu, a `PLAYER` cvar missing from the menu or undeclared, a menu ghost cvar, a noarchive menu cvar. `PLAYER` is hand-listed |
| `tools/split_cvars.py` | Re-sorts into halves; exits unchanged once the banner exists, so later cvars are placed by hand |
| `tools/make_defaults.py` | Writes `../joshs_arcade_doom_dev/csh_defaults.txt` (`name\|type\|kind\|default`) for `CSH_Report` to diff |
| `tools/audit_orphan_cvars.py <ini> [--fix]` | Ini keys no CVARINFO declares, pk3s included |
| `tools/audit_stale_cvars.py <ini> [--fix]` | Ini values equal to a previous `cvarinfo.txt` default (from git history) |

Adding a setting: player setting into the PLAYER half, `menudef.txt` and `PLAYER` in `audit_dials.py`; tuning number into the DESIGN CONSTANTS half as `noarchive`, then `make_defaults.py`.

Renaming a cvar: migrate its key in `Game_Config/project_brutality.ini`.

## Menu

Broad settings over the per-kind switches (user, 2026-12-21): `csh_callouts` (2 standard, 1 fewer, 0 off; `CSH_Feedback.Shown` gates every callout kind, and under Fewer `CSH_UIEffects.PushEffect` drops a callout whose art or text one alive already shows, `Repeats`) and `csh_hud` (score card with its chain ring, threat panel, and their `layout.box` answers). Both `nosave`, written by the PDA's UI tab by name and shown at the top of Screen & Sound.

Options -> Josh's Arcade Doom (`csh_Menu`): Features, Scoring, Batman Beatdowns, Cancels, Incoming, Screen & Sound, Score HUD, Results & Records, Chain Rewards (-> Tiers), Controls. Labels are `$CSH_*` keys in `language.txt`.

## Console commands and binds

`keyconf.txt` aliases send netevents handled in `CSH_ScoreHandler.NetworkProcess`. `filter/game-heretic/keyconf.slots` and `filter/game-hexen/keyconf.slots` slot those games' weapons for a foreign player class (PB's marine); the PDA carries identical copies, compared by `../pda/tools/audit_mapname_copies.py`.

| Alias | Netevent | Default key |
|---|---|---|
| `csh_usepower` | `csh_power` | Z |
| `csh_showstats` | `csh_stats` | T |

The developer module's `keyconf.txt` adds `csh_stackreport` (`csh_report`), `csh_comictest` (`csh_comic_test`) and `csh_loadoutprobe` (`csh_loadout`), answered by `CSH_DevTools.NetworkProcess`.

`defaultbind` runs after config key setup (`d_main.cpp:3421` vs 3300) and is refused silently when the key or command is already bound (`c_bind.cpp:535-545`).

## Diagnostics

The self-test, stack report, loadout probe, comic test, tally-art sweep and pbscale check live in `../joshs_arcade_doom_dev` (`CSH_DevTools`, a `StaticEventHandler`). Load it after the arcade for any run that reads them; the arcade compiles and plays without it and names none of its classes.

| Tool | Detail |
|---|---|
| `csh_selftest` 0/1/2 | Off / next map / every map, one second in. `CSH_Diagnostics` prints and stores in `csh_selftest_result`: memo check, pbscale head stats, stack presence (pb, gk, flame, ice), grade thresholds, zones, champions, Target Spy, DamNums, loadout and Service registration lines, cancel checks (`Cancel_SelfTest`) |
| `csh_debug_tallyart` 1/2 | Tally-art sweep at each fresh map: portrait coverage per search depth; 2 also lists the failures |
| `csh_intent_debug` | Also prints `csh_PBScale`'s table size and lookup counters and its ZoneMult check, at the session's first map |
| Stack report | `CSH_Report`: lump-length fingerprints, table coverage both ways (`monsterKeyed=false` for projectiles), PB archive name, gear tokens, cvars differing from the module's `csh_defaults.txt` |
| Readouts | `csh_debug_hitzones`, `_crits`, `_elements`, `_finishers`, `_style`, `_slowmo`, `_threat`, `_results`, `_comic`, `_loadout`, `_passes`, `_psprites`; `csh_intent_debug`, `csh_replay_debug` |
| Color codes | Use single-letter escapes (`\cj`); `\c[Gold]` printed literally |

## Generated assets

Edit the generator and rerun; Python libs at `E:/tmp/pylibs` (`pip install --target E:/tmp/pylibs`, run with `PYTHONPATH=E:/tmp/pylibs`).

| Generator | Output |
|---|---|
| `make_callouts.py` | 90 callout PNGs in `graphics/` (200x200, ~186x46 band at y=100, black outline); `--set ghost\|facet\|praetor\|all` adds the same 90 under `graphics/callouts/<set>/`, drawn by the set's renderer in `tools/themes/` (needs numpy, so run it with `C:/Users/e-bla/miniconda3/envs/computer/python.exe`) |
| `make_bloom_names.py` | `csh_classes/names_bloom.txt` from `Bloom.pk3`'s DECORATE |
| `make_game_names.py` | `csh_classes/names_games.txt` from the curated `tools/names/*.tsv` |
| `make_icons.py` | 5 element icons + hot variants (`graphics/cshicon`); Font Awesome geometry, rendered by `pda/tools/make_icons.py` (read only) |
| `make_font.py` | CSHARCADE (46 glyphs, `graphics/cshfont`, `fontdefs.txt`): Anton fitted to Impact's metrics, rendered by `pda/tools/make_font.py` (read only); `--set ghost\|facet\|praetor\|all` writes CSHGHOST (`graphics/cshfont/ghost/`, lumps CSHG*), ATFACET (`graphics/cshfont/facet/`, ATFC*) and ATPRAE (`graphics/cshfont/praetor/`, ATPR*): plain white glyphs, so TEXTCOLO ramps give them their colors; `--sheet DIR` |
| `make_themeart.py` | `--set ghost\|facet\|praetor\|all`: element icons (`graphics/cshicon/<set>/`), plate `cshstrip.png` 160x64 inset 20 (`graphics/panels/<set>/`); `--sheet DIR` |
| `make_sounds.py` | 27 WAVs in `sounds/arcade` (22 patches + 5 combos); `arcade_ding.ogg`, `arcade_headshot.ogg` are not generated |
| `parry/tools/make_sounds.py` | `sounds/cancel/cancel_clang.wav`, `cancel_perfect.wav` |
| `make_stings.py` | 6 sting WAVs + `comic_stings.txt`; RMS 0.65, tanh limit, peak 0.95; sources in `tools/stings-src` |
| `make_comic.py` | 84 words (`WORDS`, 27-color `PALETTE`) in `graphics/comic` + `comic_words.txt`; `save_centered` writes a grAb origin; `--set ghost\|facet\|praetor\|all` letters the same words with each set's renderer into `graphics/comic/<set>/` |
| `make_species.py`, `make_iwadnames.py`, `make_defaults.py`, `make_acs.py` | `csh_species.txt`, `csh_iwadnames.txt`, `../joshs_arcade_doom_dev/csh_defaults.txt`, `acs/CSHMODES.o` |
| `intent_sim/make_table.py`, `build_corpus.py` | `csh_attacks.txt`, `csh_projectiles.txt`, `csh_pbscale.txt` |

`make_callouts`, `make_comic`, `make_font` and `make_themeart` each take `--set <set> --root ../arcade_themes` for a theme module's set, drawn by its renderer under `../arcade_themes/tools/themes/` (`theme_plugin.py`); `--root` with one of the arcade's own sets draws it into that tree instead. `tools/fetch_fonts.py` downloads the typefaces of the arcade's own renderers.

`credits.txt` carries the Font Awesome Free attribution (CC BY 4.0 / SIL OFL 1.1).

`tools/audit_art_names.py`: 926 graphics, 81 short-name collision groups covering 742 files, all path-referenced; 759 unreferenced, all drawn by a name built at runtime (theme sets of callouts, comic words, icons and panels; font glyphs).

## Audit tools

| Tool | Checks |
|---|---|
| `audit_attack_table.py` | `csh_attacks.txt` schema, bounds, duplicates, sprite identity, manifest coverage |
| `audit_comments.py` | Essay-line budget per mod (arcade 17/17) |
| `audit_csh_owner.py` | Two mods declaring the same `csh_` cvar (the prefix is split with parry; a duplicate aborts the stack) |
| `audit_grid.py` | `PDA_Grid` layout, hit-testing, cursor and scroll across resolutions |
| `audit_pbscale.py` | `csh_pbscale.txt` schema, references, ranges, duplicates, coverage |
| `audit_strings.py` | Menu `$ID`s missing from LANGUAGE and unreferenced LANGUAGE ids |
| `audit_name_collisions.py` | Reserved ZScript keyword set |
| `audit_statscreen_bounds.py` | Results and PDA elements against CSHARCADE widths at 12 resolutions |
| `port_matrix.ps1` | Compiles against every installed port and reports the real minimum version |
| `survey_pb_coverage.py`, `survey_pb_windup.py` | PB surveys |

Plus the cvar, store, loadout, damage-type, headshot, pip and dependency audits named above.

## Engine and PB facts

| Fact | Source |
|---|---|
| `WorldThingDied` sets only Thing and Inflictor; `e.DamageType` is empty | VkDoom `events.cpp:692` |
| `InStateSequence` walks only memory-adjacent states; flickers across goto/A_Jump | VkDoom `p_mobj.cpp:469` |
| A hitscan puff spawns on the hitbox cylinder, about 1.0 radius from the axis | `p_map.cpp` (`trace.HitPos`) |
| `A_Die` calls `DamageMobj(null, null, ...)` with `DMG_FORCED`; `WorldThingDamaged` fires before death | VkDoom `actor.zs:1061-1064`, `events.cpp:758` |
| A non-static EventHandler skips `WorldLoaded` on savegame restore; map things' `WorldThingSpawned` fires after `WorldLoaded` | VkDoom `events.cpp` |
| `BlockThingsIterator` never returns projectiles (`MF_NOBLOCKMAP`); collect missiles in `WorldThingSpawned` | engine |
| A literal `class<T>` cast binds at compile time and cannot see DECORATE classes; use `FindOptionalInv`/`FindOptionalActor` (AllClasses walk) or a Name variable | `score.txt` `FindOptionalInv` |
| `EventHandler.Find` returns null for a StaticEventHandler; use `StaticEventHandler.Find` | `events.cpp:1638/1649` |
| A PB bullet can produce two passive `ModifyDamage` passes per tic | `MathNMixins.zsc` `GetLimbDamage`, `p_interaction.cpp:1179`; `csh_debug_passes` |
| PB leaves `GetTag()` unset on monsters; DamNums and DmgIndicatorsv2 expose no data | measured |
| `String.Split` appends to the array | VkDoom `zstring.cpp:1265-1291` |

## Play coverage

Callouts, floating score, HUD block, records and BEST, NEW RECORD, AIRSHOT, REVENGE, OVERKILL, HEADSHOT, cancel windows by both routes, PERFECT detection, PB hit zones, slow motion reaching actors, per-map record keys with titles, the intermission column.

Hexen and BlooM, live (`E:/tmp/gameprobe`, `E:/tmp/gameprobe_run.ps1`): every weapon of the Fighter, Cleric, Mage, Caleb and the marine scores; Spiked Gauntlets and BlooM Brass Knuckles show comic words, Hexen's third punch the heavy sting; CLEAVE, SKEWERED and TNT; cancels by the new routes; the Hexen carried bank; Mystic Urn, Dragonskin Bracers, and Berserk turning Caleb into the Werewolf. A PB run of the probe stalls at the helmet intro, with this build and the one before it.

Unconfirmed: elemental stacking, decay, pips and combos; glory-kill presentation; equipment callouts and cancel cooldown payout; the combo ring; parry values; reachability of top grades and large chains; cancel brackets and light; slow-motion legibility; the loadout hit path; projectile hit geometry. All scoring, grade and chain tuning is unplaytested arithmetic.

## Open defects

None.

## Open work

| Item | State |
|---|---|
| Attack tables | All 21 re-swept with the fixed sim and installed 2026-12-16 19:35 at the user's word (queues `E:/tmp/sim_batch/resweep_all.txt`, `resweep_new9.txt`; review `E:/tmp/sim3_tables/REVIEW_all.md`, `REVIEW_new9.md`; previous tables in `E:/tmp/resweep/arcade_tables_before`): every game keeps its monster types, leads moved a median 0 tics, walking-frame rows of hitscan monsters dropped out where the hit now lands in the attack, and `simwalk.txt` chains added rows (Total Chaos 1941 to 2966). A long sweep session stops some monsters landing anything (BlooM's `LostSoul_`, `GargoylSoul`; PB's `DamnedOneGK`, `DarkLordGK`, `DirectorGK`); each was measured alone (`gap_batch.sh`) after the sweep, the step any future sweep repeats for the review's lost classes. The sim fixes (`intent_sim/README.md`): the dummy is the player's size and carries no `NOTAUTOAIMED`, `simwalk.txt` walks every label an attack jumps into, a row that saw nothing at stand-off retries adjacent, a `+SPAWNCEILING` turret hangs from a ceiling, and a slow caster gets a longer trial (`TRIAL`). Rows the earlier gap passes gained: every Spider Mastermind (Doom's re-measured), Death Foretold's scientist, Brutal Wolfenstein's flame soldiers, BlooM's `Eeldercubus` and `Jojo`, Doom 64's `D64UE_Ninja_Scorpion`, Afterglow's `ZManslayer`, Total Chaos's `charred` and `headtick` (28 classes; its job runs `SETTLE=103 PERROW=1`), PB's `DamnedOneGK` and `DarkLordGK`, Doom's `ID24Banshee`, Siren's `RailBot`, Hexen's `Heresiarch` (`TRIAL=420`). No row, by design (each source-checked, list in PLAN.md LEFTOVERS): monsters with no attack of their own (the Pain Elementals with Argent's `ArgElemental`, summoners, slowing crystals, Siren's `Oil`, Golden Souls' `White_Small_Plant` whose shots have no Speed), monsters that explode on their first frame (Embers' Lost Souls, PB's suicide bombers and C crystals, Brutal Wolfenstein's kamikaze, BlooM's `ZombImp5`), and ones that remove themselves or never spawn |
| Conversions, live proof | `gameprobe_run.ps1 -Set '+set gp_direct "Inflictor:Type,..."'` kills a pool monster through each named inflictor (2026-12-10). Measured: Heretic staff punches and GAUNTLET swings, its rewards; Wolfenstein punch, hook, BLADE axe, grenade; Siren knife, kicks, grenade, and the flamethrower kept off THROWN; Ashes crowbar comic words, pipe bomb, boot knife; Total Chaos brick, a monster's bottle kept off, both dropped rewards; Doom 64 fists. Unverified: Wolfenstein punches to the head through its `HeadshotTarget*` actors, Total Chaos's swings (held tool), Doom 64's exit freeze and transit maps. The probe's own `FireWeapon` fires none of Siren's weapons and stalls switching in Doom 64, Wolfenstein and Ashes |
| Weapon mods over Doom II | Ids, moves, rewards, names and the headshot blacklist added 2026-12-19 for Russian Overkill, Guncaster, Trailblazer, Painslayer, MetaDoom, Hideous Destructor and Beautiful Doom, with Gun Bonsai's level-up. Proven live with `E:/tmp/arcwm/tools/probe_run.ps1` (`gp_direct` kills through each game's inflictors, fired melee where the probe's `FireWeapon` works, Hideous Destructor's bleed-out, Gun Bonsai through its `add-w-xp` Service; report `E:/tmp/arcwm/CHANGES.md`). Their attack tables were measured the same day and installed at the user's word ("install and continue"): `metadoom` 54 classes 369 rows, `hd` 30 of 31 classes 173 rows (BoneDrone's attack is its own death burst), `bdoom` 17 of 18 classes 128 rows (its Pain Elemental only spawns souls); review `E:/tmp/sim3_tables/REVIEW_wm3.md`, load proof `E:/tmp/sim_install/loadcheck.ps1 -Only metadoom` (0 unresolved, 0 drifted in each). Unmeasured: the Boner's drone attack, each reward given by `GiveInventory`, `PawnStrike` in play (citation only), Guncaster's and HD's fired weapons (the probe's `FireWeapon` fires none). The 2026-12-19 rounds (elements, untyped and fragment BLAST, the eight new kill words, minions, the mods' own rewards, MetaDoom's cancel refill, the swing art, HD's goggles, the status ticks, the Painslayer handler order) proven live with `E:/tmp/arcwm2/tools/run_all*.ps1` and the probe `E:/tmp/arcwm2/arcprobe*`, each beside a run of the untouched copy (report `E:/tmp/arcwm2/CHANGES.md`); `CSH_Game.Id()` measured at 0.05-0.07 us a call (100000 calls 5-7 ms, UZDoom 5.0.3), kept uncached. Unflown: RO's combo inputs (the probe gives and takes the trigger), the Macheterang's real return flight, Guncaster's Apocalypse cast, a netgame for Gun Bonsai |
| Doom 2016 family, Retribution, Golden Souls | Ids, moves, finishers, rewards, names and Praetor's `theme.for` added 2026-12-16. Proven live with the cancel probe (`E:/tmp/cancelprobe_suite.ps1`, every route and the glory and saw kills), their attack tables installed and loading with 0 unresolved (`E:/tmp/sim_install/loadcheck.ps1`), CANCEL naming the attack (D4D Doom Imp Ball, Zion Gunfire, Total Chaos Dogleap). Unproven live: D4D's dash overlay frames, Zion's `Pain` stagger in play, each reward given by `GiveInventory` (Zion's and Embers' health and armor run through their own scripts and caps) |
