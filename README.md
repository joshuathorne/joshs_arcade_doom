# Arcade Doom 1.3

A rework of AxeL Arcade DooM 1.2 (itself built on Mikk's *Critical Shots*) aimed
at three things: making shots and shot calling actually accurate, adding more
shot states, and adding an arcade scoring layer.

Tuned against **UZDoom 5.0.3 + Project Brutality**, but PB is not required — it
degrades cleanly to vanilla behaviour on anything else.

## Installation

Loads as a folder or as a pk3:

```
uzdoom.exe -iwad DOOM2.WAD -file Project_Brutality.pk3 Axel_Arcade_Doom_1.3.pk3
```

Load it **after** your gameplay mod. Keep 1.2 unloaded — they define the same
classes and will conflict.

## What changed, and why

### Hit accuracy

The stock headshot test was this, and all three problems below come from it:

```
headLower = mo.FloorZ + mo.Height - mo.Height*0.2
headUpper = mo.FloorZ + mo.Height
isHead    = inflictor.pos.z within [headLower, headUpper]
```

| Problem | Fix |
|---|---|
| Anchored to `FloorZ`, the floor *under* the monster. Correct only while it stands on the ground — airborne, falling, lift-riding and explosion-launched monsters got their head zone left at floor level. | Anchored to `pos.z`. |
| Purely vertical. Any hit at the right *altitude* counted, however far out on a wide hitbox — a Mancubus shot in the shoulder was a headshot. | Added a radial term against the body axis, per monster. |
| Accepted splash damage. Radius damage passes the blast centre as the hit point for *every* victim, so one rocket near head height headshot the whole crowd. | `DMG_EXPLOSION` excluded (toggleable). |

One global 20% constant also became a per-monster table. That matters most under
Project Brutality, whose monsters mostly **do not** inherit from the vanilla
actors they replace, so the stock class blacklist only caught some of them:

- `PB_InfernalCaco : Cacodemon` — inherits, correctly skipped.
- `PB_Afrit` (replaces Cacodemon) — descends from `Actor`, so `is Cacodemon` was
  false and an all-head floater took headshot damage.
- Same split for `PB_Arachnophyte`, `PB_LostSoul`, `PB_PainElemental`.

1.3 keys on PB's own `Species` field first (`flyingballs`, `bigfatass`,
`bonehead`, `noble`, …), then falls back to the original class blacklist, then to
a generic humanoid profile.

Shot states also **stack** now. Each stock branch assigned `newDamage` from the
original damage, so whichever ran last discarded the others — a critical headshot
was worth exactly a headshot. Multipliers accumulate and apply once, capped by
*Max Combined Multiplier*.

### Shot states

| State | Trigger |
|---|---|
| Headshot | Hit inside the monster's head zone |
| Critical | Hit during a monster's attack windup (a counter) |
| **Perfect** | A counter inside the first few tics of the windup |
| Backstab | Melee from behind (off by default, as before) |
| **Airshot** | Target off the ground — launched, falling, jumping |
| **Point Blank** | Inside the near range band |
| **Long Shot** | Beyond the far range band |
| **Overkill** | Damage far exceeding remaining health |
| **Revenge** | Hitting back at whatever just hurt you |

### Presentation

Every state has its own callout graphic, all generated to a single face — same
200×200 canvas, same ~190×38 band at y=100, same heavy black outline over a
saturated fill. Critical and Headshot are regenerated too, so the set reads as
one thing rather than two hand-drawn words beside nine generated ones. The
convention and the fill colours were measured from the originals:

```
Critical.png   bbox (8,80,197,120)   black 3037px  fill (34,255,4) 1898px
Headshot.png   bbox (1,84,196,121)   black 2579px  fill (255,4,4) 1577px
```

Built by `tools/make_callouts.py` (Impact with a shear, outline via stroke).
The untouched hand-drawn originals remain in `Addons/CUSTOM/Axel_Arcade_Doom_1.2/`
if you want them back. The original art's `HEADSHOOT` spelling is corrected.

- **Callouts** punch in past full size, settle, hold, then fall away — scaled by
  how important the state is.
- **Chain tier-ups** slam a full-screen `x2`…`x8` graphic on screen with a rising
  sting, so climbing a combo is seen and heard, not noticed afterwards.
- **15 new sounds**, synthesised from scratch (no samples) by
  `tools/make_sounds.py`: a sting per state, five rising tier-ups, a chain-lost
  cue, a rank-up fanfare, a hitmarker tick. Bright and short on purpose, so they
  cut through Doom's and PB's heavier weapon audio instead of adding weight.
- **Hitmarkers** finally work — the mod shipped `HITMARKR.png` and a
  `csh_Hitmarker` class, but the draw code was commented out. Gold on a kill.
- **Rank-ups** play a fanfare when they happen, rather than at level end where
  the cue would play into the intermission wipe.

### Scoring

- Points per shot state, plus per-kill value derived from monster toughness.
- Combo chain, **deliberately tight window** (50 tics ≈ 1.4s), x2 → x8 at 4 / 8 /
  15 / 25 / 40 hits. Broken by taking damage.
