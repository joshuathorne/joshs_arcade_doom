# Audit — performance and organisation

Run 2026-11-10 over the arcade mod and the counter half of the parry mod.
Every number here was measured, and the two items that were REJECTED were
rejected by measurement rather than by argument. That is the point of the
document: it records what was found to be fine as carefully as what was fixed,
so nobody re-opens them.

---

## Fixed

### P1 — the element classifier ran 41 substring scans on every hit

`CSH_Elements.Classify` has a fast `Name` switch and then a fallback of
**41 `IndexOf` scans** over a `String.Format` + `MakeLower` copy.

That fallback was not the rare path. PB's bullet weapons replace the damage
type with the ZONE they hit — `Head`, `Leg`, `Arm`, `Dick` — and none of those
are in the switch, so an ordinary PB bullet paid all 41 scans and got `-1`
back. Against the two facts already documented in this tree — `ModifyDamage`
runs **twice per PB bullet** (30 of 30 measured) and a shotgun blast is eight
to twelve pellets — one trigger pull cost roughly **650 to 1000 discarded
substring scans and 16 to 24 string allocations**.

Fixed with a memo on `CSH_ScoreHandler`: `ElementOf(Name)`. A `Name` is an
interned int and a session sees tens of damage types, so after first sight it
is one `Map` lookup. **The classifier is untouched and still `clearscope`** —
this is a cache in front of it, not a second copy of its rules.

### P2 — the style path allocated four strings per hit

`core.txt` formatted and lowercased both the damage type AND the inflictor's
class name on every damaging hit, gated only on `csh_style_moves` (default on),
with the same ×2 ×pellets multiplier. Now `CSH_ScoreHandler.StyleMoveFlags`,
memoised.

**Two memos, not one.** A damage type and a class name are asked different
questions — "is it kick" against "does it contain knife or thrown" — so a
single cache keyed on the `Name` would answer the second with the first's
result for any `Name` that is ever both. Nothing in this stack is, but that is
an observation about today's content, not a property of the code.

### Proof for both: `CSH_ScoreHandler.MemoSelfCheck()`

A cache that returns different answers is worse than the scans it saves, so the
memos are checked against the uncached classifiers at map load, under
`csh_selftest`, from `CSH_Diagnostics.Run`.

This exists for exactly the reason `csh_PBScale.SelfCheck` does, and says so:
**the damage path only runs when the player SHOOTS**, so neither a compile nor
an unattended probe run ever exercises a memo. 18 damage types covering the
fast switch, the substring fallback, PB's four zones and the ordinary
non-elements — each asked **twice**, because a cache can only ever disagree on
the second answer.

Measured in engine on the real stack:

```
csh memo selfcheck: 18 types x2, kick=1024 none=0 | all agree
```

`1024` is `CSH_KICK` (`1 << 10`). It is a non-static method deliberately:
ZScript cannot read a `static const` array from inside a `static` function,
which is why `csh_PBScale.SelfCheck` is shaped the same way.

### P4 — `CVar.FindCVar` every tic

`CSH_ScoreHUD.WorldTick` and `Counter_IntentChain.WorldTick` each resolved two
cvars by name every tic. A cvar is registered at load and never appears later,
so the lookup can only ever return the same pointer. Both now resolve once and
cache, **including the null** — otherwise the absent-counter-mod case pays two
failed hash lookups a tic forever.

### O2 / O3 — dead code in `handler.txt`

* `csh_FightPuff` was declared and referenced nowhere; the class actually used
  is `csh_compat_FightPuff` in `compat/nightshift.txt`. Deleted.
* A commented-out `RenderOverlay` block sat inside `criticalShotsHandler` —
  dead code kept as a comment, which `CLAUDE.md` prohibits. Deleted.

117 lines to 62. The `/* Dear Modders */` note stays: it is the rationale for
why the compat handler exists at all, not dead code.

---

## Measured and REJECTED — do not re-open without new numbers

### P3 — "three sweeps of AllActorClasses at every map load"

`IntentKeys` (`bISMONSTER`) ⊃ `AttackMastery` (`+COUNTKILL`) ⊃ `BossCoverage`
(`+BOSS`) are nested subsets walking the same **18,431 attack states**, and
could share one pass. Timed on the real stack:

```
counter selftest 8ms total: keys 7ms, bosses 0ms, mastery 1ms
```

**8ms, once per map load.** Merging three clear single-purpose functions into
one to save ~5ms per map load makes the code worse for nothing. Left alone,
with the measurement recorded in `attach.zs` so the next reader does not redo
it. (Of the 8ms, 7 is `IntentKeys`, and most of that is its per-state
`String.Format` for the collision triple — that is where to look if this ever
does matter.)

### Things that look like faults and are not

