# Gameplay-logic audit — is this mod a consumer?

Asked for 2026-11-08: *"audit the module for gameplay logic. I want to be sure
the mod is clean and sterile, primarily a consumer. If there are chunks of
functionality that should be segregated or moved, flag it."*

Every claim below is a file and line in this tree, not a reading of the docs.
Line numbers in `intent.txt` are from 2026-11-08 and move - another session is
actively writing that file; grep the symbol rather than trusting the line.

---

## Verdict

**It is not a consumer. It is a combat mod with a scoring layer on top, and the
combat half is on by default.**

The *presentation and scoring* half is genuinely clean — it reads Project
Brutality's own verdicts and draws them, and writes nothing to the world. But
underneath it the mod multiplies damage, freezes monsters, rewrites their
state, scales their speed and tics, hands the player spheres and berserk,
reaches into two other mods, and replaces four other mods' actors.

None of that is hidden or accidental — it is the Critical Shots lineage this
was forked from, and most of it is cvar-gated. But there is **no single switch
that makes the mod passive**, and the defaults are not passive.

---

## 1. What writes to the world

| # | What it does | Where | Gate | Default |
|---|---|---|---|---|
| P1 | **Multiplies damage** the player deals | `core.txt:235-652`, written at `:652` | per-state cvars | **ON** |
| P2 | **Multiplies damage to a stunned monster** | `core.txt:705-717` | `csh_critical_factor_r` | **2.0x** |
| P3 | **Freezes a monster** — `tics = -1`, `bNOPAIN = true`, `SetState` into a chosen state | `core.txt:885-933`, `:959` | `csh_critical_enabled` | **ON** |
| P4 | **Forces gib / clamps lethal damage**, routing the kill into XDeath | `core.txt:627-650` | `csh_headshot_gibs`, `csh_backstab_gibs` | OFF (0) |
| P5 | **Slows every monster and missile** — divides `Speed`, divides `vel`, multiplies `tics` | `slowmo.txt:50-60`, `:81`, applied `:175-205` | `csh_slowmo_enabled` | **ON** |
| P6 | **Grants the player items** — Soulsphere, Megasphere, Berserk, BlurSphere, Backpack, Infrared, RadSuit, Medikit, GreenArmor, and five own-brand powerups | `score.txt:1243`, catalogue `powerups.txt:146-170` | `csh_powers_enabled` | **ON** |
| P7 | **Reduces Glory Kills' belch/bomb cooldowns** by giving its cooldown items | `score.txt:1270-1285` | `csh_counter_equip` | **1.5s / 4.0s** |
| P8 | **Drives Bullet Time X** by synthesising its keypress as a netevent, and tops up its adrenaline | `score.txt:1325-1360`, `:1885` | `csh_slowmo_usebt` | **ON** |
| P9 | **Replaces four other mods' puff actors** via `CheckReplacement` | `handler.txt:33-75` | none | **always** |
| P10 | **Writes cosmetic state onto foreign actors** — `bBRIGHT`, `A_AttachLight` | `core.txt:806-807`, `:848`, `:911` | `csh_windup_light`, `csh_windup_bright` | **ON** |
| P11 | **Spawns actors in the world** — blood, flashes, the intent cue | `core.txt:175-190`, `visuals.txt:15,33`, `intent.txt:170` | per-feature | mixed |
| P12 | **Attaches inventory to every monster** — `Counter_Controller`, `csh_Brain`, `Counter_IntentTracker` | `handler.txt:3-10`, `intent.txt:287-296` | **none** | **always** |

### The defaults, stated plainly

A player who installs this and changes nothing gets:

- headshots at **2.0x** (hitscan) / **4.0x** (projectile) — `csh_headshot_factor_p/h`
- counters at **2.0x**, **x1.5 more** if perfect — `csh_critical_factor`, `csh_perfect_bonus`
- airshots **1.5x**, point blank **1.25x**, long shots **1.35x**
- a stacking cap of **12x** — `csh_damage_maxmult`
- monsters frozen solid for **50 tics** on every counter — `csh_critical_stuntime`
- the world in slow motion on perfect counters
- free spheres on multiplier tiers

Backstabs (`csh_backstab_enabled`) and the gib clamps are the only producers
that ship off.

---

## 2. What is already clean

These read and draw. They write nothing to the world and would survive a split
untouched:

