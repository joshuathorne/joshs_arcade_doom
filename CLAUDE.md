# Claude Code Project Instructions — M.Doom

Read `Addons/CUSTOM/joshs_arcade_doom/AGENTS.md` for the current mod's full
state, hooks and open items. That file is the authoritative per-mod reference.
This file binds Claude Code to the ways of working that keep Doom mod work in
this tree correct, because the usual software instincts fail here in specific,
repeatable ways.

**`parry/CLAUDE.md` and `thermal/CLAUDE.md` carry the same two gates and the
same working principles**, with their own pointer, substrate table and the
prohibitions that apply to them. A lesson is only learned once, so a new one
goes into all three.

This is not an application codebase. It is a mod tree layered on an engine and
two large parent mods, where almost nothing can be verified by running a test.

---

## The mandatory pre-implementation gate

**Before hooking any engine API, damage type, actor field, event, or another
mod's class — read its source.** The source is in this tree:

| What | Where |
|---|---|
| Engine (ZScript base + C++) | `Repos/VkDoom`, `Repos/gzdoom-rt` |
| Project Brutality | `Repos/Project_Brutality` |
| GloryKills add-on | `Repos/glorykills` (and its own `AGENTS.md` damage-type table) |
| Shipped builds, which can drift from the repos | the `.pk3` under `Addons/GAMEPLAY/` |

Skip only for edits entirely inside this mod's own logic that touch no engine or
cross-mod surface.

**Why this exists.** Every significant bug in this mod's history came from
assuming an API behaved sensibly. Each was invisible at compile time, each
produced a feature that silently never fired, and each was settled in under a
minute by reading the source:

- `WorldThingDied` populates **only** `Thing` and `Inflictor`. Testing
  `e.DamageType` there is always false — glory kills could never register.
  (`events.cpp`)
- `InStateSequence` walks only states physically adjacent in memory
  (`while (thisstate == basestate+1)`), so it flickers on any mod whose attacks
  use `goto`/`A_Jump`. It is not an "is attacking" test. (`p_mobj.cpp`)
- A bullet puff spawns at `trace.HitPos`, on the hitbox **cylinder**, not inside
  the monster — so "distance from body axis" is ≈1.0 for every hitscan.
  (`p_map.cpp`)
- `A_Die` passes a **null source and inflictor**. (`actor.zs`)
- Casting a **string literal** to `class<Inventory>` resolves at compile time,
  so naming another mod's class makes this mod fail to load without it.
- PB's acid is damage type `Disintegrate`. There is no `Acid` type. Guessing the
  name meant the whole corrosion layer was dead.

Read the source. Cite it in the comment. Do not infer behaviour from the name.

---

## The mandatory post-implementation gate

**Compiling is not working.** The `-norun` harness proves the mod *loads*. It
proves nothing about whether a feature fires.

Every change ships with **one of these three receipts**, stated plainly to the
user:

1. **A source citation** — "verified against `events.cpp:1756`, that event sets
   only these two fields."
2. **A measurement** — simulate the maths in Python and show the numbers. This
   is how the headshot radial bug, the popup clustering and the PERFECT
   flicker were each proven rather than asserted. A table of before/after
   numbers is worth more than any amount of reasoning.
3. **A readout the user can check** — a `csh_debug_*` cvar that prints what the
   code actually sees. Add one whenever a feature depends on another mod's data.

If none of the three is possible, **say the feature is unverified.** This mod is
largely unplaytested; the user needs to know which parts are claims and which
are facts. Never describe something as working because it compiled.

### Verify the edit landed

A string replacement that doesn't match **does nothing and reports nothing**.
This is the single highest-cost defect class in this tree: three HUD blocks were
silently lost this way and shipped missing for several builds, and one
replacement landed at line 1 and clobbered the top of `core.txt`.

- `assert` every anchor exists before replacing.
- After patching, grep for the thing you added **and** the thing you removed.
- After any structural edit, check brace balance and that the file still starts
  where it should.
- Never report success from a script that cannot fail.

### The compile loop

```bash
"Source Ports/UZDoom 5.0.3/uzdoom.exe" -iwad "Source Ports/DOOM2.WAD" \
  -file "Addons/CUSTOM/<mod>" -norun -nosound -config "E:/tmp/scratch.ini" -stdout
```