- Per-map grade **D → SS**, scored against a par accumulated from the monsters
  that actually spawned, so it self-calibrates rather than using fixed numbers.
- HUD built to be read in a firefight: large score in the callout art's heavy
  outline, punching outward and flashing white as points land, with the amount
  gained rising away beneath it. Every element on its own line, over a dimmed
  backing panel so it survives both black corridors and bright marble.
- Floating score numbers anchored to the monster hit.
- Lifetime score / kills / headshots / best chain and per-map high scores, saved
  to your config at the end of each map.

### Bugs fixed

- Callouts were drawn at `(400,350)` and `(400,250)` in a 1920x1080 virtual
  canvas **with no anchor flag**, landing in the upper-left quadrant. Now centred
  and positionable.
- Null `ReadyWeapon` dereference in the backstab path — a VM abort waiting for
  anyone who enabled backstabs.
- Out-of-range sound-index array reads.
- Backstab angle test discarded the perfectly-aligned case (`> 0`), and checked
  only facing alignment, never whether the attacker was actually behind.
- Backstab had no callout at all.

## Calibrating headshots on GZDoom 4.13+ / UZDoom

Project Brutality prints a startup warning that **GZDoom 4.13+ changed how
monster sprites scale relative to their collision boxes** (ZDoom issue #2759) and
recommends 4.11.3. UZDoom 5.0.3 is in the affected range. You aim at the *drawn*
head; the mod tests the *hitbox*. If those disagree, no mod-side maths fully
fixes it — but you can compensate:

1. `Options → Arcade Doom Menu → Hit Zone Tuning`
2. Turn on **Print Hit Zones To Console** and shoot a few monsters in the head.
   Each hit prints `h=` (height up the body, 0 = feet, 1 = top) and `r=` (distance
   from the centre line, 0 = axis, 1 = hitbox edge).
3. If your head hits report `h` consistently *below* the zone, lower **Head Zone
   Height Bias**; if above, raise it. Widen **Head Zone Width** if centre-mass
   head hits are being rejected.
4. Turn the readout back off — it is very noisy.

## Menu map

```
Options → Arcade Doom Menu
  ├── Critical Hits      multipliers, counter window, stagger, perfect counters
  ├── Headshots          multipliers, gibs, splash exclusion
  ├── Backstabs          unchanged from 1.2
  ├── Situational Shots  airshot / range / overkill / revenge, multiplier cap
  ├── Scoring & Combo    chain window, break-on-damage, callouts, floaters
  ├── Score HUD          corner, scale, backing panel, callout position
  ├── Presentation       callout art, sting volume, mult pops, hitmarkers
  ├── Records            print to console, clear all
  └── Hit Zone Tuning    width, height bias, diagnostic readout
```

## Testing status

- Compiles clean on UZDoom 5.0.3 — 0 errors, 0 warnings.
- Compiles clean alongside Project Brutality. PB emits one pre-existing
  `"translation" line 1` error that is present with PB alone and is unrelated.
- Launches to a map with no VM aborts.
- HUD confirmed rendering in-game. The first layout had the grade letter
  colliding with its caption and several elements too dark to read; both are
  fixed, and the panel is pending a second look.
- **Gameplay still not verified in live play.** Shot states firing, score
  accrual, stings and persistence need a weapon fired at a monster. Expect the
  numeric tuning (multipliers, point values, chain thresholds, grade curve) and
  the audio mix to want adjustment once you have played it.

## Files

```
cvarinfo.txt                  all settings
menudef.txt                   options menus
zscript.txt                   includes, mixin, vanilla ignore lists
csh_classes/
  profiles.txt                per-monster hit-zone table (PB Species aware)
  hitlocation.txt             hit resolution + shot state registry
  core.txt                    damage composition (the heart of the mod)
  score.txt                   scoring, combo, grades, persistence
  score_hud.zsc               HUD
  feedback.txt                callouts, stings, mult pops, hitmarkers
  delayer.txt                 anti-stacking timers      (unchanged)
  handler.txt                 spawn hooks, compat       (unchanged)
  visuals.txt                 world sprites             (unchanged)
  handler_HUDEffects.zsc      Lewisk3's UI effects      (+ PushEffect)
  SBS/                        Lewisk3's HUD projection  (unchanged)
  compat/                     per-mod puff fixes        (unchanged)
tools/
  make_callouts.py            generates the callout + multiplier art
  make_sounds.py              generates the arcade sound set
```

`tools/` is source-side only and is excluded from the packaged pk3. Both scripts
are deterministic — rerunning them reproduces the shipped assets byte for byte.
`make_callouts.py` needs Pillow; `make_sounds.py` is stdlib only.

`Addons/CUSTOM/Axel_Arcade_Doom_1.2/` is left untouched as a pristine reference,
and the original `Addons/GAMEPLAY/AxeL_Arcade_DooM_1.2.pk3` is unmodified.
