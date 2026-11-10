# TODO — verified 2026-11-10

Every item below was checked against the CODE on this date, not carried
forward from an older note. That matters here: a sweep on 2026-11-10 found
**five** items listed as open across these repos that were already done or
were never defects — the rally, `csh_intent_tics`, chain persistence, the
grade ladder, and this file's own contents. Assume anything not dated is
stale until you have opened the file it describes.

This replaces a plan written 2026-11-09 that opened with "Running now: the
attack data capture". That capture landed long ago.

**Companion documents.** `AGENTS.md` is the authoritative per-mod reference
and reads as a changelog; `HANDOFF.md` is state; `AUDIT-PERF.md`,
`AUDIT-SCALING.md` and `AUDIT-GAMEPLAY.md` are findings, including what was
measured and REJECTED so it is not re-opened; `../INTEGRATION-HANDOFF.md` is
the cross-mod contract with the parry/counter mod.

---

## 1. Playtest — everything else is blocked behind this

**Nothing in this mod has been seen working in a real fight.** The damage
path only runs when the player shoots, so no compile and no unattended probe
reaches it. Specifically unverified:

- A counter scored end to end. The verdict channel is measured at 128 of 128
  probe samples; the join from that to a score has never fired.
- The three parry impact states — RETURNED, PARRY KILL, SOUL PUNT.
- Edge C's granted counter window (a returned shot opening one).
- The element-pair composite and the new combo throttle.
- **Whether the six named element combos fire often enough to be
  recognisable.** This is the measurement that would decide whether they earn
  their place; `csh_debug_elements 1` through one real map answers it.
- The rebalanced damage ladder, and the recalibrated grade ladder.

Run with `csh_debug_passes 1`, `csh_debug_elements 1`, `csh_debug_crits 1`,
`parry_debug 1`, and **`+buddha`, never `+god`** — god returns from
`P_DamageMobj` before `WorldThingDamaged` fires, so anything that learns from
being hit learns nothing.

Two numbers changed on 2026-11-10: `csh_damage_curve` (9.0 → 3.0) and
`csh_rank_refchain` (15 → 10). Both are design constants and therefore
`noarchive` now, so the file's value is what you get — no config can hold the
old one. `netevent csh_report` confirms it: "all 230 values match
cvarinfo.txt".

## 2. The stun freeze — a design question, not a bug

`AGENTS.md` §8. Brackets and a light say "countered"; holding the monster on
one frame says it too, and the two together may be one statement too many.
Wants play.

## 3. P5 and the second extraction — both REJECTED, do not redo

Recorded in `AUDIT-PERF.md` with their numbers. Summarised so nobody
rediscovers them:

- **9 `String.Format` per `RenderOverlay`**: measured at 0.0015 ms a frame,
  0.009% of a 60 fps budget. Caching them adds per-label state to save 1.5
  microseconds.
- **The results-capture cluster**: 30 handler members across 73 sites,
  including WRITES to `resTitle`/`resRecord`/`resBody`/`resTimer`. It is the
  handler serialising itself, not a module. The records cut was worth doing
  because it had 2 read-only references; this is not the same shape.

## 4. Table coverage - surfaced by the stack report, not yet acted on

`netevent csh_report` measures what the harvested PB tables actually cover:

```
attacks        1463 rows, 0 stale, 274 live monsters unlisted
parry roster    145 rows, 0 stale, 329 live monsters unlisted
```

Nothing is STALE - the tables match the PB currently loaded - but the attack
corpus knows 169 of 443 countkill monsters and the parry roster 114. That is
coverage, not drift, and it was invisible before the report existed. Whether
it matters depends on whether the unlisted 274 are monsters you actually
fight; the report is how to find out after a session.

## 5. Projectile hit zones — the one code item left that needs no playtest

