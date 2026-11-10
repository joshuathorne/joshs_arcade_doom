# Damage scaling audit — the cap is doing the balancing

Written 2026-11-09, prompted by the question of how arcade should "amp" the
counter system without the two mods fighting. The answer turned out to be a
problem in how this mod composes bonuses generally, so it is recorded here
rather than inside the counter split.

---

## The principle this is all in service of

**This mod surfaces the data that is already there, not only what it adds.**

Project Brutality already runs a locational damage system with authored
per-monster zone multipliers, 118 distinct damage-type spellings, elemental
statuses and gore states. Almost none of that was ever visible to a player as a
number. The arcade layer's job is to make it legible and then build on top -
not to invent a parallel set of figures that talk about itself.

Parts of the mod already work this way, and they are the parts that came out
best: `CSH_Zones` reads PB's own locational verdict instead of guessing from
geometry, and `language.txt` colours all 118 of PB's damage-type spellings
rather than the handful this mod invented.

Scaling is where it does not. Every multiplier reported is this mod's own
contribution, measured from a baseline that PB has already moved. That makes
the figures smaller than the truth and, worse, it makes them about the wrong
thing: the player wants to know what just happened to that monster, not what
share of it this mod is responsible for.

Everything below follows from that.

---

## The plumbing is fine

There is one chokepoint, which is the right shape. `csh_Brain.ModifyDamage`
accumulates a single `double mult` and applies it once:

```zscript
double capped = min(mult, max(1.0, csh_damage_maxmult));   // core.txt:613
int finalDmg = max(1, int(round(damage * capped)));
```

Nine cvars multiply into that accumulator:

| bonus | factor | line |
|---|---|---|
critical (counter) | `csh_critical_factor` 2.0 | 308 |
perfect | `csh_perfect_bonus` 1.5 | 313 |
hit zone | `csh_zone_headbonus` 1.5 | via `factor`, 468 |
headshot, hitscan | `csh_headshot_factor_p` 2.0 | 468 |
headshot, heavy | `csh_headshot_factor_h` 4.0 | 468 |
backstab | `csh_backstab_factor` 10.0 | 509 |
airshot | `csh_airshot_factor` 1.5 | 526 |
point blank | `csh_pointblank_factor` 1.25 | 534 |
long shot | `csh_longshot_factor` 1.35 | 539 |

Cap: `csh_damage_maxmult` 12.0.

## The composition rule is not fine — measured

Stacking is **purely multiplicative**, so bonuses compound rather than add.
Enumerating every combination of one to five of the nine bonuses at their
shipped defaults:

```
worst case                                        240x
combinations of 1-5 bonuses                        381
of those, already at or over the 12x cap    237  (62%)

smallest stacks that already hit the cap
   40.0x   headshot(heavy) + backstab
   20.0x   headshot(hitscan) + backstab
   20.0x   critical + backstab
   15.0x   perfect + backstab
   15.0x   backstab + zone head
```

**So the cap is the operative rule and the knobs mostly are not.** Two bonuses
is enough to saturate. Past that point every slider in the Damage menu does
nothing, which means:

- tuning is misleading - raising `csh_longshot_factor` from 1.35 to 1.5 changes
  nothing in any stack that already saturates
- the shot states stop being distinguishable by damage: a backstab and a
  backstab-plus-perfect-headshot both deal exactly 12x
- `csh_damage_maxmult` is load bearing in a way nothing documents, and lowering
  it silently flattens the whole feature set

There is already one local admission of this: `csh_headshot_stackfactor` (0.5)
exists specifically to stop headshot bonuses compounding. The problem was felt
once and patched in one place rather than generalised.

## What to do instead

The problem is not that bonuses are being thrown away at the cap. It is that
**the scaling model has no ceiling of its own** and a hard clamp is catching
it. Fixing that means scaling properly, not adding fewer knobs.

Three models, same nine bonuses at their shipped defaults:

| model | one bonus | two | all nine | bounded? |
|---|---|---|---|---|
| multiplicative, today | 4.00x | 40.00x | **911x** | no |
| additive, `1 + SUM(f-1)` | 4.00x | 13.00x | 17.10x | **no** |
| soft, asymptotic | 4.12x | 9.10x | **10.16x** | **yes** |

Additive is not the answer - it is less explosive but still unbounded, and it
still needs the clamp. The bounded form is:

```
S    = SUM(factor - 1)                   // total bonus earned
mult = 1 + (cap - 1) * (1 - exp(-S / k)) // approaches cap, never reaches it
```