| looks wrong | why it stays |
|---|---|
| `StatusColor` declared, never referenced | in `csh_classes/SBS/` — Lewisk3's vendored library, `CLAUDE.md` forbids touching it |
| `EffectPropeties` is a typo | `handler_HUDEffects.zsc` is also "Written by Lewisk3"; renaming diverges from upstream for the same reason |
| `csh_PBScale` parses a 366-line table | guarded by `if (loaded) return` — once per session, not per map |
| backstab formats a string per hit | gated on `csh_backstab_enabled`, which defaults **false** |
| 13 classes referenced only in their own file | powerup actors reached by name from their own dispatch; correct as-is |

A brace-style consistency metric was also tried and discarded: it counted
ordinary nesting and signalled nothing.

---

## O1 — the `CSH_ScoreHandler` split. DONE 2026-11-10.

`score.txt` was 3,581 lines; it is **3,094** now, with **504** in a new
`csh_classes/records.txt` holding `CSH_Records`. Sixteen methods moved —
`AddToCVar`, `MaxIntoCVar`, `MapKey`, `IsMapDataLump`, `SetKeyNow`,
`SetMapCountNow`, `SetTotals`, `RankName`, `FieldFor`, `GetHighScore`,
`GetHighRank`, `RecordTitle`, `RecordHighScore`, `EvictToFit`, `TableLength`,
`PrintRecords` — all static, all working on cvar-backed string tables.

It was done alone, as this document asked, and the cut turned out to be a real
seam: the only two things the block reached back for are `RankIndex` and
`Get()` (for the set figures `PrintRecords` reports), both now spelled out
rather than implicit. `const CHAR_CEILING` moved with `EvictToFit`, its only
reader — a const that follows its one caller is a good sign the boundary was
where the code already was.

`CommitRecord()` deliberately **stayed** on the handler: it is the one member
of the cluster that touches live state (`mapHighScore`, `setKey`, the dirty
flag).

**No shim.** Every call site was rewritten — 19 inside `score.txt`, plus
`selftest.txt:122` and two in `statscreen.txt` that named
`CSH_ScoreHandler.MapKey` / `.RankName` directly.

**The receipt.** Compiling proves a move loaded, not that it still works, so
the moved code was run on real data and diffed. `E:\tmp\rec_ab.ps1` seeds
`csh_score_table` with a known four-map table and fires arcade's own
`csh_records` netevent, which exercises `PrintRecords`, `FieldFor`,
`TableLength`, `RankName`, the sort and the totals; `csh_selftest` adds the
`MapKey()` line, which fingerprints the map by lump lengths. The shipped pk3
predates the split and the source tree has it, so `-Mode pk3|src` is a free
A/B:

```
Arcade Doom - map records
  MAP01    E1   Entryway                       12345   A
  MAP02    E1   Underhalls                      6789   C
  MAP03    -    The Gantlet                      500   F
  MAP07    E2   Dead Simple                    98765   S
  4 maps, 118399 points total
csh memo selfcheck: 18 types x2, kick=1024 none=0 | all agree
  key MAP01#7798
```

**Byte-identical before and after**, `MapKey`'s fingerprint included. Full
stack 1337 / 9 / 5, all three audits clean, `joshs_arcade_doom.pk3` now 266
entries.

Verified both ways, as the "a replacement that does not match does nothing"
rule demands: each of the sixteen names appears **0** times in `score.txt` and
**once** in `records.txt`, and both files balance their braces.

## P5 — "9 String.Format per frame". MEASURED AND REJECTED.

Timed in-engine on the real stack against a control loop doing the same
arithmetic and assignments without the format, so the figures are the
format's own cost (`E:\tmp\recprobe`, 20,000 iterations each):

```
control (no format)     0.041 ms   0.002 us/iter
String.Format %d        1.751 ms   0.085 us/call net
String.Format two %d    3.642 ms   0.180 us/call net
String.Format %.1f      4.412 ms   0.219 us/call net
=> 9 per frame ~= 0.0015 ms, 0.009% of a 60fps frame
```

**0.0015 ms a frame — about one eleven-thousandth of the budget.** Caching the
"effectively static" labels means a cached string plus the value it was
formatted from, per label, kept in sync by hand, to save 1.5 microseconds.
That is the P3 trade again: three clear call sites made worse for nothing.
Do not re-open without new numbers.

## Still known and NOT addressed

## O4 — the results-capture cluster. ATTEMPTED AND REJECTED, 2026-11-10.

The original audit named this as the second cut. It was measured before being
attempted, and the measurement says do not:

```
                      handler members   reference sites
records cluster (done)         2              2        read-only
results capture               30             73        including WRITES
```

`CaptureResults` does not merely read the handler, it **sets** `resTitle`,
`resRecord`, `resBody` and `resTimer` on it, and the block reaches 8 handler
METHODS (`GetScore`, `EffectivePar`, `GradeFor`, `AddTally`, `SourceName`,
`TopSource`, `Cleared`, `ShowLiveResults`) as well as 22 fields. Moving it
means threading the handler through every one of those 73 sites.

That is not a module with a seam; it is the handler serialising its own state,
and the only thing the move would buy is a smaller file. Against that: 73 edit
points in the heart of the mod, in a tree whose highest-cost defect class is
"a replacement that does not match does nothing and reports nothing", at a
moment when nothing can be playtested to catch a subtle regression.