`hitlocation.txt:213-218`. The across-axis for `radialFrac` is built from
`source.AngleTo(mo)` — the CURRENT bearing from shooter to monster — not from
the direction the shot actually travelled. For hitscan and melee those are the
same thing. For a projectile that curved, or where the monster moved during
flight, they diverge, and the divergence injects `sin(theta)`: a dead-centre
hit reads 0.34 at 20 degrees of drift and 0.50 at 30, against head radii well
under that.

Still live, because the geometry path still runs: `hit.isHead || pbHead`
(`core.txt:544`) means geometry can declare a headshot wherever PB has not
ruled — non-PB projectiles, or with `csh_zone_strict` off.

The fix is small and local: when the inflictor is a missile with velocity,
take the angle from its own `vel` instead of the bearing.

```zscript
double ang = (inflictor.bMISSILE && (inflictor.vel.x || inflictor.vel.y))
           ? atan2(inflictor.vel.y, inflictor.vel.x)
           : source.AngleTo(mo);
```

NOT done unprompted: it changes headshot detection on a mod that cannot
currently be playtested, and a wrong hit-zone call is more visible than the
drift it corrects. Worth doing with a session that can shoot something.

## 6. Carried over from AGENTS.md §8, which PLAN.md did not list

This file claimed to be the verified TODO and was incomplete — arcade keeps a
second open list in `AGENTS.md` and nothing reconciled the two. Reconciled
2026-11-10:

* **Ladder spacing** — partly addressed by the grade calibration
  (`csh_rank_refchain` 15 -> 10); the rung spacing itself is still a judgement
  that wants play.
* **Scoring balance** — every point value is still a guess. Playtest.
* **`csh_Brain` cost** — attached to every monster. Never measured. The P1/P2
  memo work removed the worst of the per-hit cost; the per-tic `DoEffect` has
  not been timed.
* **The counter telegraph** and **the intent chain** — both unverified in
  play, and both now live in the PARRY mod rather than here. Tracked in
  `../parry/HANDOFF.md`.
* AGENTS.md §8 numbers two different items "5". Cosmetic.

## 7. Small, open, nobody is blocked

- `tools/__pycache__/*.pyc` is in the git index. It **cannot ship** — `pack.py`
  excludes `tools/` wholesale, verified against the built pk3 — so this is
  housekeeping, and removing it is a git action for the player to take.
- `make_rangelist.py` (parry) emits four `ObsidianMark` rows whose art is
  literally `NULL`. The picker drops undrawable rows at load, so they never
  reach the grid. Filtering them in the GENERATOR was tried and **rejected**:
  that rule drops seven rows and three of them are real, visible monsters.

---

## Done, with the dates — so it is not re-opened

| what | when | receipt |
|---|---|---|
| Damage composition curve | 11-09 | `AUDIT-SCALING.md` |
| Ground-truth capture rig | 11-09 | `../intent_sim/GROUND-TRUTH.md` |
| Counter/parry split | 11-09 | counter system lives in `../parry` |
| Edge B — three parry channels | 11-10 | `../INTEGRATION-HANDOFF.md` |
| Edge C — returned shot opens a counter window | 11-10 | same |
| Element-pair composite + combo throttle | 11-10 | same; 21 of 25 pairs now score |
| **Double-pass damage bug** | 11-10 | 386 of 386 second calls suppressed, A/B measured |
| `CSH_Records` extracted from `score.txt` | 11-10 | byte-identical records output, A/B |
| Damage curve recalibrated | 11-10 | `AUDIT-SCALING.md`, 2026-11-10 section |
| Grade ladder calibrated | 11-10 | `cvarinfo.txt` at `csh_rank_refchain` |
| Packers skip working docs by RULE | 11-10 | no `.md` but `README.md` in any build |
| **Menu cut 218 -> 53 settings** | 11-10 | `audit_dials` enforces the split both ways |
| Design constants consolidated | 11-10 | one labelled half of `cvarinfo.txt`, 172 values, all `noarchive` |
| **The stack report** | 11-10 | `netevent csh_report`; measured on the real stack, `AGENTS.md` §3b |
| CLAUDE.md dial rule corrected | 11-10 | all three copies; the old wording built the 218 |
