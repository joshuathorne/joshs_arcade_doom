# Josh's Arcade Doom

An arcade scoring layer for Doom. Hits get named and scored, kills build a
multiplier, maps get graded, and your best runs are saved per map.

It sits on top of whatever you already play. Project Brutality is what it was
built against, but nothing is required. The parts that read other mods switch
themselves off when those mods aren't there.

## Install

Drop `joshs_arcade_doom.pk3` in with your other mods and load it **last**.

```
uzdoom.exe -iwad DOOM2.WAD -file Project_Brutality.pk3 joshs_arcade_doom.pk3
```

Needs GZDoom 4.12 or newer, or any recent fork (UZDoom, VKDoom). Don't load
AxeL Arcade DooM 1.2 at the same time. This is a fork of it and they clash.

## Scoring

Every hit is checked against a list of named shots. One hit can earn several,
and the bonuses add up rather than replacing each other.

| Shot | How you get it |
|---|---|
| Headshot | Hit in the head |
| Critical | Hit a monster while it's winding up an attack |
| Perfect | The same, in the first moments of the windup |
| Airshot | Target off the ground |
| Point Blank | Very close |
| Long Shot | Very far |
| Overkill | Far more damage than the monster had left |
| Revenge | Hitting back at whatever just hurt you |
| Backstab | Melee from behind (off by default) |
| Kick | Project Brutality's kick, in any of its forms |
| Knife | Quick melee with the knife |
| Thrown | A thrown axe or grenade |
| Scoped | Fired down a scope |
| Sighted | Fired down the sights |
| Parry | Landing a shot you parried back |
| Returned | A parried shot that hit the monster that fired it |
| Parry Kill | A parried shot that killed what it hit |
| Soul Punt | The thing you parried was a lost soul |

The last four need the Parryable Projectiles mod loaded. Without it they
simply never fire — nothing breaks.

### How you were set up

Three more things are counted, and they behave differently to everything above:
they are true for *every* shot you take while they are on, so they never shout.
They are tallied on the SKILLS page and they multiply what a shot earned on its
own merits.

| Condition | How you get it |
|---|---|
| Thermal | The shot was taken through the thermal imager |
| Night Vision | The shot was taken through light-amp goggles |
| Alt Fire | The shot came from the weapon's alternate attack |

A multiplier rather than points, deliberately: a headshot through the imager is
worth more than a headshot, and a body shot through it is worth what a body
shot is worth. The equipment is credit on a good shot, not a reward for
wearing it. Thermal needs the Thermal Vision mod; night vision works with
Project Brutality's goggles, its railgun imager, or the plain Doom pickup.

Your **fire mode** is named on the line under a callout where it can be read —
BURST, FULL BLAST, NUKAGE — and switching mode mid-chain counts as a new way of
dealing damage, so clearing a room in two modes is worth more than either
alone. Every weapon Project Brutality gives a mode to is named — the rocket
launcher's homing rockets, the grenade launcher's five shell types, the
shotgun's slug, the minigun's triple barrel, the cryo rifle's beam, and the
rest. Anything a future weapon keeps somewhere unreadable goes unnamed rather
than being guessed at. The gun's own name is
left off that line on purpose: you are holding it, and printing it on every
callout put a second word on screen for every hit.

Head zones are set per monster rather than one height for everything, so a
Mancubus and a Revenant have different heads. Splash damage can't score a
headshot by default, because an explosion hits everything in the same spot.

### The chain

Kills and named shots build a multiplier. The window starts at about a second
and a half and grows with the multiplier you have built, so clearing a mob and
walking to the next group does not cost you the chain. Taking damage still
breaks it.

| Hits | Multiplier |
|---|---|
| 3 | x2 |
| 8 | x3 |
| 15 | x4 |
| 25 | x6 |
| 40 | x8 |

Past x8 it keeps going up, one per few hits, with no real ceiling.

### Grades

