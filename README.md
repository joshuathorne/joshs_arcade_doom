# Josh's Arcade Doom

An arcade scoring layer for Doom. Shots get named, chains get multiplied, maps
get graded, and records stick around.

Built and tuned against **UZDoom 5.0.3 + Project Brutality**. PB is not
required; every cross-mod hook is optional and the mod falls back to vanilla
behaviour without it.

```
uzdoom.exe -iwad DOOM2.WAD -file Project_Brutality.pk3 joshs_arcade_doom.pk3
```

Loads as a folder or a pk3. Put it **after** your gameplay mod.

---

## What it does

### Shot states

Every hit is checked against a registry of named states. One shot can match
several, and the multipliers stack rather than overwriting each other.

| State | Trigger |
|---|---|
| Headshot | Inside the monster's head zone |
| Critical | Landed during a monster's attack windup, i.e. a counter |
| Perfect | A counter inside the first few tics of the windup |
| Backstab | Melee from behind (off by default) |
| Airshot | Target off the ground — launched, falling, jumping |
| Point Blank | Inside the near range band |
| Long Shot | Beyond the far range band |
| Overkill | Damage far past what was left of the monster |
| Revenge | Hitting back at whatever just hurt you |

Head zones are per monster, not one global band. Under Project Brutality that
matters, because most PB monsters do not inherit from the vanilla actors they
replace — `PB_Afrit` replaces the Cacodemon but descends from `Actor`, so an
`is Cacodemon` test misses it. Zones key off PB's own `Species` field first
(`flyingballs`, `bigfatass`, `bonehead`, `noble`, …), then a class list, then a
generic humanoid profile.

Hits are located from the monster, not from the floor under it, and measured
sideways as well as vertically, so a Mancubus shot in the shoulder is not a
headshot and a monster thrown into the air keeps its head where its head is.
Splash damage is excluded by default, since radius damage hands every victim in
the blast the same hit point.

### Chain and scoring

Points come from shot states, from kills (scaled by monster toughness), and from
glory kills. A chain multiplier sits on top of all of it.

The chain window is short on purpose — about 1.4 seconds — so a high multiplier
means you did not stop. Named rungs run to x8, then it keeps climbing with no
ceiling, which makes a long unbroken chain worth chasing. Taking damage breaks
it. Every rung is a slider.

Maps are graded D through OMEGA against a par built from the monsters that
actually spawned, so the grade calibrates itself to the map instead of using
fixed numbers. Par is corrected for map size: score grows faster than par does,
because the multiplier keeps climbing, so without the correction a big map
graded higher for identical play. All twelve rungs of the ladder are sliders.

### Glory kills

Executions score on their own escalating chain, hooked off the `Execution`
damage type raised by `A_Die("Execution")`. Both Project Brutality's native
fatalities and the GloryKills add-on use it. Inert if you run neither.

- Each execution in a chain scores more than the last.
- A deep chain graduates the callout from **GLORY KILL** to **RIP AND TEAR**.
- Milestones bank a reward that scales with depth.
- Executions refresh and advance the shooting chain rather than breaking it. An
  execution animation runs for seconds, far longer than the chain window, so
  without this the two systems fight each other.

Crucible and Blood Punch kills feed the same chain. `GloryFire` does not — it is
a burn, and would tick the chain on every scorched corpse.

### What a counter pays out

Countering is the most demanding thing in the mod, so it feeds two other
systems.

**Equipment.** A counter takes seconds off the Glory Kills flame belch and ice
bomb cooldowns, more on a perfect. Glory Kills meters those with a plain
inventory counter that an ACS loop raises once a second, so one unit is one
second and handing a few over is the whole trick - it still grants the ready
token and plays its own sound. Only applied while they are actually cooling,
so the time is removed rather than banked.

**Slow motion.** A perfect counter slows the world for a moment. You are not
slowed: movement, weapon and view run at full speed, so it reads as being fast
rather than as the game dragging. The world comes back to speed over a short
tail rather than all on one tic, so time returns rather than cutting.

