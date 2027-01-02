# Josh's Arcade Doom

Arcade scoring for Doom: named hits, a chain multiplier, banked powerups, a grade per map and per-map records.

## Requirements

- GZDoom 4.12.2 or later, VKDoom or UZDoom. Tested in play on UZDoom 5.0.3.
- Load `joshs_arcade_doom.pk3` after your other mods, DamNums included.
- Optional: the PDA (`pda.pk3`, before or after this mod) for the results screen and SKILLS pages; `arcade_themes.pk3` for five game themes.
- AxeL Arcade DooM 1.2, which this mod forks, conflicts with it. Load one of the two.

Supported: Doom, Doom II, Plutonia, TNT, Legacy of Rust, Heretic, Hexen, BlooM, Total Chaos, Siren: Episode One, Doom 4: Titan, Doom 4: Argent, and these tested versions:

| Game | Version |
|---|---|
| Project Brutality | Staging 11-1-26 |
| Brutal Doom Platinum | 4.0 alpha |
| Brutal Doom | v21.14.0 |
| LiTDoom | 0.5 Beta |
| Brutal Doom Black Edition | 3.37 |
| Project MSX, with Project Malice | 0.2a, Update 5 |
| Pandemonia, with Anarchy, Insurrection and Renovation | 2.5.4.2 |
| Ashes 2063, Ashes: Afterglow | Enriched 2.23, Afterglow 1.10 |
| Brutal Wolfenstein | 7.0 |
| Doom 64: Unseen Evil, Doom 64 Retribution | 1.0.3, 1.5 |
| The Golden Souls Remastered | 1.0 |
| D4D (Doom 4 For Doom) | 3.0 Alpha 8.8 |
| Embers of Armageddon, Embers Eternal | 1.9.3 |
| Doom 4: Death Foretold | 2.5 BFG Edition |
| Doom 4: Zion | V8 Alpha |
| Doom 4 Vanilla | 2 |
| Russian Overkill, The Guncaster, The Trailblazer, Painslayer, MetaDoom, Beautiful Doom, over Doom II | git c984fe7, 5f44fc7, a7b7d68, a6e338d, 638444f, 96fcd0c |
| Hideous Destructor, over Doom II | 5.0.4a pre (git 2e4e686), UZDoom 5 only |

Pandemonia runs on GZDoom 4.12.2. Siren runs on UZDoom 5 with `siren_uzdoom5.pk3` loaded directly after it, or on GZDoom 4.12.2. D4D runs on UZDoom 5 with `d4d_uzdoom5.pk3` loaded directly after `3-D4D.pk3`, or on GZDoom 4.14.

Russian Overkill needs GZDoom 4.13.1 or later, or UZDoom; The Guncaster needs GZDoom 4.14.0 or later, or UZDoom. Neither loads on VKDoom.

## Use

| Control | Default | Effect |
|---|---|---|
| Spend Banked Powerup (`csh_usepower`) | Z | Uses your best banked powerup |
| Show Lifetime Totals (`csh_showstats`) | T | Prints lifetime totals and this map's score, par and grade to the console |

A default key another mod already uses stays with that mod. Rebind in Options > Josh's Arcade Doom > Controls.

## Scoring

Every hit that lands adds to your chain. The chain multiplier reaches x2 at 3 hits, x3 at 8, x4 at 15, x6 at 25 and x8 at 40, then rises by 1 every 4 hits. Taking damage ends the chain, and so does a pause between hits: 1.4 s at x1, longer at higher tiers, at most 6 s.

A hit scores each of its named shots times the multiplier. One callout shows per hit.