| File | Role |
|---|---|
| `score.txt` (the scoring half) | score, chain, grades, par, records, the packed result cvars |
| `statscreen.txt` | the results screen — UI scope throughout |
| `score_hud.zsc`, `feedback.txt`, `handler_HUDEffects.zsc` | HUD and callouts; `CSH_TimedEffect` subclasses are UI, not actors |
| `hitlocation.txt` | *resolves* where a shot landed. Note it feeds P1 but decides nothing itself |
| `profiles.txt` | per-monster head-zone data table |
| `elements.txt` | reads PB's damage types and counts them. **Confirmed: deals no damage of its own** — no `DamageMobj`, no `A_Explode`, no `newdamage` |
| `champions.txt` | reads Champions' tokens |
| `selftest.txt` | diagnostics, console output only |
| `CSH_TallyArt` (`score.txt`) | portrait resolution, pure lookup |

The hit-zone layer deserves specific credit: it defers to PB's own locational
verdict rather than guessing, and is gated on the inflictor descending from
`PB_Projectile` rather than on a damage-type name. That is the correct consumer
shape and the rest of the mod should look like it.

---

## 3. What I would segregate, in priority order

### 3a. Add a master passive switch — do this first, it is cheap

There is no way to run this mod as a scoreboard today. One cvar, checked at the
top of each producer, would make the question answerable without a refactor:

```
server bool csh_passive = false;   // read-only: score and draw, never alter play
```

It must gate **P1–P8 and P10**. P9 and P12 need the structural fix below.

This is worth doing even if the split never happens, because it makes the
mod's effect on balance a single, testable bit.

### 3b. Split the tree into three

The directory already groups almost cleanly along this line:

| Module | Contents | Nature |
|---|---|---|
| **arcade-core** | `score.txt` (minus payouts), `statscreen.txt`, `score_hud.zsc`, `feedback.txt`, `handler_HUDEffects.zsc`, `elements.txt`, `hitlocation.txt`, `profiles.txt`, `champions.txt`, `selftest.txt` | pure consumer |
| **arcade-combat** | `core.txt`'s `ModifyDamage` and `Counter_Controller`, `slowmo.txt`, `powerups.txt`, the payout half of `score.txt`, `intent.txt` | **producer** |
| **arcade-compat** | `handler.txt`'s `CheckReplacement` block and `csh_classes/compat/*` | **producer, on foreign content** |

The seam is already visible: `csh_Brain.ModifyDamage` both *observes* every hit
(which core needs) and *rewrites* the damage (which only combat needs). Splitting
it means the brain keeps observing and stops assigning `newDamage` unless the
combat module is present.

### 3c. Gate the per-monster attachments (P12)

Three inventory items are given to **every monster, unconditionally**, with no
cvar check anywhere:

- `Counter_Controller` — only needed for counters and the windup cue
- `csh_Brain` — needed for scoring, so this one stays
- `Counter_IntentTracker` — only needed for the intent chain

On a slaughter map that is three thinkers per monster where one would do. Each
should be attached only when its feature is enabled.

### 3d. Reconsider P9 — the puff replacements

`csh_compatHandler.CheckReplacement` (`handler.txt:33-75`) unconditionally
replaces actors belonging to NightShift, Project MSX, Final Doomer and Extra
Crispy. This is inherited from Critical Shots and exists because those mods ship
zero-tick puffs that break hit resolution.

It is the least defensible thing in the tree for a mod that wants to be sterile:
it is **not gated**, it rewrites other mods' content, and all four targets are
mods the player does not currently run. Either gate it behind a cvar that is off
by default, or move it to a separate optional compat pk3.

### 3e. Flag, do not necessarily change: P8

Driving Bullet Time X by synthesising its keypress is, as the comment says, the
only way in without a compile-time reference. It is well-reasoned and documented.
But it means this mod **operates another mod on the player's behalf**, which is
worth a conscious decision rather than an inherited one.

---

## 4. Non-findings worth recording

Things that look like gameplay writes and are not:

- **The elemental status layer does not deal damage.** It reads PB's damage
  types and counts them. Doing otherwise would double-dip, and it does not.
- **The hit-zone layer does not invent multipliers.** It reads PB's verdict.
- **Nothing replaces or intercepts monster spawning.** `WorldThingSpawned` is
  used only to attach inventory and accumulate par.
- **`csh_*` inventory on monsters cannot collide** with another mod's
  `A_JumpIfInventory` — the prefix is unique in this tree.
- **The results screen is UI scope throughout** and cannot write play state
  even by accident.

---

## 5. One thing outside this mod

`Addons/GAMEPLAY/mk-champions[20210309].pk3` was modified in place by an earlier
session (four null guards added). It is the only foreign file this tree edits.
Backup at `E:/tmp/mk-champions[20210309].orig.pk3`. If "sterile" is meant to
include the install, that patch belongs upstream or in a separate override.