Fuel is held in seconds and shown on the HUD when you have any, but it only
decides how *often* a slowdown happens - counters earn it, each trigger costs a
flat amount of it, and the length is the duration slider, nothing else. Those
used to be one number and the slowdown was always as short as the economy could
make it.

This is ours rather than a hook into Bullet Time X, which means the duration,
the multiplier and the radius are all dials here. It stands down while Bullet
Time X is loaded, because both scale the same tics and velocities and whichever
restored second would be restoring from a number the other had already changed.

**The countered target.** A counter puts brackets on the monster it landed on
and a pulsing light on it for as long as the stagger lasts, with CRITICAL or
PERFECT named above it. The callout itself is thrown clear of the crosshair on
purpose, and the stagger freezes the monster, so without these nothing on
screen pointed at what you had actually hit. Brackets are sized from the
monster's own height and radius, so they fit a Zombieman and a Cyberdemon
alike. Options -> Josh's Arcade Doom -> Critical Hit Settings -> Countered
Target; the light needs a hardware renderer.

### Chain rewards

Crossing a chain tier **banks** a powerup instead of firing it, so you spend it
when you want it. Default key is **Z** (Options → Josh's Arcade Doom →
Controls).

| Tier | Reward | Duration |
|---|---|---|
| x2 | Overdrive (quad damage) | 10s |
| x3 | Adrenaline (speed) | 18s |
| x4 | Regen | 20s |
| x6 | Invulnerability | 8s |
| x8 | Time Stop | 6s |

The key spends the highest tier banked. Durations are short because these are
earned inside a chain window measured in seconds, not picked up off the floor.
Each tier is configurable, including to "Nothing" if you want it off. There is
an auto-spend option.

### Elemental status

A read-only layer over damage other mods already deal. Fire, ice, plasma and
corrosion stack on a monster, decay when you stop feeding them, and combine:
SHATTER, OVERLOAD, MELTDOWN, INFERNO, PRISM. Corrosion is PB's `Disintegrate`,
which every PB acid source deals. Inert without a mod that deals these types.

Elemental damage is counted as it lands. A combo callout carries what the
statuses have taken off that monster above the word (`340 DMG`), and the
results card breaks the map's total down by type in the same colours as the
pips, and the results screen shows it as the icons themselves.

The counting happens on the damage event, not on the hit you landed. Most of
what a status effect does arrives as ticks with no source at all, so counting
where the shot states are composed would have seen the shot that lit the fire
and nothing the fire did. Damage a monster deals to another monster is not
counted as yours; a sourceless tick is.

### Records

Per-map high scores and grades, plus lifetime score, kills, headshots and best
chain. Written to your config during play, not only at the exit, so dying or
quitting does not throw the run away.

Records are keyed per **map**, not per slot. Every mapset ships a MAP01, so a
single `MAP01` key would share one record across every megawad you own — and put
a BEST on maps you have never played. Each map is identified by a fingerprint of
its own geometry instead. The map's name is stored alongside, so the records
listing reads `MAP01  E81B  Entryway  10870  S` rather than a hash.

With the companion **map_titles** mod loaded, records also total per mapset:
the sum of your best on every map of the set, and how many of its maps you have
scored on. That total is worked out from the per-map records rather than stored
separately, so it cannot drift from them or double-count a replay.

### Damage numbers

If you run Xaser's **DamNums**, it already shows status-effect damage without
being asked: its tracker watches a monster's health every tic rather than
listening for damage events, so every burn, acid and shock tick produces a
number on its own.

What it cannot know is which of Project Brutality's damage type names belong
to which element, so they all came up in one colour. This mod ships a
`language.txt` that maps them, using the same colours as its own element pips
- fire orange, ice cyan, shock yellow, acid green, and gold for executions and
brutalities, which deal a victim's whole remaining health at once.