| Callout | Hit | Points |
|---|---|---|
| HEADSHOT! | The head | 100 |
| CANCEL! | A monster in its attack window (Cancels) | 120 |
| PERFECT CANCEL! | A cancel in the last 0.1 s before the blow | 250 |
| AIRSHOT! | A monster off the floor that cannot fly | 90 |
| POINT BLANK! | Within 96 map units | 40 |
| LONG SHOT! | Beyond 768 map units | 60 |
| OVERKILL! | A kill that deals at least half the monster's full health more than it had left | 150 |
| REVENGE! | The monster that last hurt you, within 10 s | 80 |
| BACKSTAB! | Melee from behind; off by default | 200 |
| PUNCH! | Fists | 115 |
| KICK! | A kick | 110 |
| SLIDE! | Your slide | 260 |
| KNIFE! | A knife or melee swing. Some games show their weapon's word: SAW!, SLASH!, BLADE!, MACHETE!, CLEAVE!, HAMMER!, MACE!, CABER!, BAT! | 130 |
| THROWN! | A thrown weapon | 140 |
| JUGGLE HEADSHOT! | The head of a monster in the air from your kick or slide | 250 |
| JUGGLE NUTSHOT! | The groin of a monster in the air from your kick or slide (Project Brutality) | 300 |
| SCOPED! | Through a scope | 50 |
| SIGHTED! | Down the sights | 30 |
| GLORY KILL! | A glory kill. Project Brutality without GloryKills says EXECUTION!. Some kills show their own word: BRUTALITY! (Project Brutality), SAW GLORY KILL!, CRUCIBLE!, BLOOD PUNCH! | 300 |
| KICKDOWN EXECUTION! | An execution of a monster your kick knocked down (Project Brutality) | 550 |
| WALL STOMP! | An execution of a zombieman or shotgunner against a wall (Project Brutality) | 450 |
| STEALTH KILL! | A punch to a monster that has not seen you (Brutal Doom v21; Platinum's chaingunner and Ubersoldat) | 500 |

With other mods:

| Callout | Mod | Points |
|---|---|---|
| PARRY!, RETURNED!, PARRY KILL! | Parry: the returned shot hits, returns twice, kills. Each caught shot also pays 350 | 220, 300, 260 |
| SOUL PUNT!, STAGGER!, JAMMED!, METEOR! | Parry | 180, 400, 320, 240 |
| METEOR! | Meteor Smash's combat smash | 240 a monster |
| SUPER METEOR! | Meteor Smash's super smash | 240 a monster, 1000 for the landing |
| INFERNO, CRYO, ELECTRO, TOXIC METEOR! | Meteor Smash's elements; SUPER before the element for the super smash | As METEOR! or SUPER METEOR! |
| SLIDE METEOR! | Meteor Smash, off a slide | 800 for the landing |
| COOKED! | Cook Grenades: a grenade cooked past half its fuse | 120 |
| LEVEL UP!! | Gun Bonsai: a weapon levels up; each level of a weapon type pays once. Single player only | 500 |
| DASH SLIDE!, DOUBLE DASH SLIDE! | Dash: a kill within 2 s of a slide's dash, its second dash | 450, 700 |
| ROLL KILL! | First Person Rolling: a kill by your own hit during a roll or within 2 s after it | 300 |
| DASH ROLL!, DOUBLE DASH ROLL! | Dash: the same after one Dash Roll, after two | 450, 700 |
| ROLL DODGE! | A shot passes over you mid-roll without hurting you, up to 3 a roll | 400 |
| TACKLE!, TACKLE KILL! | Rolling into a monster; the kill | 260, 350 |
| ROLL KICK!, ROLL PUNCH! | The first hit of a kick or punch pressed mid-roll, within about 1 s | 350 |
| DASH PUNCH! | Dash: the first hit of a Dash Punch | 400 |
| ROLL SHOT!, FLIP SHOT! | Bullet Time X: a kill mid-roll in bullet time; upside down in the back flip | 300, 500 |
| BUZZSAW!!!, DASH BUZZSAW!! | Each kill by the chainsaw's bite in a Buzzsaw roll; once a dash powered the saw | 400, 600 |

## Style

Style scores times the chain multiplier. Needs Style & Variety on.

Each weapon, fire mode or move new to the chain scores 150, from the second one on, up to 24 a chain.

The first four rows pay for a kill by your own hit.

| Kill | Points |
|---|---|
| TAUNT KILL!: within 2 s of a Project Brutality taunt | 300 |
| DASH KILL!: within 2 s of a dash (Project Brutality, D4D, Embers Eternal, Project MSX's evade) | 150 |
| SLIDE KILL!: during a slide or within 2 s after it | 300 |
| In slow motion or bullet time | 200 |
| SLIDE DODGE!: a shot passes over you mid-slide without hurting you, up to 3 a slide | 400 |
| JUMP DODGE!: a shot passes under you mid-jump without hurting you, up to 3 a jump | 400 |
| SPIDER SQUASH!!: your punch or kick lands on a monster clinging to a wall or ceiling, once a cling | 400 |
| CHAIN REACTION!: a barrel set off by another blast | 400 |
| SCENERY!!!: a barrel set off any other way | 100 |
| SHORT CIRCUIT!: a monster stunned by electricity | 300 |
| MELTED!!!: an acid kill that melts the body | 150 |
| SPREAD FIRE!, CHEMICAL FIRE!, TOXIC SMOKE!, LI-ION PUNCTURE! (Elements) | 250, 200, 150, 350 |
| PINNED!: a stake or bolt carries the body off (Painslayer) | 300 |
| SHATTER!: a frozen monster (Painslayer) | 250 |
| DEMON!: a kill in demon form (Painslayer) | 100 |
| GOOMBA STOMP!: you land on it or beside it (Guncaster) | 300 |
| BLAST JUMP!: the double jump's blast (Russian Overkill) | 300 |
| MEATHOOK!: the monster the meathook pulled you to, within 2 s (MetaDoom) | 300 |
| BOOMERANG!: the Macheterang on its way back (Trailblazer) | 250 |
| COMBO! with the combo's name: a named combo (Russian Overkill, Painslayer) | 400 |
| CURBSTOMP!!: your kick finishes a dying body: a crawler, a writhing or bleeding-out body (Brutal Doom, Project Brutality) | 300 |
| HUMAN SHIELD!: a monster's shot hits the body you hold, up to 4 a body (Brutal Doom) | 250 |
| SHIELD KILL!: a kill while you hold a body (Brutal Doom) | 300 |
| MEAT MISSILE!: a thrown body (Brutal Doom) | 350 |
| BACKSMACK!!: a melee hit from behind (Brutal Doom Platinum) | 300 |
| UPPERCUT!!: the fists' uppercut (Brutal Doom Platinum) | 250 |
| GOOMBA STOMP!: landing from a jump (Brutal Doom Platinum) | 300 |
| ROADKILL!!: your vehicle runs it down (Brutal Doom Platinum) | 250 |
| RIP AND TEAR!: the third kill in one rev of the chainsaw; 0.57 s without a saw hit ends the rev (Project Brutality) | 400 |

Allies you summon in Russian Overkill and Guncaster score their kills' base value for you.

## Chain rewards

- Each multiplier tier banks a powerup once per chain, when the chain also holds 5 kills per tier: x2 at 5 kills, x3 at 10, x4 at 15, x6 at 20, x8 at 25.
- The bank holds 3. A full bank trades its lowest tier's powerup for a higher tier's. Spend Banked Powerup uses the highest tier's.
- Defaults: x2 Overdrive (quad damage), x3 Adrenaline, x4 Soul Sphere, x6 Invulnerability, x8 and up Megasphere. Chain Rewards > Reward Per Tier changes them.
- Other games give their own equivalents. Hexen and Heretic bank their own artifacts. In the weapon mods, Overdrive, Invulnerability and Adrenaline give the mod's own quad damage, invulnerability and haste where it has one.

## Grades

Each map is graded on your score against its par. Par counts each monster you kill at its own value plus the named-hit and style points a strong player earns a kill.

- Under 10% of the map's monsters dead: no grade yet.
- 10% to 75%: the grade caps at D, rising to C, B and A as more of the map dies.
- 75% and up: no cap.

```
F  D  C  B  A  S  SS  SSS  SLAYER  WARLORD  DEMIGOD  ANNIHILATOR  APOCALYPSE  OMEGA
```

## Cancels

- A hit on a monster in its attack window cancels the attack and staggers the monster for 1.4 s. A staggered monster takes 25% more damage.
- A PERFECT CANCEL starts Bullet Time X, or 3 s of slow motion without it.
- In MetaDoom a cancel refills your equipment by 1.5 s, a perfect cancel by 4 s. With GloryKills the same time comes off the Flame Belch and Ice Bomb cooldowns, and a perfect cancel adds a Crucible charge.
- By default only melee, punches, kicks, air kicks and slides cancel, plus dropkicks (a kick out of a dash) and low blows in Project Brutality, and hits within 128 map units without it. Cancels > Gate Cancels To Only These Attacks sets which attacks cancel.

## Glory kills and executions

- A glory kill or execution scores its callout's points plus the monster's kill value, times the chain multiplier, and adds 3 to the chain.
- Executions within 7 s of each other form an execution chain. Each one after the first adds 50%.
- From the 5th in a row each calls out RIP AND TEAR.
- The 3rd banks x2's reward, the 6th x3's, the 9th x4's, the 12th x6's, the 15th and later x8's.

## Element combos

Fire, ice, shock, acid and blast damage build up on monsters. In the weapon mods an explosion with no element counts as blast. A combo scores times the chain multiplier:

| Combo | Callout | Points |
|---|---|---|
| Three or more elements on one monster | PRISM | 400 |
| Fire on a monster with acid | MELTDOWN | 260 |
| An explosion on a burning monster | FIRESTORM | 250 |
| Shock on a frozen monster | OVERLOAD | 240 |
| A heavy blow on a frozen monster | SHATTER | 220 |
| Fire on a burning monster | INFERNO | 180 |
| Any other pair | | 90 |

## Display

- Punches show comic words (POW!, BAM!).
- The incoming panel lists up to three shots closing on you, soonest first.
- With the PDA, each map ends on a results card. Records keep each map's best score and grade, and lifetime totals. A record with no grade takes the grade of your next run on that map, even one that scores lower.
- Screen & Sound > Arcade Theme picks the theme. Default: Doom. Follows Theme matches the PDA's theme or the game: Praetor in the Doom 4 family (D4D, Embers of Armageddon), Facet in Siren, the game themes with Arcade Themes.
- Screen & Sound > Arcade Callouts: Standard shows every callout, Fewer never shows the same callout twice on screen at once, Off shows none. Arcade HUD turns the score card, chain ring and threat panel off together. The PDA's UI tab has both under its arcade theme list.

## Settings

Options > Josh's Arcade Doom. Features holds a switch per system, Scoring a switch per shot type and loadout bonus, Cancels a switch per attack, Chain Rewards the reward per tier. Every switch is on except Backstabs and Use Them Automatically.

## Troubleshooting

On GZDoom 4.13 and later a monster's head can draw away from its hitbox. `csh_debug_hitzones 1` prints each hit's height. If head hits read low, lower `csh_headshot_zbias` (default 0); if high, raise it. If center hits miss, raise `csh_headshot_radius` (default 1.0). Both reset when the game restarts.

## Integrations

- Project Brutality: hit zones, moves, fire modes.
- PDA: results screen, SKILLS pages, theme choice.
- Arcade Themes: five game themes.
- Parry: parries score.
- GloryKills: executions score; cancels cut cooldowns.
- Bullet Time X: PERFECT cancels start bullet time.
- Thermal: imager shots x1.15.
- Satan's Recall: big chains and damage bursts of 2000 within 2 s replay; the chain clock waits while one plays.
- Champions: a champion kill 300, a Gold, Silver or Bronze champion 750.
- DamNums: element damage colors.
- Meteor Smash, Cook Grenades, Dash, First Person Rolling, Gun Bonsai: callouts under Scoring, With other mods.
- Elements: elemental kills under Style.

## Credits

- Fork of AxeL Arcade DooM 1.2 by Axel Moore, built on Mikk's Critical Shots.
- HUD projection and UI effects: Lewisk3's SBS library, unmodified; libeye by KeksDose.
- Every graphic and sound is made by a script in `tools/`, from scratch or from the sources in `credits.txt`, except the critical chime and the headshot sound, both from AxeL Arcade DooM 1.2.
- CSHARCADE font: Anton, SIL OFL 1.1 (`OFL.txt`). Callout and comic words: rendered in Impact.
- Element icons: Font Awesome 6 Free Solid (icons CC BY 4.0, fonts SIL OFL 1.1).
- Full list: `credits.txt`.

Maintainers: [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md).