exit **57** = clean · exit **127** = script errors with file and line.
A directory loads directly — no repackaging between iterations.
Then run it again with the real stack (`Repos/Project_Brutality` +
the GloryKills pk3 + the mod). Expected baseline noise: exactly one
`"translation" line 1` error, which is **PB's own**. Do not chase it.

---

## Prohibitions with enforceable predicates

- **Never name a variable `states`, `state`, or any ZScript reserved word.**
  `states` produces a cascade of unrelated parse errors. **The hazard
  reaches METHOD names too**, because keywords match
  case-insensitively: a method `Case()` is read as `case` and the file
  dies at its declaration with `Unexpected 'case', expecting
  identifier`. Measured one keyword per compile, 2026-11-14 — **breaks**:
  `Case`, `States`, `Class`, `Const`, `Replaces`; **clean**: `State`,
  `Default`, `Row`, `Flags`, `Color`. `State` passing while `States`
  fails is why this cannot be guessed from how keyword-ish a name looks.
  **A THIRD SHAPE, measured 2026-11-17: a TYPE name breaks on assignment
  and nowhere else.** `String name = x;` compiles and `return name;`
  compiles, because both put `name` where an identifier is expected — but
  the bare statement `name = x;` is read as the start of a declaration and
  dies with `Unexpected '='  Expecting identifier`, pointing at a line
  whose variable was declared happily twenty lines up. So a clean compile
  does NOT clear a name: it clears the uses that file happens to make.
  Every ZScript type is in this class — `name`, `color`, `sound`,
  `state`, `vector2`, `class` — which is why `State` passed the 11-14 run
  and would still break the moment something assigned to it.
- **Never read a `static const` array from inside a `static` function.** ZScript
  reports `Unknown identifier`. Use a `switch` returning each element, or
  inheritance tests.
- **Never leave a `static` unqualified where scope matters.** A bare `static` in
  a non-Actor class is play/data scope and `RenderOverlay` cannot call it. Pure
  helpers are `clearscope static`; anything spawning objects or touching
  handlers is `play static`. UI may read play, never write it.
- **Never push into another class's `Array<>` field.** Rejected as a readonly
  struct. Add a `static` push helper inside the owning class.
- **Never let an int field default to `0` when `0` is a meaningful enum value.**
  Initialise explicitly in `AttachToOwner`. A finisher enum starting at 0
  pre-marked every monster in the game.
- **Never index a cvar-driven array without bounds-checking.** A console can set
  any value; an out-of-range read aborts the VM. This was a live crash in the
  mod as shipped.
- **Never dereference `player.ReadyWeapon` without a null check.** Same class of
  latent VM abort.
- **Never encode "missing" and "legitimately zero" in the same return** on a
  path a caller branches on. `GetHighScore` returning `0` for both "no record"
  and "scored zero" is tolerable only because a zero record is meaningless —
  anywhere else, return a tuple or a flag.
- **Rename a badly named cvar, and migrate its key.** CVARINFO cvars are
  archived, so the tuned value lives under the old key in
  `Game_Config/project_brutality.ini` — the launcher's real config. Renaming
  without touching that file orphans the value and leaves a dead key behind
  forever. So: `grep -n "^oldname" Game_Config/project_brutality.ini`, rewrite
  any hits to the new key in the same pass as the code change, and the
  player's settings travel with the rename.

  **THE INI IS ONLY HALF OF IT, and "no hits" does not mean free.** The other
  half is `CVar.FindCVar('oldname')` IN ANOTHER ARCHIVE - a string, which no
  compiler sees. Both mods go on compiling and the reader silently gets null
  forever. So grep the whole tree, pk3s included, not just this mod:
  `csh_cancel_aim` is declared by the parry mod, `noarchive` so it appears in
  no ini at all, and read by the arcade's threat panel
  (`csh_classes/threat.txt`). By the ini test alone that rename is free; it
  would blank a HUD panel. Measured 2026-11-22.
  The `csh_` prefix survives from a mod three names ago, and 204 configured
  keys is the size of that migration — not a reason it cannot happen.
- **Never reference this mod's own art by a bare name.** Always the full path
  with extension: `"Graphics/cshicon/csh_el_fireH.png"`, never `"csh_el_fireH"`.
  48 files here shorten to a lump name another file also shortens to
  (`csh_overkill.png` and `csh_overload.png` are both `CSH_OVER`), because the
  engine stores an 8-char shortName per entry and names textures from it
  (`filesystem.cpp:114-172`, `texturemanager.cpp:456`). A name containing `/`
  is resolved through `CheckNumForFullName` instead and bypasses truncation
  entirely — *"we intentionally only look for textures in subdirectories"*,
  `texturemanager.cpp:244-250`. So the path form is what makes the collisions
  inert; a bare name silently resolves to the wrong file or to nothing.
  `tools/audit_art_names.py` enforces it. The same applies to `sounds/`, where
  SNDINFO already quotes full paths.