Each map is graded on how much you scored against what the map was worth. The
target is built from the monsters that actually spawned, so it fits the map
instead of using a fixed number. It's corrected for two things: map size, so a
big map doesn't grade higher for the same play, and difficulty, so a score on
Nightmare isn't judged against the same bar as the same score on Hurt Me
Plenty.

You also get campaign grades across a whole mapset - your best grade anywhere
in it, and your average.

```
D · C · B · A · S · SS · SSS · SLAYER · WARLORD · DEMIGOD · ANNIHILATOR · APOCALYPSE · OMEGA
```

## Style

Holding one trigger is the boring way to play Doom, so variety scores.

Every hit is identified by what dealt it. The first time a chain uses a source
it has not used yet, that scores, at the chain multiplier. A kick, a knife, a
thrown axe and each separate weapon all count as different ways of doing it, so
a chain built out of five things is worth far more than the same chain built out
of one.

Kicks count as one source however you throw them, not five. The same goes for
the knife and for thrown weapons. The point is variety, not repetition in
different postures.

Three kinds of kill score for the situation rather than the hit:

| Kill | Worth it for |
|---|---|
| After a taunt | Taunting, then killing before you recover |
| Out of a dash | Killing within a moment of dashing |
| In slow motion | Any kill while time is slowed |

Slow-motion kills pay without a callout, because a three-second slowdown can
cover several kills and a popup on each would bury the thing you are meant to
be watching.

The taunt and dash come from Project Brutality. Nothing here breaks without it,
and the variety scoring works with any mod at all. Options -> Josh's Arcade
Doom -> Style & Variety.

One honest limit: a weapon's alt fire often cannot be told apart from its
primary, because many of them fire exactly the same thing. Variety counts
sources, not trigger modes.

## Cancels

*In this mod since 2026-11-22. It lived in `parry_cancel` for a while, which
put the system in one archive and the scoring that reads it in another; it
names nothing of that mod's, so moving it back was a relocation. The parry mod
still opens a window when you return a monster's own shot, reaching the
controller through a `Name` and its `args` rather than naming a class here.*

Beat a monster to its own blow and the attack **does not happen**: it is
cancelled, the monster staggers, and your hit lands harder. Landing it in the
last instants before the blow is a PERFECT, worth more again.

It used to be called a cancel, and the rename is the mechanic getting an
honest name — what you are doing is deleting an attack from the fight.

### A cancel is something you DO

This is the part that was wrong until now. Any damage landing inside a
monster's window used to cancel its attack, and measured live, 12-19 of 54
monsters are cancelable at any instant — so sustained fire cancelled things
constantly, by accident, and no amount of on-screen feedback could explain it.
Nothing was being explained: the player had made no choice.

Two routes, and both are deliberate acts:

- **Melee** — a kick, a punch or the knife. You have to close on something
  that is about to hit you, and being late means wearing the attack. The same
  commitment, the same range and the same triggers as a parry, so the two
  mechanics are one grammar instead of two unrelated systems.
- **A low blow** — a shot to the groin. Project Brutality picks the zone from
  each monster's *own* authored hitbox and reports it as damage type `Dick`
  (`MathNMixins.zsc:494-500`), so this needs no geometry here and is correct
  for every monster in the stack. It is the ranged route: aim low on purpose,
  instead of at the head where everything else rewards you for aiming.

  **It is rolled, and it is the only route that is.** `csh_cancel_groin_chance`
  (40%) decides whether a qualifying hit cancels; a failed roll is simply a hit
  that did not cancel, and the damage still lands. The reason is reach: a low
  blow is the one cancel you can take from across the room, and landing it
  every time made it a button that wins the exchange rather than a thing that
  sometimes saves you. The melee routes are unrolled - they are already paid
  for in the distance you had to close. 100 restores the old behaviour.

  The roll is made at the CALL SITE in `ModifyDamage` and not inside
  `Cancel_Controller.CancelRoute`, which is `clearscope static`: the self-test
  calls that one to check the routing, and a clearscope function that consumed
  the gameplay RNG would both desync a netgame and make the test depend on the
  roll.

