# Josh's Arcade Doom

An arcade scoring layer for Doom. Hits get named and scored, hits build a chain multiplier, each map gets a grade, and your best runs are saved per map.

It runs on any mod stack. The parts that read other mods (Project Brutality, Parryable Projectiles, Thermal Vision, GloryKills, Bullet Time X, Satan's Recall, Champions, DamNums) switch off when those mods are absent.

Scoring, grade and chain values are untested in play. Expect them to change.

Maintainers: see [AGENTS.md](AGENTS.md) for internals and [CLAUDE.md](CLAUDE.md) for working rules.

## Install

1. Load `joshs_arcade_doom.pk3` after your other mods, DamNums included.
2. If you use the PDA, load `pda.pk3` after this mod. The last one loaded draws the end-of-map screen.

```
uzdoom.exe -iwad DOOM2.WAD -file Project_Brutality.pk3 joshs_arcade_doom.pk3 pda.pk3
```

Requires GZDoom 4.12.2 or newer, UZDoom or VKDoom. Do not load AxeL Arcade DooM 1.2 alongside it; this mod is a fork of it and the two conflict.

## Games

Runs on Doom, Hexen and BlooM. Each game gets its own callout lettering, moves, rewards and names.

| | Doom | Hexen | BlooM |
|---|---|---|---|
| Theme | Impact callouts, the arcade font | carved blackletter and a carved serif on stone plates (the PDA's Grimoire) | dripping capitals and worn lettering on pipe-and-meat plates (the PDA's Charnel) |
| Beatdown fists | Brass Knuckles, PB's fists | Spiked Gauntlets | Brass Knuckles, the Werewolf's claws |
| KNIFE move | knife (PB) | CLEAVE: Timon's Axe, Hammer of Retribution, Mace of Contrition | SKEWERED: pitchfork |
| THROWN move | thrown axe or grenade (PB) | HURLED: thrown hammer, grenade flechette | TNT: dynamite, hand grenade |
| Chain rewards | Doom items | Hexen artifacts | BlooM's own items |
| Results | at the intermission | as the next map opens | at the intermission, or as the next map opens |
| Monster names | Tags | Tags | BlooM name table |

Screen & Sound -> Arcade Theme, or the PDA's REPLACE UI tab, picks Doom, Hexen, BlooM, Ghost, Phosphor, or a theme another mod adds. Auto wears the game's own theme, or the PDA theme's when you have chosen Grimoire, Charnel or GHOST. Ghost suits any game: Project Brutality's blue HUD on an early computer display, neon dot-matrix callouts, glass panels, and titles and results that decode in from figures. Phosphor suits any game: an old IBM green-screen, one green at four intensities, soft glowing text behind a honeycomb mesh, text that types in behind a cursor, and callouts that switch on and off like a CRT. The theme covers every callout, the beatdown words, the score card, the threat panel, the results card, the map title, element icons, the hitmarker and the cancel marks.

In a Hexen hub, banked rewards travel with you between maps. A hub map keeps its own score across visits.

## Scoring

Each hit is checked against the named shots below. One hit can earn several; their bonuses add together. The highest-priority one is shown as the callout.

| Callout | How you get it | Points |
|---|---|---|
| HEADSHOT! | Hit the head | 100 |
| CANCEL! | Hit a monster inside its attack window (see [Cancels](#cancels)) | 120 |
| PERFECT CANCEL! | A cancel in the last moment before the blow | 250 |
| AIRSHOT! | Target is off the ground | 90 |
| POINT BLANK! | Target within 96 map units (about three player widths) | 40 |
| LONG SHOT! | Target beyond 768 map units (about 24 player widths) | 60 |
| OVERKILL! | A shot with another callout whose damage exceeds the monster's remaining health by half its full health (at least 20) | 150 |
| REVENGE! | Hit whatever last hurt you | 80 |
| BACKSTAB! | Melee from behind; off by default | 200 |
| PUNCH! | Project Brutality fists | 115 |
| KICK! | Project Brutality kick | 110 |
| KNIFE! | Quick melee with the knife | 130 |
| THROWN! | A thrown axe or grenade; Hexen HURLED!, BlooM TNT! | 140 |
| SCOPED! | Fired through a scope | 50 |
| SIGHTED! | Fired down the sights | 30 |
| PARRY! | A parried shot lands | 220 |
| RETURNED! | A parried shot hits the monster that fired it | 300 |
| PARRY KILL! | A parried shot kills what it hits | 260 |
| SOUL PUNT! | The parried thing was a lost soul | 180 |
| GLORY KILL! | An execution (see [Glory kills](#glory-kills)) | 300 |

The four parry callouts need the Parryable Projectiles mod and Features -> Parry Scoring on.

Point values are multiplied by the chain multiplier. Named shots also raise the hit's damage; the combined damage multiplier is capped at x12.

### Loadout bonuses

Three conditions multiply what a shot already earned. They have no callout and no points of their own. Thermal and Night Vision pay x1.15 once between them; Alt Fire's x1.25 stacks on top (x1.44 with both).

| Condition | When | Multiplier |
|---|---|---|
| Thermal | Shot taken through the Thermal Vision mod's imager | x1.15 |
| Night Vision | Shot taken through light-amp goggles (PB goggles, PB railgun imager, Doom's pickup) | x1.15 |
| Alt Fire | Shot from the weapon's alternate attack | x1.25 |

Toggles: What Scores -> Loadout Bonuses, Thermal And Night Vision, Alternate Attacks.

With What Scores -> Name The Fire Mode on, the line under a callout names your Project Brutality fire mode (BURST, NUKAGE, and so on). Switching mode mid-chain counts as a new damage source for [Style](#style).

### Head zones

Head height and width are set per monster. Splash damage does not score headshots.

On a Project Brutality weapon, PB's hit zone decides: a PB head hit is a headshot, a PB body hit is not. A PB headshot scores twice a body hit. Every other weapon uses this mod's head-zone geometry.

## Chain

Every hit that lands adds one to the chain, at most once per monster every 0.3 s. The multiplier climbs at set counts:

| Chain | Multiplier |
|---|---|
| 3 | x2 |
| 8 | x3 |
| 15 | x4 |
| 25 | x6 |
| 40 | x8 |

Past 40 it rises by one every 4 hits.

The chain breaks when you take damage or go too long without a hit. The time allowed starts at 1.4 s and grows with the multiplier: 1.9 s at x2, 3.6 s at x6, up to 6 s.

## Chain rewards

Crossing a multiplier tier banks a powerup. Press Z to spend the best one held. You can hold up to 3.

| Tier | Default reward | Lasts |
|---|---|---|
| x2 | Overdrive (quad damage) | 10 s |
| x3 | Adrenaline (speed) | 18 s |
| x4 | Soul Sphere | instant |
| x6 | Invulnerability | 8 s |
| x8 and up | Megasphere | instant |

Chain Rewards -> Which tiers pay out sets each tier to one of 15 rewards or Nothing. Chain Rewards -> Use Them Automatically spends each reward as it is banked.

In Hexen the slots give artifacts, used when spent: Mystic Urn (x4 default), Mystic Ambit Incant (x8 default), Krater of Might, Disc of Repulsion, Dark Servant, Torch, Wings of Wrath, Quartz Flask, Dragonskin Bracers, Boots of Speed. One that cannot be used yet stays in your artifact bar. In BlooM, Berserk turns Caleb into the Werewolf.

## Grades

Each map is graded on your score against par.

- Par is built from the monsters you killed, so the grade measures how you killed them.
- Par is adjusted for skill level: a harder skill needs less score for the same grade.
- Clearing less than 75% of the map's monsters caps the grade at A.

```
F  D  C  B  A  S  SS  SSS  SLAYER  WARLORD  DEMIGOD  ANNIHILATOR  APOCALYPSE  OMEGA
```

An average chain of 12 grades about B; 20 grades about A.

Across a mapset you also get a best grade and an average grade.

## Style

Each damage source you have not used yet in the current chain scores 150 x the chain multiplier, from the second source onward, up to 24 sources per chain. Every weapon is a source; each fire mode of a weapon is a separate source. Kicks count as one source, as do knives and thrown weapons.

Situational kills:

| Kill | Points | Callout |
|---|---|---|
| Within 2 s of a Project Brutality taunt | 300 | yes |
| Within 2 s of a dash | 150 | yes |
| Any kill during slow motion or bullet time | 200 | no |

Toggle: Features -> Style & Variety.

## Cancels

Hit a monster during its attack window and the attack is cancelled: the monster staggers for about 1.4 s and your hit does x1.25 damage. A hit in the last 0.1 s before the blow is a PERFECT CANCEL, x1.15 more.

The window is a countdown to each attack's blow, timed per attack from a measured table.

### Routes

With Cancels -> Earned Cancels Only on (default), a cancel needs one of:

- Melee: a kick, punch or knife; without PB, any melee weapon's hit. Toggle: Cancels -> By Melee.
- A low blow: a shot to the groin, which requires Project Brutality's hit zones. A groin hit cancels 40% of the time; the damage lands either way. Toggle: Cancels -> By A Low Blow.
- Without PB: a hit from within 128 map units (four player widths). Toggle: Cancels -> By A Point-Blank Hit.

With Earned Cancels Only off, any hit in the window cancels.

### Feedback

Nothing warns you an attack is coming. You get:

- A sound when a cancel lands, with a different one for PERFECT. Cancels -> Cancel Volume.
- A mark on the crosshair when the monster you aim at can be cancelled now; gold when the hit would be PERFECT. Incoming -> Cancel Mark On The Crosshair.
- A count of cancelable monsters on the Incoming panel.
- A glow and corner brackets on the staggered monster. Cancels -> Glow On A Staggered Monster; Screen & Sound -> Mark Staggered Monsters.
- The callout names the route and the cancelled attack, for example `LOW BLOW  MANCUBUS FLAME`.

### Payouts

- A parried shot that hits its sender opens a 0.6 s cancel window on that monster. Needs Parryable Projectiles.
- A PERFECT cancel starts Bullet Time X if it is installed; otherwise it starts this mod's own slow motion.
- A PERFECT cancel pays one Crucible charge (GloryKills).
- Cancels cut the GloryKills flame belch and ice bomb cooldowns: 1.5 s, or 4 s for a PERFECT.

### Slow motion

The built-in slow motion slows monsters and projectiles to a quarter speed for 3 s. You stay at full speed. Each cancel adds fuel (half a charge, a full charge for PERFECT, at most 4 charges held); each slowdown spends one charge. Only PERFECT cancels trigger it. Toggle: Features -> Slow Motion.

## Glory kills

Executions (Project Brutality fatalities or the GloryKills add-on, including Crucible and Blood Punch) score 300 each on their own chain. At 5 in a row the callout becomes RIP AND TEAR. Every 3 bank a reward. An execution keeps your shooting chain alive while it plays.

Toggle: Features -> Glory Kill Scoring.

## Elemental status

Fire, ice, shock, acid and blast build up on monsters from damage other mods deal, and fade once that damage stops. Element combos score, multiplied by the chain multiplier:

| Combo | Callout | Points |
|---|---|---|
| Three or more elements on one monster | PRISM | 400 |
| Fire into a monster with acid | MELTDOWN | 260 |
| Explosion into a burning monster | FIRESTORM | 250 |
| Shock into a frozen monster | OVERLOAD | 240 |
| A heavy blow (explosion, melee, kick, super shotgun, saw, shrapnel) into a frozen monster | SHATTER | 220 |
| Fire stacked on a burning monster | INFERNO | 180 |
| Any other pair of elements | text line | 90; +45 each for a parried shot, a cancel, a boss |

Acid is Project Brutality's `Disintegrate` damage; blast is its explosives. Nothing happens without a mod dealing these damage types.

An icon over each affected monster shows its status within 1536 map units (about 48 player widths); closer in it adds the damage taken, and closer still the stacks left. A dimmed icon means the status is no longer being refreshed.

Toggles: Features -> Elemental Status, Elemental Combos; Screen & Sound -> Elemental Pips, Pip Size.

## Champions

With the Champions mod loaded, killing a champion pays 300; a Gold, Silver or Bronze champion pays 750. Toggle: Features -> Champions.

## Batman beatdowns

When a punch is the hit's callout, a comic word (POW!, BAM!) appears behind the monster with a brass sting, in place of the callout popup. Fists: Doom's Brass Knuckles, Project Brutality's fists, Hexen's Spiked Gauntlets, BlooM's Brass Knuckles and the Werewolf's claws. A berserk punch, Hexen's third punch in a row and every claw play the heavy sting. A punch that kills outright shows OVERKILL! instead.

Batman Beatdowns menu: Comic Word On Punches, Sting Volume, Try One Now (puts a word on the monster you are looking at).

## Incoming panel

Names up to three damaging projectiles closing on you, soonest first, within 1400 map units (about 44 player widths). With PB a row names the shot; elsewhere it names the monster that fired it. Shots arriving in under 0.2 s are left off. It can also count monsters aiming at you and monsters you can cancel.

Incoming menu: panel on/off, both counts, size, banner or column layout, X/Y position, crosshair cancel mark and its size.

## Instant replays

With Satan's Recall loaded, big chains and damage bursts are handed to it as replay highlights. Toggle: Features -> Replays For Combos And Big Damage. The chain's clock waits while a replay plays.

## On screen

| Element | Settings |
|---|---|
| Callouts: shot name, multiplier earned, points | Screen & Sound: on/off, size, most at once, style and equipment callouts, sting volume |
| Damage floaters | Screen & Sound -> Damage Floaters |
| Hitmarkers, gold on a kill | Screen & Sound -> Hitmarkers |
| Chain ring: time left on the chain | Screen & Sound -> Chain Ring: off, at the crosshair, on the score card |
| Score card: score, multiplier, banked powerup, record to beat | Score HUD: on/off, panel, scale, side, X/Y |
| Map title card | Screen & Sound -> Map Title Card, Card Size |

Once you pass the record, the score card's BEST line shows how far ahead of it you are.

### DamNums

With DamNums loaded, Project Brutality damage types get their own number colours: fire orange, ice cyan, shock yellow, acid green, and so on. Ordinary gunfire keeps your DamNums colour.

## Results screen

At the end of a map: score, grade, kills, headshots, best chain, style count, the weapon that finished the most monsters, a chart of kills per damage source, hits per body zone, damage per element, and every monster you killed with its count. FLAWLESS appears if nothing hurt you.

MONSTERS (shown in "Instead of the level tally" mode) counts every monster that died, infighting and the environment included; KILLS counts yours.

With the PDA loaded, the PDA draws this screen. Without it, this mod draws a simpler card.

A map left with no intermission (every Hexen map, BlooM's last maps and interludes) shows its card for 10 seconds as the next map opens.

Results & Records menu:

| Setting | Does |
|---|---|
| Results Screen | End-of-map results on or off |
| Results Screen Mode | Where it appears: in place of the level tally (default), after it, or before it |
| Show The Source Chart | Damage-source chart on or off |

The first key finishes the count-up; the next one moves on.

## Records

Per-map best score and grade, plus lifetime score, kills, headshots and best chain. Progress saves every 20 s during play, so dying or quitting keeps the run.

With Results & Records -> One Record Per Mapset on (default), each mapset's MAP01 keeps its own record. Up to 200 map records are kept; the lowest score is dropped first.

Each record shows the map's own title. A map that only inherits the IWAD's level name shows a blank title. You also get a total per mapset and a count of its maps you have scored.

## SKILLS pages

With the PDA loaded, its SKILLS destination carries two groups from this mod, each figure read from your current settings:

- ARCADE: SCORING, THE CHAIN, THE DAMAGE HUD, STYLE, ELEMENTS, GLORY KILLS, BEATDOWNS
- CANCEL: CANCELS, THE WINDOW, NO WARNING

STYLE, ELEMENTS, BEATDOWNS and the CANCEL group are hidden while their feature is switched off; the other pages always show.

## Controls

| Key | Does |
|---|---|
| Z | Spend your best banked powerup |
| C | Show map records and your current run |
| T | Print lifetime totals to the console |

A default key is skipped when another mod already uses it. Rebind in Options -> Josh's Arcade Doom -> Controls, or in Options -> Customize Controls.

## Settings

Options -> Josh's Arcade Doom:

| Page | Holds |
|---|---|
| How It Works | Short rules summary |
| Quick toggles | Scoring, callout popups, score HUD |
| Features | Whole systems on or off: scoring, style, hit zones, elements, slow motion, chain rewards, champions, glory kills, parry scoring, instant replays |
| What Scores | Each named shot, loadout bonuses, fire-mode label |
| Batman Beatdowns | Comic words and their sting |
| Cancels | Cancels, PERFECT cancels, earned routes, glow, volume |
| Incoming | Threat panel and crosshair cancel mark |
| Screen & Sound | Callouts, floaters, hitmarkers, marks, chain ring, pips, stings, title card |
| Score HUD | Score card placement and size |
| The Device | Unlock All Bestiary And Armory Entries (PDA) |
| Results & Records | Results screen and saved records |
| Chain Rewards | Rewards on/off, auto-spend, reward per tier |
| Controls | Key binds |

Balance values (points, chain counts, grade thresholds, windows) are console variables listed in `cvarinfo.txt` below the DESIGN CONSTANTS banner. Set one at the console; it resets to the shipped value on restart.

## Troubleshooting

### Headshots

GZDoom 4.13 and later can draw a monster's head away from its hitbox (ZDoom issue 2759). To correct it at the console:

1. `csh_debug_hitzones 1`, then shoot a few heads. Each hit prints its height and offset.
2. Head hits reading low: lower `csh_headshot_zbias` (a fraction of monster height; default 0). Reading high: raise it.
3. Centre hits rejected: raise `csh_headshot_radius` (a multiple of each monster's head width; default 1.0).
4. `csh_debug_hitzones 0`.

Project Brutality weapons use PB's own hit zones and are unaffected.

### Diagnostics

`csh_selftest 1` reports on the next map load (`2` on every load): monster and cancelable counts, whether Project Brutality and GloryKills were found, and the score each grade needs on this map.

Console readouts:

| Command | Prints |
|---|---|
| `csh_debug_hitzones 1` | Each hit's zone geometry |
| `csh_debug_crits 1` | Cancel timing |
| `csh_debug_elements 1` | Element damage |
| `csh_debug_finishers 1` | Glory kills and parries |
| `csh_stackreport` | Loaded mods and settings changed from the defaults |

## Credits

- Fork of AxeL Arcade DooM 1.2 by Axel Moore, built on Mikk's Critical Shots.
- HUD projection and UI effects by Lewisk3, used unmodified.
- Element icons from Font Awesome 6 Free Solid (icons CC BY 4.0, fonts SIL OFL 1.1).
- Callouts, element icons, the arcade font, comic words and the callout sounds are generated by scripts in `tools/`. Comic stings are recordings conditioned by `tools/make_stings.py`.
- Inherited 1.2 effects and sounds: see `credits.txt`.