- **Never edit generated assets.** PNGs and WAVs under `graphics/` and `sounds/`
  are build output. Edit `tools/make_*.py` and rerun. Both are deterministic.
- **Never hand-draw what a real glyph library already draws.** Hand-plotted
  flame and snowflake polygons were abandoned after several rounds; Font
  Awesome's geometry, rasterised and recoloured, took one pass.
- **Never write to `C:`.** Scratch goes to `E:\tmp`, where the harness, the
  probes and the tooling already live; tools are at `E:/tmp/pylibs` and may
  need reinstalling. **The reason this rule used to give was "the drive is
  full — 0 bytes free", and that is no longer true**: measured 2026-11-10,
  C: has 169 GB free and E: has 74 GB, so the drive the rule sends scratch
  TO is the tighter of the two. The rule stands as a convention — it keeps
  scratch out of the user's profile and next to the harness — but do not
  repeat the old justification.
- **Never modify `csh_classes/SBS/`.** That is Lewisk3's HUD projection library,
  vendored and unmodified. Extend around it. **Including comments** — a note
  added above `ProjectToHUD` on 2026-11-18 had to be reverted byte-for-byte,
  because the value of a vendored file is that it diffs clean against upstream
  and a comment breaks that as surely as code does.
- **And do not "fix" SBS's per-call view rebuild.** It derives the camera basis
  inside `ProjectToHUD` for every actor, where libeye's own shape caches it
  once a frame (`Reorient`/`BeginProjection`) — an aspect ratio, a `tan` and
  six trig calls per projection, plus a `new("ViewProjection")` per
  `GetActorViewProj`. Measured 2026-11-18 at the live-prop cap of 30 and
  30,000 projections: **0.0070 ms a frame as written against 0.0040 ms
  hoisted — a 0.0030 ms saving, 0.011% of a tic.** The split would buy a
  cache, an invalidation rule and two call sites for three microseconds.
  (Guard against measuring a short-circuit: projecting the view origin onto
  its own screen reports "behind" every time and skips the work. Project an
  off-origin point and check the in-front count.)
- **Never derive HUD line spacing from constants.** Use the font's own metrics
  (`fnt.GetHeight() * scale`). Hardcoded advances tuned against one font
  overlapped by 40–85 units when the font changed.
- **`csh_classes/replay.txt` must never name a Satan's Recall class.** It reaches
  that mod through `ServiceIterator.Find("SatansRecall")`, which matches on a
  string (`engine/service.zs:106-126`), so arcade compiles and runs with that
  mod absent — verified standalone. It also must not try to BE the replay
  engine: it supplies judgement (a chain tier crossed, a damage burst) as
  interest, and the engine decides framing, shots and timing.
- **Arcade's chain does not advance for forced damage.** `DamageMobj(pm, pm,
  n, 'Massacre', DMG_FORCED)` scores nothing, so `sc.combo` stays 0 and no
  probe can exercise the chain trigger unattended. `csh_replay_debug 1` prints
  what the handler actually reads, which is how a chain that never fired gets
  told apart from one that never climbed.
- **Never take git actions without being asked.** No commits, pushes, or
  suggestions thereof.

---

## Working principles

- **No backwards compatibility of any kind.** No shims, no aliases, no dead
  re-exports, no `// removed` markers. Removing a thing removes every trace.
  Dead code already in the tree gets deleted when touched, not preserved -
  `core_ui_old.txt` went this way.
- **Comments are short, succinct and human.** Explain *why* when the reason is
  non-obvious — a source citation, a trap avoided — and nothing else. Long
  essay comments become stale and turn the next audit into comment cleanup.
  **The current mod violates this and needs a trimming pass.**
- **Broken is broken — fix it regardless of who caused it.** Pre-existing bugs
  in the forked mod are in scope.
- **There is no MVP or temp fix.** Anything touched is finished.
- **Tune in cvars, not in code.** Every tunable number lives in `cvarinfo.txt`,
  so the mod can be changed from ONE file. Hardcoded balance is a defect, and
  so is the same constant written in two places.