*Parry and Cancel → Earned Cancels Only* turns the gate off and restores
the old any-hit behaviour, for anyone who wants cancels frequent rather than
earned.

### The window tracks the monster

The mod watches attacks land, learns how long each one takes, and from then on
the window IS the countdown to that specific blow — so it means the same thing
on a slow mancubus and a fast imp. An attack it has never seen falls back to
spotting the swing start, which is less accurate but never nothing.

### What tells you it happened

**Nothing warns you a blow is coming.** Five telegraphs were built on the
monsters and all five were removed — a light ramping amber to white, a
one-frame flash, a flare of the monster's own sprite, a *ti … ti … TA* rhythm,
and a timing bar before them. Every one worked. Every one failed for a reason
that has nothing to do with how it was drawn: each told you about ONE monster,
and this is a game fought against crowds, so a per-monster cue is either about
the wrong monster or about thirty at once.

What there is instead reports things that **already happened**, or the room:

- **A verdict sound** the instant a cancel lands, and a different one for a
  PERFECT. A confirmation, not a warning — there is exactly one of them, it is
  about something that already happened, and you are already looking at it.
- **A crosshair mark** when the thing you are aiming at can be cancelled right
  now, gold when a hit would score PERFECT. The one place a per-monster tell
  works: there is exactly one crosshair, *you* chose what is under it, and it
  cannot clutter however full the room is. Binary, never a countdown. (Drawn
  by Arcade Doom, which owns the HUD.)
- **A count of what is cancelable**, published for a HUD to show. A count gets
  *more* useful as the room fills, which is exactly where a per-monster cue got
  less — measured, 0-9 monsters cancelable and aimed at you in a 155-monster
  fight.
- **The staggered monster glows**, because that reports a result.
- With Arcade Doom, the callout says **what you did and what you stopped** —
  `LOW BLOW  MANCUBUS FLAME`.

### Parrying and cancelling connect

Putting a monster's own shot back into it opens a cancel window on it for a
moment, even though it is not winding up. A successful parry buys you a cancel.

Arcade Doom scores all of this if it is loaded, and pays a PERFECT cancel in
Crucible energy. Without it, cancels still work — they just do not earn points.

## Chain rewards

Crossing a multiplier tier **banks** a powerup instead of using it. You spend
it when you want it, with **Z**. The key spends the best one you're holding.

| Tier | Default reward | Lasts |
|---|---|---|
| x2 | Overdrive (quad damage) | 10s |
| x3 | Adrenaline (speed) | 18s |
| x4 | Soul Sphere | instant |
| x6 | Invulnerability | 8s |
| x8+ | Megasphere | instant |

Each tier can be set to any of fifteen rewards, or to nothing. Durations are
short because you earn these in seconds, not find them on the floor. There's an
auto-spend option if you'd rather not manage them.

## Elemental status

Fire, ice, shock, acid and blast build up on monsters from damage other mods
already deal, fade when you stop, and combine into SHATTER, OVERLOAD,
MELTDOWN, FIRESTORM, INFERNO and PRISM. Any *other* two elements on one
monster score as a pair — ICE+BLAST, FIRE+SHOCK — worth more when other things
were true at the same time: the shot was a parry, the monster was winding up,
the monster is a boss. Twenty of the twenty-five pairings used to score
nothing at all. Icons float over affected monsters.
Does nothing on its own. It needs a mod that deals those kinds of damage.

Blast is Project Brutality's explosive family - rockets, thrown grenades, prox
mines, the BFG, barrels. It was the one large kind of damage the status layer
ignored, so none of it had an icon, a status or a line at the end of a map.

The icon over a monster tells you three things, and reveals them as you get
close enough to read them:

| Range | Shows |
|---|---|
| any | **which** status, by icon and colour |
| mid | **what it has taken off that monster**, as a number |
| close | **how much is left**, as a stack bar under it |

A status that has stopped being re-applied dims rather than disappearing — it's
still burning, it just won't be for much longer. That's the cue to top it up.

Those bands are set by what's actually legible on screen, not by raw distance,
so turning the icon size up pushes the detail further out. All of it is under
`Elemental Status`.