with `k` around 9 at the current defaults.

What this buys, and why it is the right shape:

- **It cannot go off the chart.** `csh_damage_maxmult` stops being a wall and
  becomes an asymptote. There is no stack of bonuses, present or future, that
  can exceed it.
- **No knob is ever dead.** Piling bonuses on still moves the figure every
  time - 7.95x, 9.10x, 9.41x, 9.68x, 9.80x, 9.92x, 10.03x, 10.11x, 10.16x -
  so tuning any slider always does something, and a new bonus can be added
  freely.
- **The common case barely changes.** A lone heavy headshot is 4.12x against
  today's 4.00x. Only the pile-ons are reined in, which is exactly where the
  current model is absurd.
- **It absorbs the outlier.** `csh_backstab_factor` at 10.0 is a bonus of 9.0,
  which is 56% of the 16.1 total available - under the current model that one
  value dominates everything. The curve keeps it dominant but finite, so the
  values do not have to be renegotiated to make the model sane.

`k` should be a cvar, because it is the one number that says how fast bonuses
stop mattering, and that is a feel decision.

**This is a balance change and should not be quiet.** Each factor keeps its
meaning - "this bonus is worth +N" - and only the composition changes, so no
tuned number is being silently redefined. But big stacks deal visibly less, so
it wants `csh_damage_softcap` as a switch, defaulted ON: shipping a model that
is known to reach 911x as the default is worse than changing the feel.

## The deeper problem: we are not measuring from ground truth

Everything above composes OUR bonuses correctly. It does not make the numbers
TRUE, because the damage we start from is not a baseline - PB has already
scaled it.

`GetLimbDamage(baseDamage, damageType, ...)` in PB's `PB_LocationalDamage`
mixin returns `scaledDamage`, and hands that to `DamageMobj`. So by the time
`csh_Brain.ModifyDamage` sees a number, PB's zone multiplier is already in it.
Those multipliers are per-monster properties - `dmgHeadMult`, `dmgTorsoMult`,
`dmgLowTorsoMult`, `dmgArmMult`, `dmgDickMult`, `dmgLegMult` - with these
fallbacks when the victim is not a `PB_Monster`:

| head | torso | low torso | arm | dick | leg |
|---|---|---|---|---|---|
| 2.0 | 1.5 | 1.0 | 0.8 | 1.25 | 0.7 |

**Consequences, and they are not small:**

- A headshot on a PB monster is already about 2x before this mod adds anything,
  and `csh_zone_headbonus` (1.5) has been stacking on top of a figure nobody
  accounted for. The real multiplier for a headshot is PB's times ours.
- Every number this mod reports is therefore ITS OWN CONTRIBUTION, not what the
  player experienced. A callout saying 2X when PB also did 3x is wrong by the
  more interesting factor.
- The per-monster values are authored, so this is not a constant we can look up
  once - a headshot is worth a different amount on different monsters.

**What it should say instead.** The honest figure is total observed scaling:

```
total = (damage we are about to deal) / (damage with no zone and no bonus)
```