That is the entire integration. DamNums reads its colours out of LANGUAGE by
design, so there is no class reference, no load-order requirement, and the file
is inert when DamNums is not loaded. Measured against PB's damage types: 4 of
18 element-bearing types were coloured before, 17 of 18 now. The eighteenth is
`ImpFatalityMarine`, which is an imp hitting *you* rather than a finisher, and
is left alone on purpose.

### Presentation

- **Callouts** are a cluster, not a word: starburst behind, the multiplier the
  shot earned above, the points it scored below. Scoring resolves before the
  callout fires, so those numbers are real. They punch in past full size,
  settle, hold, then fall away.
- **Heavy randomisation** — wide positional scatter, random tilt, a spin that
  unwinds as the pop settles, size variance, sideways drift on floating
  numbers. Repeat hits throw their indicators around instead of stacking on one
  pixel.
- **Chain tier-ups** slam a full-screen `x2`…`x8` on screen with a rising sting.
- **Score HUD** built to be read mid-fight: large score in a heavy black
  outline, punching and flashing white as points land, the amount gained rising
  away beneath it, one element per line over a dimmed panel. BEST shows the
  record you are chasing, and switches to the margin once you pass it.
- **Chain cooldown ring** at the crosshair, drawn as arc segments so it stays
  smooth at any fill fraction and resolution. Runs hot as it empties.
- **Hitmarkers**, gold on a kill.
- **Rank-ups** pop with a fanfare as they happen.
- **Results screen** at the end of a map, in the arcade font, before the normal
  level tally: the score big at the top, then grade, par, kills, headshots,
  specials, best chain and set total, with the elemental damage as the same
  icons that floated over the monsters. Press a key to move on from it.
  Options -> Josh's Arcade Doom -> Records.
- **Enemy history** on that screen: every monster that died drawn as its own
  sprite with a count under it, biggest body count first, rather than a list of
  names. They stand on one line whatever their sprite offsets are.
- **Results card** on demand: the records key raises the run in progress at any
  time during a map.
- **Art and audio are generated**, not hand-drawn: 28 callout graphics, 8
  element icons, a 45-glyph font (CSHARCADE) and 17 synthesised sounds. One
  face, one convention, so the set reads as one thing.

---

## Settings

Everything is a cvar with a menu entry. Nothing is balanced in code.

```
Options → Josh's Arcade Doom
  │  quick toggles: scoring, callouts, HUD, hitmarkers, chain rewards
  │
  ├─ Shot states
  │   ├── Critical Hits & Counters   multipliers, counter window, perfect
  │   ├── Headshots                  multipliers, gibs, splash exclusion
  │   ├── Backstabs
  │   └── Situational Shots          airshot / range / overkill / revenge
  ├─ Arcade layer
  │   ├── Scoring & Chain            chain window, break-on-damage, floaters
  │   ├── Chain Rewards              the ladder, bank size, auto-spend
  │   ├── Glory Kills                scoring, windows, chain-hold
  │   ├── Elemental Status           stacks, threshold, decay, pips
  │   ├── Presentation               callout art, stings, tags, scatter
  │   ├── Score HUD                  corner, scale, panel, cooldown ring
  │   ├── Grades & Par               the twelve-rung ladder, size correction
  │   └── Chain & Kill Values        rungs, kill value, burst window
  └─ Setup
      ├── Controls                   powerup key, records key
      ├── Aim & Hit Zones            width, height bias, readout
      ├── Records                    per-map keys, set totals, results card
      └── Diagnostics                self-test, console readouts
```

### Calibrating headshots