## Hit zones

Project Brutality works out where your bullet landed before the damage ever
reaches this mod, using each monster's own hitbox, and names the zone in the
damage type. This mod reads that instead of guessing: head hits count as
headshots even where its own geometry would have missed them, and the end-of-map
screen shows how your hits were distributed across head, arm, leg and groin.

PB also **already** doubles a head hit before this mod ever sees it, so the
headshot multiplier used to land on top and multiply the same shot twice —
accidentally, and by a different amount per monster. That's fixed: PB owns the
damage, this mod owns the score. A headshot is now a flat **×2.00 of a body
shot** on every PB monster, instead of drifting between ×2.13 and ×2.67
depending on which species table entry it happened to match.

`Headshot Bonus On Top Of PB` under `Aim & Hit Zones` is the dial — 1.00 is
PB's own value, 1.50 is the default, 2.00 restores the old stacking. The
callout, the chain and the points are identical at every setting.

**None of this touches anything but PB.** It's gated on the shot actually
coming from one of PB's own bullet projectiles, not on the damage type's name —
Brutal Doom uses the same `Head` and `Leg` names for kicks and gore without any
multiplier behind them, so matching on the name would have broken it. Vanilla,
Brutal Doom, and any non-PB weapon in a PB stack all keep the ordinary headshot
settings, unchanged.

## Glory kills

Executions score on their own chain that climbs with each one, and deep chains
upgrade the callout from GLORY KILL to RIP AND TEAR. Milestones bank a reward.
An execution keeps your shooting chain alive instead of breaking it, since the
animation runs longer than the chain window.

Works with Project Brutality's own fatalities and with the GloryKills add-on,
including Crucible and Blood Punch. Inert without either.

## Records

Per-map best score and grade, plus lifetime score, kills, headshots and best
chain. Saved as you play, not just when you finish, so dying or quitting
doesn't throw the run away.

Records are tied to the actual map, not its slot name. Every megawad ships a
MAP01, and a plain name would make them all share one record, so each map is
identified by its own layout. The level name is stored with it, so the list
reads `MAP01   Waste Abandonment   10870   S` rather than a code.

You also get a total per mapset and a count of how many of its maps you've
scored on.

The name shown is the map's OWN. A mapset that ships no level names inherits
the IWAD's, so 9.4% of a 113-set library would otherwise file every untitled
MAP01 under "Entryway"; those are left blank instead of named wrongly.

## On screen

- **Callouts** with the shot name, the multiplier it earned, and the points it
  scored. They scatter so repeat hits don't stack in one spot.
- **Score HUD** with the running score, the multiplier, your banked powerup,
  and the record you're chasing, which switches to your margin once you beat
  it.
- **Cooldown ring** at the crosshair showing what's left of the chain window.
- **Hitmarkers**, gold on a kill.
- **Tier-ups** slam the new multiplier across the screen.
- **Results screen** at the end of a map, before the normal level tally: the
  score big at the top, then grade, kills, headshots, best chain, style count,
  which weapon finished the most monsters, a bar chart of everything that
  finished one, where your hits landed on them, the damage each element did,
  and every monster that died drawn as its own sprite with a count under it.
  FLAWLESS if nothing touched you. The figures count up as they arrive; the
  first key finishes the count, the next one moves on.

If you use **DamNums**, this mod colours Project Brutality's damage types to
match its own: fire orange, ice cyan, shock yellow, acid green, salmon for
explosives, purple for the BFG, white for a head hit and tan for a limb, gold
for executions. Ordinary gunfire is deliberately left in your own colour - that
is the baseline the rest read against. Nothing to set up, and it does nothing if
DamNums isn't loaded.

## The SKILLS pages

The SKILLS destination in the PDA is a guide any mod can add a page to, and
this mod fills six of them: SCORING, THE CHAIN, STYLE, ELEMENTS, GLORY KILLS
and BEATDOWNS.

