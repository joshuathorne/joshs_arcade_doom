# Josh's Arcade Doom

An arcade scoring layer for Doom. Hits get named and scored, hits build a chain multiplier, each map gets a grade, and your best runs are saved per map.

It runs on any mod stack. The parts that read other mods (Project Brutality, Parryable Projectiles, Thermal Vision, GloryKills, Bullet Time X, Satan's Recall, Champions, DamNums) switch off when those mods are absent.

Scoring, grade and chain values are untested in play. Expect them to change.

Maintainers: see [AGENTS.md](AGENTS.md) for internals and [CLAUDE.md](CLAUDE.md) for working rules.

## Install

1. Load `joshs_arcade_doom.pk3` after your other mods, DamNums included.
2. For the end-of-map results screen, load the PDA (`pda.pk3`), before or after this mod.

```
uzdoom.exe -iwad DOOM2.WAD -file Project_Brutality.pk3 joshs_arcade_doom.pk3 pda.pk3
```

Requires GZDoom 4.12.2 or newer, UZDoom or VKDoom. Do not load AxeL Arcade DooM 1.2 alongside it; this mod is a fork of it and the two conflict.

## Games

Runs on Doom with or without Project Brutality, Heretic, Hexen, BlooM, Doom 64: Unseen Evil, Doom 64 Retribution, Brutal Wolfenstein, Ashes, Total Chaos, Siren, The Golden Souls, and the Doom 4 games: D4D, Embers of Armageddon, Death Foretold, Titan, Argent, Zion and Doom 4 Vanilla. Each game gets its own moves, rewards and names; three of them:

| | Doom | Hexen | BlooM |
|---|---|---|---|
| Theme | Impact callouts, the arcade font | with `arcade_themes.pk3`, Grimoire: carved blackletter and a carved serif on stone plates (the PDA's Grimoire) | with `arcade_themes.pk3`, Charnel: dripping capitals and worn lettering on pipe-and-meat plates (the PDA's Charnel) |
| Beatdown fists | Brass Knuckles, PB's fists | Spiked Gauntlets | Brass Knuckles, the Werewolf's claws |
| KNIFE move | knife (PB) | CLEAVE: Timon's Axe, Hammer of Retribution, Mace of Contrition | SKEWERED: pitchfork |
| THROWN move | thrown axe or grenade (PB) | HURLED: thrown hammer, grenade flechette | TNT: dynamite, hand grenade |
| Chain rewards | Doom items | Hexen artifacts | BlooM's own items |
| Results | at the intermission | as the next map opens | at the intermission, or as the next map opens |
| Monster names | Tags | Tags | BlooM name table |

Screen & Sound -> Arcade Theme, or the PDA's UI tab, picks the arcade's theme. The arcade ships Doom, Facet, Ghost and Praetor, each matching the PDA's theme of that name (Doom matches DEFAULT); Praetor is also made for the Doom 4 games. `arcade_themes.pk3` adds Grimoire (Hexen, Heretic), Charnel (BlooM), Castle (Brutal Wolfenstein), Wasteland (Ashes) and Decay (Total Chaos). Follows Theme wears the theme that matches the PDA's theme, else the one made for the game, else Doom's. A chosen theme whose mod is not loaded follows the same way. A theme dresses the callouts, beatdown words, score card, threat panel, results card, map title, element icons, hitmarker and cancel marks.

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
| KICK! | A kick: Project Brutality, Brutal Doom Platinum, Brutal Wolfenstein, Siren | 110 |
| SLIDE! | A hit from your slide: Project Brutality, Brutal Doom Platinum, Brutal Wolfenstein; also every hit of a slide smash | 260 |
| KNIFE! | Quick melee with the knife | 130 |
| THROWN! | A thrown axe or grenade; Hexen HURLED!, BlooM TNT! | 140 |
| COOKED! | A grenade cooked through at least half its fuse, with the Cook Grenades mod; on top of THROWN! | 120 |
| SMASH! | Each monster a Meteor Smash hits, with the Meteor Smash mod; one callout per smash counts the hits. Launched off a ledge slide or within 2 s of a slide, it is SLIDE SMASH!: every hit scores SLIDE! too, and the landing scores 800 | 240 |
| SCOPED! | Fired through a scope | 50 |
| SIGHTED! | Fired down the sights | 30 |
| PARRY! | A parried shot lands | 220 |
| RETURNED! | A parried shot hits the monster that fired it | 300 |
| PARRY KILL! | A parried shot kills what it hits | 260 |
| SOUL PUNT! | The parried thing was a lost soul | 180 |
| STAGGER! | A returned shot staggers a boss | 400 |
| JAMMED! | A returned shot jams a boss's gun mid-volley | 320 |
| METEOR! | A shot kicked back from the air lands | 240 |
| GLORY KILL! | An execution (see [Glory kills](#glory-kills)) | 300 |
| SAW GLORY KILL! | A chainsaw kill in D4D, Embers of Armageddon, Death Foretold and Zion | 300 |

The seven parry callouts need the Parryable Projectiles mod and Features -> Parry Scoring on. RETURNED!, PARRY KILL!, SOUL PUNT!, STAGGER!, JAMMED! and METEOR! score 3x on a boss. Shots a Meteor Smash catches on its way down score no parry.

Point values are multiplied by the chain multiplier. Named shots also raise the hit's damage; the combined damage multiplier is capped at x12.

### Loadout bonuses

Three conditions multiply what a shot already earned. They have no callout and no points of their own. Thermal and Night Vision pay x1.15 once between them; Alt Fire's x1.25 stacks on top (x1.44 with both).

| Condition | When | Multiplier |
|---|---|---|
| Thermal | Shot taken through the Thermal Vision mod's imager | x1.15 |
| Night Vision | Shot taken through light-amp goggles (PB goggles, PB railgun imager, Doom's pickup) | x1.15 |
| Alt Fire | Shot from the weapon's alternate attack | x1.25 |

Toggles: Scoring -> Loadout Bonuses, Thermal And Night Vision, Alternate Attacks.

With Scoring -> Name The Fire Mode on, the line under a callout names your Project Brutality fire mode (BURST, NUKAGE, and so on). Switching mode mid-chain counts as a new damage source for [Style](#style).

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

Chain Rewards -> Reward Per Tier sets each tier to one of 15 rewards or Nothing. Chain Rewards -> Use Them Automatically spends each reward as it is banked.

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

Each damage source you have not used yet in the current chain scores 150 x the chain multiplier, from the second source onward, up to 24 sources per chain. Every weapon is a source; each fire mode of a weapon is a separate source. Kicks count as one source, as do slides, knives, thrown weapons and Meteor Smash.

Situational kills:

| Kill | Points | Callout |
|---|---|---|
| Within 2 s of a Project Brutality taunt | 300 | yes |
| Within 2 s of a dash: Project Brutality, D4D, Embers of Armageddon Eternal | 150 | yes |
| During a slide or within 2 s after it; one kill a slide | 300 | yes |
| Any kill during slow motion or bullet time | 200 | no |

A monster's shot that passes over you mid-slide, where it would have hit you standing, scores 400: SLIDE DODGE!, once a tic, up to 3 a slide.

Elemental kills, each kill once, the loudest kind first:

| Kill | Points | Callout | Comes from |
|---|---|---|---|
| By a punctured lithium-ion bank going up: its blast, fragments and fire | 350 | LI-ION PUNCTURE! | Elements' lithium-ion banks |
| By chemical fire: a burning crate, wreck, tank vent or goo | 200 | CHEMICAL FIRE! | Elements' chemical crates and goo |
| By a chemical fire's toxic smoke | 150 | TOXIC SMOKE! | Elements' burning crates |
| By a barrel's blast, the barrel set off by another blast | 400 | CHAIN REACTION! | Any barrel or pod; Elements' barrels and props |
| On a monster stunned by electricity | 300 | SHORT CIRCUIT! | Project Brutality's stun grenade; Elements' EMP |
| By fire caught from a burning monster | 250 | SPREAD FIRE! | Elements' fire |
| By acid that melts the body | 150 | MELTED!!! | Project Brutality's acid; Elements' toxic bursts |
| By a barrel's blast, the barrel set off any other way | 100 | SCENERY!!! | Any barrel or pod; Elements' barrels and props |

Kills of one kind in the same instant share one callout, the count above it. A monster's first hit from chemical fire, and its first from the smoke, show CHEMICAL FIRE! and TOXIC SMOKE! too, without points.

Slides: Project Brutality's crouch while running, Brutal Doom Platinum's kick while crouched, Brutal Wolfenstein's Slide key.

Toggle: Features -> Style & Variety.

## Cancels

Hit a monster during its attack window and the attack is canceled: the monster staggers for about 1.4 s and your hit does x1.25 damage. A hit in the last 0.1 s before the blow is a PERFECT CANCEL, x1.15 more.

The window is a countdown to each attack's blow, timed per attack from a measured table.

### Routes

With Cancels -> Gate Cancels To Only These Attacks on (default), a cancel needs one of the attacks switched on under it:

- Melee: a melee weapon's hit (Project Brutality's axe and chainsaw included), and the quick melee: Project Brutality's knife, Ashes' boot knife, Siren's quick knife, Brutal Wolfenstein's quick melee.
- Punch / Knuckles: fists, Doom's Brass Knuckles included, and the Doom 4 games' quick melee.
- Kick: a standing kick.
- Jump Kick: a kick in the air, or Project Brutality's kick out of a dash.
- Slide: a hit from your slide.
- Low Blow: a shot to the groin, which requires Project Brutality's hit zones. A groin hit cancels 40% of the time; the damage lands either way.
- Point-Blank Hit (Vanilla): without PB, a hit from within 128 map units (four player widths).

With the gate off, any hit in the window cancels.

### Feedback

Nothing warns you an attack is coming. You get:

- A sound when a cancel lands, with a different one for PERFECT. Screen & Sound -> Cancel Volume.
- Corner brackets on the staggered monster (Screen & Sound -> Mark Staggered Monsters) and a glow (Screen & Sound -> Glow On A Staggered Monster).
- The callout names the route and the canceled attack, for example `LOW BLOW  MANCUBUS FLAME`. A cancel landed with a kick, punch, knife or slide shows that move's callout.

### Payouts

- A parried shot that hits its sender opens a 0.6 s cancel window on that monster. Needs Parryable Projectiles.
- A PERFECT cancel starts Bullet Time X if it is installed; otherwise it starts this mod's own slow motion.
- A PERFECT cancel pays one Crucible charge (GloryKills).
- Cancels cut the GloryKills flame belch and ice bomb cooldowns: 1.5 s, or 4 s for a PERFECT.

### Slow motion

The built-in slow motion slows monsters and projectiles to a quarter speed for 3 s. You stay at full speed. Every PERFECT cancel starts it. Toggle: Features -> Slow Motion.

## Glory kills

Executions (Project Brutality fatalities or the GloryKills add-on, including Crucible and Blood Punch) score 300 each on their own chain, as do glory kills and chainsaw kills in D4D, Embers of Armageddon, Death Foretold and Zion; a chainsaw kill calls out SAW GLORY KILL. At 5 in a row the callout becomes RIP AND TEAR. Every 3 bank a reward. An execution keeps your shooting chain alive while it plays.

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

Toggle: Batman Beatdowns -> Comic Word On Punches. The sting follows Screen & Sound -> Callout Volume.

## Incoming panel

Names up to three damaging projectiles closing on you, soonest first, within 1400 map units (about 44 player widths). With PB a row names the shot; elsewhere it names the monster that fired it. Shots arriving in under 0.2 s are left off. It can also count monsters aiming at you.

Incoming menu: panel on/off, the aiming count, size, banner or column layout, X/Y position.

## Instant replays

With Satan's Recall loaded, big chains and damage bursts add to the replay moment they land in. A moment needs kills worth at least half its trigger. Toggle: Features -> Replays Of Big Chains. The chain's clock waits while a replay plays.

## DamNums

With DamNums loaded, Project Brutality damage types get their own number colors: fire orange, ice cyan, shock yellow, acid green, and so on. Ordinary gunfire keeps your DamNums color.

## Results screen

With the PDA loaded, the end of a map shows: score, grade, kills, headshots, best chain, style count, hits per body zone, damage per element, and every monster you killed with its count. FLAWLESS appears if nothing hurt you. Without the PDA, the game's own level tally shows.

MONSTERS (shown in "Instead of the level tally" mode) counts every monster that died, infighting and the environment included; KILLS counts yours.

A map left with no intermission (every Hexen map, BlooM's last maps and interludes) shows its card for 10 seconds as the next map opens.

Results & Records menu:

| Setting | Does |
|---|---|
| Results Screen Mode | Where the PDA's results screen appears: in place of the level tally (default), after it, or before it |

The first key finishes the count-up; the next one moves on.

## Records

Per-map best score and grade, plus lifetime score, kills, headshots and best chain. Progress saves every 20 s during play, so dying or quitting keeps the run.

Each mapset's MAP01 keeps its own record. Up to 200 map records are kept; the lowest score is dropped first.

Each record shows the map's own title. A map that only inherits the IWAD's level name shows a blank title. You also get a total per mapset and a count of its maps you have scored.

## SKILLS pages

With the PDA loaded, its SKILLS destination carries an ARCADE group, each figure read from your current settings: SCORING, COMBOS, BANKING POWERUPS, STYLE, ELEMENTS, BEATDOWNS, CANCELS, THEMES, INTEGRATIONS, REASONING, DEVELOPERS. INTEGRATIONS names each mod this one reads and what it adds, loaded or not.

Under Project Brutality it also carries GLORY KILLS. With GloryKills loaded that is a group of EXECUTIONS, BLOOD PUNCH, CRUCIBLE, FLAME BELCH, ICE BOMB and SCORING, read from GloryKills' own settings; without it, and in D4D, Embers of Armageddon, Death Foretold and Zion, one page of scoring.

A page is hidden while its feature is switched off. BEATDOWNS is hidden in Siren.

## Controls

| Key | Does |
|---|---|
| Z | Spend your best banked powerup |
| C | Show your current run's results card |
| T | Print lifetime totals to the console |

A default key is skipped when another mod already uses it. Rebind in Options -> Josh's Arcade Doom -> Controls, or in Options -> Customize Controls.

## Troubleshooting

### Headshots

GZDoom 4.13 and later can draw a monster's head away from its hitbox (ZDoom issue 2759). To correct it at the console:

1. `csh_debug_hitzones 1`, then shoot a few heads. Each hit prints its height and offset.
2. Head hits reading low: lower `csh_headshot_zbias` (a fraction of monster height; default 0). Reading high: raise it.
3. Center hits rejected: raise `csh_headshot_radius` (a multiple of each monster's head width; default 1.0).
4. `csh_debug_hitzones 0`.

Project Brutality weapons use PB's own hit zones and are unaffected.

## Credits

- Fork of AxeL Arcade DooM 1.2 by Axel Moore, built on Mikk's Critical Shots.
- HUD projection and UI effects by Lewisk3, used unmodified.
- Element icons from Font Awesome 6 Free Solid (icons CC BY 4.0, fonts SIL OFL 1.1).
- Callouts, element icons, the arcade font, comic words and the callout sounds are generated by scripts in `tools/`. Comic stings are recordings conditioned by `tools/make_stings.py`.
- Inherited 1.2 effects and sounds: see `credits.txt`.