so if PB did 2x and we did nothing, the callout reads 2X; if PB did 3x and we
added 2x, it reads 5X (or 6X, depending on whether ours composes additively on
PB's - a decision, not a fact).

**Can we read PB's multiplier directly?** No. It is a property on
`PB_Monster`, and reading it needs a compile-time cast to a foreign class,
which is the one thing this mod refuses. The damage TYPE arriving at
ModifyDamage tells us WHICH zone PB chose (already used), but not what it was
worth.

**So it has to be measured, and it can be.** The same harness that measured
monster attacks can be pointed the other way: give the player a weapon, force
its Fire state at a monster held in a known pose, and record the damage per
zone. The ratio between a torso hit and a head hit on one monster with one
weapon IS that monster's head multiplier - no inference, no PB dependency, and
no reading of anything we are not allowed to read.

That is a second capture direction and a real piece of work. Until it exists,
every damage figure this mod displays should be understood as its own
contribution rather than as the truth, and that limitation belongs in the
readouts rather than in a comment nobody reads.

## How this bears on the counter split

Arcade's amp knobs multiply into the same accumulator. Under the current rule
they would be the knobs MOST likely to do nothing, because a counter already
arrives with `csh_critical_factor` and often `csh_perfect_bonus` attached and
is one bonus away from the cap. Fixing the composition first makes the amp
meaningful; adding the amp first makes the saturation worse and harder to see.

**Order: composition rule, then the amp.**

## Not checked

How often the cap actually binds in play, as opposed to across the
combinatorial space. That needs a counter on the real stack - the cheap version
is to count hits where `mult > csh_damage_maxmult` and report it alongside the
existing debug readouts. Worth doing before changing the rule, because 62% of
combinations is not 62% of hits: backstab in particular may be rare.

---

# 2026-11-10 â€” re-derived, because the premise changed underneath it

**Everything above was measured against behaviour that no longer exists**, in
two ways. The multiplicative stacking it describes was replaced by the summed
bonus and the asymptotic curve. And until 2026-11-10 the whole composition ran
**twice** on every PB bullet, so what a player actually felt was `cappedÂ²` â€”
the ceiling was effectively 144, not 12. No conclusion drawn from the old
behaviour survives that, including this document's headline.

Re-derived from the shipped defaults, single-applied
(`E:\tmp\scaling_now.py`):

## The headline inverted

"The cap is the operative rule and the knobs mostly are not" is **no longer
true, in both halves.**

```
reachable combinations              23
within 5% of the 12x cap             0   (0%)
worst case                        8.52x
median                            7.95x
```

The cap never fires â€” and that is correct, not a fault: the curve makes it an
**asymptote**, approached and never reached, so "nothing hits the cap" is the
design working. The hard clamp this document was written about is gone.

And the knobs now do move. A +0.15 nudge at the defaults:

```
pointblank  +13.6%     headshot  +10.8%
longshot    +12.3%     airshot   +10.8%
backstab     +0.8%  <- the one exception
```

Exactly inverted from the old finding: every slider is live except backstab,
which sits out on the flat of the curve where its own slider does nothing.

## The one real defect: backstab was 85% of the budget

```
site                 factor   adds    alone   % of cap
headshot (PB ruled)    1.50   0.50    1.59x      5.4%
backstab              10.00   9.00    7.95x     63.2%
airshot                1.50   0.50    1.59x      5.4%
pointblank             1.25   0.25    1.30x      2.7%
longshot               1.35   0.35    1.42x      3.8%
counter amp            1.00   0.00    1.00x      0.0%   <- off by default
counter perfect        1.00   0.00    1.00x      0.0%   <- off by default
```

**Backstab contributed 9.00 of the 10.60 total available bonus â€” 85%, an 18:1
ratio against the next largest.** Because bonuses are summed before the curve,
a factor is a claim about this shot's share of the whole budget, and that
claim was wrong by more than an order of magnitude.

The result was bimodal rather than graded: every combination containing a
backstab landed near 8x, every combination without one at 1.3-2.5x, and
nothing in between. Only five of the seven damage sites move anything at all,
since `csh_counter_amp` and `csh_counter_amp_perfect` both default to 1.0 (on
purpose â€” an existing config holds `csh_critical_factor` 2.0 in the counter
mod, and amping on top would silently make it 3.2).

**`csh_backstab_factor` is now 3.0.** Every other factor is untouched, because
every other factor was in band â€” the smallest change that fixes the thing that
is provably wrong.

| shot | was felt (x2 bug) | shipped defaults | now |
|---|---|---|---|
| body, point blank | 1.69x | 1.30x | 1.30x |
| body, long range | 2.02x | 1.42x | 1.42x |
| headshot | â€” | 1.59x | 1.59x |
| headshot + long range | â€” | 1.99x | 1.99x |
| headshot + airshot | 2.16x | 2.16x | 2.16x |
| **backstab** | **63.26x** | **7.95x** | **3.19x** |
| backstab + headshot | 66.78x | 8.17x | 3.67x |
| everything at once | 72.54x | 8.52x | 4.42x |

## What was considered and NOT done

Recalibrating the curve as well â€” `cap` 9 with `curve` 3.5 and backstab 3.5 â€”
produces a wider ladder (1.55x to 6.34x) and makes the cap meaningful again.
It was rejected: it buffs the ORDINARY shot by about 20% (a point-blank body
shot goes 1.30x to 1.55x), which is a feel change nobody asked for, and it
moves sliders the player has already tuned. `E:\tmp\scaling_propose.py` prints
four candidates side by side if that call is ever revisited.

## The catch

`csh_backstab_factor` is **archived**. An existing config keeps 10.0, so this
default only applies to a fresh one â€” set it in the console or the Damage menu
to feel it. Same trap as `csh_windup_lightsize`.

**None of this is playtested.** It is arithmetic over the shipped defaults,
and the ladder it produces is a prediction about feel, not a measurement of
it.