Only what this mod owns. Cancels are the Parry and Cancel mod's mechanic and
have their own entry from there; this mod scores the verdict and never detects
it (`CancelVerdict` in `csh_classes/core.txt` resolves `Cancel_Controller` by
name and returns nothing when it is absent). Executions are Project
Brutality's or the GloryKills add-on's; the chain, the callout and the banking
are this mod's, so GLORY KILLS stays.

It contributes them the same way a stranger would, over `Service`
(`csh_classes/skillsguide.txt`). `CSH_TabSkills` owns the destination but
supplies nothing itself — it calls `guide.Draw(..., "")` — so there is no host
path to keep in step with the module one.

Pages for a switched-off system are not offered. Turn off style scoring and
the STYLE entry is gone, rather than describing something that will not
happen.

Every figure on them is read live from `cvarinfo.txt`: the chain rewards name
whichever powerup each tier is **set** to, not the shipped default, and the
SPEND row shows your own bind.

## Controls

`Options → Josh's Arcade Doom → Controls`

| Key | Does |
|---|---|
| Z | Spend your banked powerup |
| C | Show map records and your current run |
| T | Print lifetime records to the console |

If a key doesn't work, something else already has it. Large mod stacks use up
most of the keyboard. Rebind it in the menu.

## Settings

The menu holds the things you'd actually choose: whether a feature runs, where
it sits on screen, how loud it is, and which reward each chain tier gives.
About fifty, over six pages.

```
Options -> Josh's Arcade Doom
  |- Features              whole systems on or off
  |- What Scores           which named shots are recognised
  |- Screen & Sound        callouts, floaters, pips, volume
  |- Score HUD             corner, scale, panel, telegraph
  |- Results & Records     results screen, tally, saved records
  |- Chain Rewards         which reward per tier, auto-spend
  |- Controls
  `- Diagnostics           self-test, console readouts, stack report
```

**The balance numbers are deliberately not in there.** Grade thresholds, point
values, damage factors, windows, decay rates - about a hundred and seventy of
them - live together in `cvarinfo.txt` under a DESIGN CONSTANTS banner. They
are the design rather than preferences, and a menu of a hundred and eighty
sliders is not a settings screen, it is a design document with a cursor in it.

Nothing is locked in code: every one of those numbers is still a cvar, still
settable from the console, and the file is one place to change any of them.

### If headshots aren't registering

Recent GZDoom versions changed how monster sprites line up with the boxes the
game actually tests for hits, and Project Brutality warns about this at startup.
You aim at the drawn head; the mod checks the box. If they disagree on your
setup, you can correct it:

1. `Options → Josh's Arcade Doom → Aim & Hit Zones`
2. Turn on **Print Hit Zones To Console** and shoot a few monsters in the head.
   Each hit reports how far up the body it landed and how far off centre.
3. Head hits reading too low? Lower **Head Zone Height Bias**. Too high? Raise
   it. Centre-mass hits being rejected? Widen **Head Zone Width**.
4. Turn the readout back off. It's noisy.

### Checking it works

`Options → Josh's Arcade Doom → Diagnostics → Self-Test On Map Load` reports
what the mod can see on the map you're standing on: how many monsters, how many
can be cancelled, how many allow headshots, whether it found Project Brutality
and GloryKills, and what each grade needs here.

There are console readouts for hit zones, cancel timing, damage types and
glory kills. If glory kills aren't scoring, turn that one on first. They are
detected entirely from another mod's damage, so that is where it will show.

## A warning

This is new and barely playtested. Scoring, grades, chain thresholds, reward
durations and the audio mix are all first guesses. If something feels wrong,
it probably is. It is also a slider, so change it.

## Credits

A fork of **AxeL Arcade DooM 1.2**, built on **Mikk's Critical Shots**, which is
where headshots, criticals and backstabs come from.

HUD projection and UI effects by **Lewisk3**, used unmodified. Element icons
are built from **Font Awesome Free** (CC BY 4.0 / SIL OFL 1.1). See
`credits.txt`.

All art and sound in this mod is generated by scripts rather than drawn or
recorded: the callouts, the element icons, the arcade font and the sound set.