Project Brutality warns at startup that **GZDoom 4.13+ changed how monster
sprites scale against their collision boxes** (ZDoom issue #2759). UZDoom 5.0.3
is in that range. You aim at the drawn head; the mod tests the hitbox. If they
disagree, no mod-side maths fixes it, but you can compensate:

1. `Options → Josh's Arcade Doom → Aim & Hit Zones`
2. Turn on **Print Hit Zones To Console** and shoot a few monsters in the head.
   Each hit prints `h=` (height up the body, 0 = feet, 1 = top) and `r=`
   (distance from the centre line, 0 = axis, 1 = hitbox edge).
3. If head hits report `h` below the zone, lower **Head Zone Height Bias**; if
   above, raise it. Widen **Head Zone Width** if centre-mass hits are rejected.
4. Turn the readout off again. It is very noisy.

### Checking it works

`Options → Diagnostics → Self-Test On Map Load` reports, for the map you are
standing on: monster and class counts, raw and corrected par, how many classes
can open a counter window and by which route, how many allow headshots, whether
the PB and Glory Kill classes are present, and the score each grade needs here.
It writes the same line to `csh_selftest_result`, which is archived — so you can
read it straight out of the ini afterwards.

There are console readouts for hit zones, counter timing, damage types and
finishers. Finishers in particular depend entirely on another mod's damage
types, so if glory kills are not scoring, turn that one on first.

---

## State of it

- Compiles clean on UZDoom 5.0.3: 0 errors, 0 warnings.
- Compiles clean with Project Brutality + the GloryKills add-on. PB emits one
  pre-existing `"translation" line 1` error that appears with PB alone.
- The HUD, callouts, floating score, records, NEW RECORD, AIRSHOT, REVENGE,
  OVERKILL and HEADSHOT are confirmed in play.
- **Most of the rest is not.** Elemental stacking and its combos, equipment
  callouts, banked powerups, the cooldown ring, the results card and the
  intermission tally need a weapon fired at a monster. Expect every number —
  point values, chain rungs, the grade curve, powerup durations, the audio mix —
  to want adjustment once you have played it. They are all sliders for that
  reason.

`AGENTS.md` carries the detail: what is verified against engine source, what is
only claimed, and where the remaining open items are.

---

## Files

```
cvarinfo.txt                  settings
menudef.txt                   options menus
mapinfo.txt                   event handlers, intermission class
keyconf.txt                   key binds
zscript.txt                   includes and the shared mixin
csh_classes/
  profiles.txt                per-monster hit zones, PB Species aware
  hitlocation.txt             hit resolution and the shot state registry
  core.txt                    damage composition — the heart of the mod
  score.txt                   scoring, chain, grades, records, persistence
  score_hud.zsc               HUD and results card
  feedback.txt                callouts, stings, pops, hitmarkers
  elements.txt                elemental classification and combos
  powerups.txt                the reward catalogue
  statscreen.txt              intermission tally
  selftest.txt                diagnostics
  delayer.txt                 anti-stacking timers
  handler.txt                 spawn hooks and compat
  visuals.txt                 world sprites
  handler_HUDEffects.zsc      Lewisk3's UI effects
  SBS/                        Lewisk3's HUD projection, unmodified
  compat/                     per-mod puff fixes
tools/
  make_callouts.py            callout and multiplier art
  make_icons.py               element icons
  make_font.py                CSHARCADE and fontdefs.txt
  make_sounds.py              the sound set
```

Assets under `graphics/` and `sounds/` are build output — edit the generator and
rerun, do not edit them directly. The scripts are deterministic and reproduce
the shipped files byte for byte. `tools/` is source-side only and is excluded
from the packaged pk3. The Pillow-based scripts need Pillow and Font Awesome;
`make_sounds.py` is stdlib only.

---

## Lineage and credit

A fork of **AxeL Arcade DooM 1.2**, itself built on **Mikk's Critical Shots**,
which is where the headshot, critical and backstab mechanics come from. The
`csh_` prefix on classes and cvars survives from that lineage and stays: cvars
are archived, so renaming them would silently reset every setting you had tuned.

HUD projection and UI effects are **Lewisk3's**, vendored unmodified under
`csh_classes/SBS/`. Element icons are rasterised from **Font Awesome Free**
(CC BY 4.0 / SIL OFL 1.1); the attribution in `credits.txt` has to stay if they
ship.

Keep AxeL Arcade DooM 1.2 unloaded — it defines the same classes and will
conflict.