- **The config file is not the menu.** This rule used to read "every number a
  player might want different is a cvar with a menu entry", and that wording
  built a menu of **218 sliders** before anyone noticed. Harvesting hardcoded
  numbers was about a single source of truth for the DEVELOPER; it was never
  about handing the player the design document.
  A **player setting** is: whether a feature runs, where it sits on screen,
  how loud it is, and which of a list of rewards they get. Everything else —
  thresholds, factors, windows, decay rates, point values, grade rungs — is a
  **design constant**, stays in `cvarinfo.txt`, and stays out of the menu.
  Arcade's `tools/audit_dials.py` enforces the split both ways: a design
  constant appearing in the menu fails, and a player setting missing from it
  fails. 53 player settings, 177 constants hidden.
- **A setting nobody can find does not exist** — which cuts the other way
  too. A player setting added without a menu entry is invisible; a constant
  added WITH one is noise in front of the thing somebody came for.
- **The user plays this.** Presentation feedback is data, not preference. When
  they say something is unreadable or too noisy, the cause is usually structural
  — the same number stated three times, or randomness that clumps — not a value
  to nudge.

---

## Quick reference — the substrate

| You are about to... | Route through | Located at |
|---|---|---|
| Hook an engine API or event | Read the C++/ZScript first | `Repos/VkDoom`, `Repos/gzdoom-rt` |
| Hook a PB behaviour | Verify the damage type in source | `Repos/Project_Brutality` |
| Hook a GloryKills behaviour | Its damage-type table | `Repos/glorykills/AGENTS.md` |
| React to damage on a monster | `csh_Brain.ModifyDamage` — already attached to every monster and sees every hit | `csh_classes/core.txt` |
| Keep per-monster state | Fields on `csh_Brain`, decayed in `DoEffect` | `csh_classes/core.txt` |
| Score anything | `CSH_ScoreHandler` | `csh_classes/score.txt` |
| Move the chain multiplier | `AdvanceChain()` — the only place it is written | `csh_classes/score.txt` |
| Add a shot state | The registry: name, colour, score, art, sting, scale, tint | `csh_classes/hitlocation.txt` |
| Add a per-monster rule | The species/class profile table | `csh_classes/profiles.txt` |
| Show anything on screen | A `CSH_TimedEffect` pushed via `CSH_UIEffects.PushEffect` | `csh_classes/feedback.txt` |
| Place a popup | `CSH_Feedback.PopupPos()` — rejection-sampled, keeps clear of crosshair and HUD | `csh_classes/feedback.txt` |
| Draw on the HUD | `Label()` with `Adv()` for spacing | `csh_classes/score_hud.zsc` |
| Persist across sessions | A CVARINFO cvar + the `CommitRecord` throttle pattern | `csh_classes/score.txt`, `cvarinfo.txt` |
| Use another mod's class optionally | `FindOptionalInv()` — runtime lookup, never a literal cast | `csh_classes/score.txt` |
| Add art | `tools/make_callouts.py` / `make_icons.py`, then rerun | `tools/` |
| Show a weapon's 3D model | `tools/make_weapon_models.py` - a menu cannot draw one, so it is pre-rendered to angle sheets | `tools/`, `csh_weapon_models.txt` |
| Add a sound | `tools/make_sounds.py` (stdlib synthesis) | `tools/` |
| Add a glyph to the arcade font | `tools/make_font.py`, regenerates `fontdefs.txt` | `tools/` |
| Add a PLAYER setting | `cvarinfo.txt` PLAYER half, `menudef.txt`, and the `PLAYER` set in `audit_dials.py` — same pass | three places, on purpose |
| Add a TUNING number | `cvarinfo.txt` DESIGN CONSTANTS half, `noarchive`, **no menu entry** | then `tools/make_defaults.py` |
| Consolidate the config file ONCE | `tools/split_cvars.py` — a one-shot; it returns on seeing its own banner, so it will NOT absorb a cvar added later | `cvarinfo.txt` |
| Ask what is actually loaded, or whether a number is in effect | `netevent csh_report` | `csh_classes/report.txt` |
| Bind a key | `keyconf.txt` alias → netevent → `NetworkProcess` | `keyconf.txt`, `score.txt` |
| Ship a build | Copy source minus `tools/`, zip, rename `.pk3` | `Addons/GAMEPLAY/` |

If the row you need isn't here, read the source before inventing one.
