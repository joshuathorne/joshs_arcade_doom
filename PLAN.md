# Plan — everything currently open, in dependency order

Written 2026-11-09. Five threads are in flight at once and some of them block
each other, so this is the order they have to happen in and why. Each item says
what is already done, because several are half-built.

Companion documents: `AUDIT-SCALING.md` (the damage composition measurement),
`AUDIT-GAMEPLAY.md` (what writes to the world),
`../intent_sim/COUNTER-SPLIT.md` (the counter/parry split),
`../intent_sim/SCHEMA.md` (the attack data contract).

---

## 0. Running now: the attack data capture

**State:** running, clean, in the harness's own arena. 1451 manifest rows,
2 trials each, alternating victim health. 0 placement failures.

Nothing else should touch the engine until it finishes - a compile check is
survivable, a second long run is not.

**When it lands:**
1. `make_table.py` over the trace -> `csh_attacks.txt` + `csh_projectiles.txt`
2. `tools/audit_attack_table.py` must pass
3. live verification: clean table, corrupted table (drift must trip), roster
   mismatch warning, both published channels read by a foreign mod

---

## The principle

**Surface the data that is already there, not only what we add.** PB runs a
locational damage system with authored per-monster zone multipliers, 118
damage-type spellings, elemental statuses - almost none of it ever visible as a
number. This mod's job is to make that legible and then build on top. The parts
that already work this way are the best parts of it (`CSH_Zones` reads PB's own
zone verdict; `language.txt` colours all 118 of PB's damage types). See
`AUDIT-SCALING.md`.

---

## 1. Damage composition — DONE, and it exposed something bigger

**Done.** Bonuses are summed and composed by a curve that approaches
`csh_damage_maxmult` without reaching it, so no stack can run off the chart and
no slider is ever dead. Measured: all nine bonuses went from 911x to 10.16x,
while a lone heavy headshot is 4.12x against its old 4.00x. New dial
`csh_damage_curve` (9.0) is the falloff. Compiles clean.

**What it exposed, and this is now the bigger item:** composing OUR bonuses
correctly does not make the numbers TRUE. PB's `GetLimbDamage` applies its
per-monster zone multiplier BEFORE our `ModifyDamage` sees the damage, so our
baseline is already moved and every figure we report is our own share rather
than what the player experienced. A headshot is already ~2x on a PB monster
before we add anything.

**Next, therefore: a ground-truth capture in the other direction.** Designed
in `../intent_sim/GROUND-TRUTH.md`, every mechanism verified in source:
`player.SetPsprite(PSP_WEAPON, ...)` drives a weapon's own state machine from a
handler (the engine does this itself at `player.zs:391`), `A_Face` takes a Z
offset so a shot can be aimed at a chosen height (`actor.zs:1138`), and PB
REPLACES the damage type with the zone it chose - so every hit reports which
zone it struck alongside the scaled damage. Nothing is inferred and nothing
forbidden is read.

It reuses the arena, the debris sweep and the checkpointing runner. Output is
`class|zone|dmg_median|...|weapon`, and the ratio between two zones on one
monster is the ratio of its two authored multipliers - which is what "PB did
2x" actually means.

---

## 2. Scoped and sighted shots — detection DONE, assets pending

**Done:** two tiers, `CSH_SCOPED` (1 << 14) and `CSH_ADS` (1 << 15), detected
from `DesiredFOV / FOV` so it needs nothing from PB and works on any weapon
that magnifies. Registered for name, colour, score, tint and tier order;
cvars and menu entries in. Compiles clean.

Thresholds are measured, not guessed: over PB's 525 `A_ZoomFactor` calls iron
sights cluster at 1.1x-1.5x and scopes at 3x-4x, and recoil uses the OTHER
side of 1.0 (0.80-0.995), so aiming and kick cannot be confused.

**Pending:**
- callout art for both, via `tools/make_callouts.py`
- stings for both, via `tools/make_sounds.py` + `sndinfo.txt` entries
- no damage factor yet, deliberately - that waits for item 1

---

## 3. The counter/parry split

**Decided:** the counter system owns detection, the window, PERFECT and its own
damage scaling. Arcade consumes a published verdict and scores it. Arcade keeps
turbo knobs that AUGMENT, defaulting to no effect.

**Blocked on nothing technically, but it should follow item 1**, because
arcade's amp is one of the knobs that item 1 makes meaningful.

**The contract:** the counter system publishes one int per monster - 0 not
counterable, 1 counterable, 2 counterable and inside the perfect band. Arcade
never sees a tic count or a band width, so it cannot drift from the producer's
answer, and the fallback path is covered for free.

**The hard constraint:** a cvar has exactly one owner. Every cvar in the move
list leaves `cvarinfo.txt` in the same pass it arrives in the counter system's,
and every arcade read of one becomes a runtime lookup at the same time. There
is no intermediate state that loads, so this is one atomic change with
`tools/audit_dependencies.py` as the gate.

Standalone defaults drop so counters are mild outside the arcade amp; the
archived values stay as they are, so nobody's tuned config changes under them.

Full detail: `../intent_sim/COUNTER-SPLIT.md`.

---

## 4. Outstanding asset work, batched

Worth doing in one pass rather than per feature:

- scoped / sighted callouts and stings (item 2)
- `csh_projectiles.txt` regeneration whenever the attack table is regenerated
  (automatic - `make_table.py` writes both)

---

## 5. Playtest

**Nothing in any of this has been played.** Every figure reported is a compile
result, a source citation, a measurement or a live readout. The table, the
counter window, the commit layer, the scoped states, the menu entries: all
arithmetic and instrumentation.

That is the gap that matters most and it is the one thing that cannot be closed
from here. Everything above should reach a state worth playing before more is
added on top.

---

## Deliberately not doing

- **Patching the engine.** Exposing `FState`'s label and action function would
  dissolve the whole attack-table problem, and it is ruled out: it makes the
  setup non-standard and every UZDoom update a rebase.
- **Rolling damage to read it.** `GetMissileDamage` performs the roll
  (`p_mobj.cpp:3274-3305`) and consumes the playsim RNG. Reading a number must
  never change the game.
- **Publishing the attack's name.** `missile3` and `attackhandler` are PB's
  internal jargon. Identity is published; a presentation layer can own authored
  vocabulary if one is ever wanted.
- **A declaration lump** for other mods to describe their own monsters. Good
  idea, no consumer yet, no format agreed.