The records cut was worth doing because it was genuinely separable. This one
is a line drawn through the middle of a class. **`score.txt` at 3,094 lines is
no longer "a third of the mod's ZScript"**, which was the complaint; leave it.

Reopen only with a reason better than file size - if the results card ever
needs to exist without the handler, for instance.

---

## The CLAUDE.md rules audit, 2026-11-10

Prompted by a hedge that did not survive contact: an earlier pass reported
"its defects are small and its rules are mostly kept" on the strength of
**7 of ~16** rules checked and a scan of **4 of 15** files. Widening the scan
immediately found a third copy of a magic number the same pass had just
declared fixed. The lesson is in the method, not the finding: *say which rows
were checked, not how it felt overall.*

Every rule below was then checked properly. **Two were violations and are
fixed; the rest are clean, several for structural reasons worth recording so
they are not re-checked.**

### Fixed

**A hardcoded, triplicated threshold.** `chain >= 5` decided when a fatality
calls itself RIP AND TEAR rather than BRUTALITY â€” in `elements.txt` twice and
`feedback.txt` once, where it also drove the tag colour. A player-facing
number with no dial and three places to remember. Now `csh_gk_ripandtear`
with a menu entry, so the word and the colour change on the same rung.

**An over-long comment, mine.** The 34-line block at the top of the
double-pass guard in `core.txt` carried ~14 lines restating measurements that
now live in this document's `AUDIT-SCALING.md` companion. Trimmed to the
citations and the traps, which is what the rule asks for.

### Clean, with the reason

| rule | verdict |
|---|---|
| reserved words as identifiers | none |
| `static const` array read in a `static` function | none |
| pushing into another class's `Array<>` | none |
| `player.ReadyWeapon` without a null check | none |
| cvar-driven array indexing | `CSH_Powers.ForTier` clamps to the enum range **and** both callers guard on `t <= CSH_PWR_NONE` |
| backwards-compatibility residue | not one `// removed`, alias or dead re-export |
| half-built work | one stray `// maybe for 1.9` on a class that is used |
| art by bare name / dials surfaced / cross-mod deps | the three existing audits pass |

**Unqualified `static` scope â€” unviolatable, not merely clean.** ZScript
enforces scope at COMPILE time: this session alone produced "Expression must
be a modifiable value" for a `UiTick` writing play fields, and exit 127 for
restating `ui` on an inherited override. A scope violation cannot exist in a
mod that loads. The one apparent hit â€” `CSH_StatusScreen.Ring`, bare, called
from `score_hud.zsc` â€” is correct: `ScreenJob : Object UI`
(`engine/screenjob.zs:2`), so the whole `StatusScreen` chain is UI-scoped and
a bare static inside it is ui. **The audit for this rule is the compile.**

**Int field defaulting to 0 where 0 is meaningful.** `CSH_ElemType` starts at
`CSH_EL_FIRE = 0`, so this one is live rather than theoretical. Exactly one
field stores an element â€” `CSH_Effect_ElemPip.element` â€” and it is set
explicitly at its single construction site (`feedback.txt:1027`). The
historical finisher bug stays fixed at `CSH_FIN_NONE = -1`.

**"Missing" and "legitimately zero" in one return.** `TopSource` returns a
TUPLE, which is the fix this rule prescribes. `ElemDamageTotal`, `KillValue`,
`EffectivePar` and `Performance` all have a zero that means the same thing to
every caller. `GetHighScore` remains the documented exception.

**Cvar hygiene.** 240 declared, **every one referenced** â€” no dead dials.
Nothing is referenced-but-undeclared except six deliberate `FindCVar` reads of
the parry mod's cvars, which is the dependency-free pattern working.

**Generated assets.** All four generators were re-run and the output diffed
against the shipped files: **131 of 131 byte-identical**, 0 differing, 0
new, 0 missing. Nothing has been hand-edited and the generators really are
deterministic. (`E:/tmp/asset_diff.py` reproduces it; snapshot first.)

**`csh_classes/SBS/` untouched.** No `csh_`/`CSH_` identifier appears anywhere
inside it, which is the strongest evidence available without an upstream
baseline to diff.

**HUD line spacing from font metrics.** Every advance in `score_hud.zsc` goes
through `Adv(fnt, scl) = fnt.GetHeight() * scl * 1.04`. The two constants in
`statscreen.txt` that look like violations are padding around a divider rule,
not line spacing â€” the text advances there use `f.GetHeight() * scale` too.
**That one is a false positive a checker would have filed**, which is why this
audit was done by reading.

### Hardcoded numbers, the full picture

Scanning all 19 files rather than four found **32 literal thresholds**. Most
are animation and layout â€” alpha fades, retry counts, sprite scale â€” and
correctly not dials. Two remain arguable and are left alone deliberately:
`feedback.txt:955` has a 50/25/10/4 multiplier-to-tier ladder, and
`powerups.txt:135-137` hardcodes the multiplier bands that select each tier's
cvar. Both are presentation cadence rather than balance; raise them only if a
player asks to move them.

