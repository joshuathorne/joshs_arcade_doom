# HANDOFF

**START HERE — three handoffs from the same evening, written by agents working
in this tree at once. Read all three; they do not overlap.**

| File | Covers |
|---|---|
| `PDA-HANDOFF-2026-11-15-EVENING.md` | THE MAP (pan, zoom, 3D orbit, layers, the TAB overlay), BESTIARY, the species filter, SKILLS as a guide, the parry picker, rail icons, `csh_unlock_all` — and the three `Service` channels a mod can contribute over |
| `PDA-HANDOFF-2026-11-15-B.md` | ARMORY, the PB skin, the NEW GAME destination, four framework widgets — **and one OPEN BUG: settings is not properly mouse-navigable** |
| `PARRY-GUIDE-HANDOFF-2026-11-15.md` | the first module to actually use `guide.*` — the parry mod's four SKILLS pages — and the three things the framework grew for it: `KEYS` blocks with `PDA_Keycap` (the player's own binds, pad buttons drawn as buttons), `NewSmallFont` for body prose, and a media pane that does not scroll |

`PDA-HANDOFF-2026-11-15.md` is the first session's and still describes each
framework class accurately. Read it third.

---

# 2026-11-15, latest — READ `Addons/CUSTOM/PDA-HANDOFF-2026-11-15.md` FIRST

That file is the whole picture: the framework's architecture, what is converted
and what is not, the continuing plan in order, the gate, the five probes, the
traps that cost time, and the mistakes worth re-checking. The entries below are
the chronological record it was written from.

NEW RECORD was removed from both end-of-map surfaces (the intermission results
page and the in-game results card). A profile that is improving sets one every
run, so it had stopped meaning anything. The in-PLAY moment stays.

---

# 2026-11-15 — the comic words are the real 1966 set, and phrases are gone

`WORDS` in `tools/make_comic.py` is now all **84** of the series' own
fight-card words, up from 31. The three invented ones (BLOPRPH, ZIFF, SLAMMO)
went with the refresh. Spelling follows the cards, so `OW-ETH` and `ZAP-ETH`
carry no exclamation mark.

Two things fell out of doing it at that size:

- **Named fills.** 84 inline RGB triples hide which words share a colour, so
  the 27 colours are a `PALETTE` dict and each word names one. The colour
  follows the SOUND - metal silver and grey, wet blue and aqua, the Z words
  cyan and violet, pain warm - because two consecutive punches should not come
  up the same colour when one clanks and one splooshes.
- **The hyphen survives as an underscore in the slug.** `Z-ZWAP!` and `ZZWAP!`
  are two different cards; dropping the hyphen collapses both onto `zzwap`, one
  PNG overwriting the other and two switch cases pointing at it. `main()` now
  fails on a duplicate slug.

**The phrase layer was REMOVED on request.** Gone with it: `PHRASES` and the
`PhraseLen`/`PhraseArt` switches, `CSH_ScoreHandler.NextPhraseArt` and its
`comicPhrase`/`comicLeft`/`comicTic` per-player state, the `csh_comic_phrases`
/ `csh_comic_phrasechance` / `csh_comic_phrasewindow` cvars, the menu toggle on
the Batman Beatdowns page, and 31 `csh_ph_*.png`. `CSH_Comic.Card` draws one
word uniformly from the 84.

`csh_comic_phrases=true` is still sitting in `Game_Config/project_brutality.ini`
(twice). It is inert - GZDoom keeps an unknown key without binding it - and
`audit_orphan_cvars.py` will only see it once `joshs_arcade_doom.pk3` is
repacked, because the shipped pk3 still declares it.

Gate: `stack_compile.ps1 -Mode src` is **EXIT=1337, 9 script errors, 5
warnings** - the documented baseline exactly, all 9 of them droplets and PB's
own `translation`. `audit_dials` / `audit_art_names` / `audit_dependencies` /
`audit_store` / `audit_grid` green. `audit_statscreen_bounds` fails on
`resultspage.txt has no const DESIGN_H`, which is the in-flight PDA migration
and not this. **Not repacked** - the working tree is mid-migration, so the pk3
is the next session's to write.

---

# 2026-11-15 — the PDA is SKINNABLE, and has a tab contract

`PDA_Skin` is the device's palette as ROLES. Every colour literal that used to
live in the chrome, the rail, the save panel and the cell renderer is gone -
there were 21 of them, which were really a dozen roles wearing 21 hats - and
they now live in exactly ONE file, `pda/zscript/skin.txt`. Nothing else in the
framework or in arcade's tab base names a colour.

A reskin is one override:

```zscript
class MyPage : PDA_Page
{
    override PDA_Skin MakeSkin() { return PDA_Skin.Plain(); }
}
```

Measured: default `accent=aad7f5 select=2e3e4e scan=0.045`, plain
`accent=dcdcdc select=383838 scan=0.000`, from the same drawing code - and it
reaches screens the subclass never mentions, including the framework's own SAVE
and LOAD.

Two rules that are load-bearing:

- **The skin is PASSED, never global.** ZScript has no mutable statics, so
  there is no `PDA_Skin.Current` to set - and that is the better design: the
  page owns one and hands it to each helper, so two pages in one session can
  wear different skins with nothing to put back.
- **A null skin draws NOTHING.** Every helper that takes one returns early
  rather than substituting a default, because a missing skin is a caller bug
  and painting it anyway would hide it.
- A panel (`PDA_SavePanel`, `CSH_ProgressPanel`, `CSH_ArmoryPanel`) has no skin
  of its own; its owner sets `panel.skin` before Draw, the same way it already
  set `entering`/`enterText`. A panel wears whichever device it is inside.
- `PDA_Skin.Plain()` switches `scanAlpha` to 0 and the scanline pass
  early-returns, so a skin can remove a whole effect rather than recolour it.

---

# 2026-11-15 — the PDA is a framework with a tab contract

`PDA_Tab` + `PDA_Page` exist and are measured (`E:/tmp/tab_probe`). A mod adds
a screen by DECLARING a class with a label; there is no register call and no
list to keep in step. The page owns discovery, context, the clock, chrome, the
rail, the footer, input routing and the bridge handshake, and names no consumer
class.

Verified by probe, not by compile: a label is what makes a tab real (bases
without one are skipped), `Contexts()` filters by intermission/level/title,
`TabBase()` scopes a rail so two consumers cannot mix, ordering is stable on a
tie, the rail mirrors the tab list exactly, and `PDA_SharedTab` puts the
framework's SAVE and LOAD on a page that never mentions them - refusable with
`Accepts()`.

## NEXT: convert CSH_ResultsPage onto PDA_Page. DO NOT LOSE THE BESTIARY.

The page is 2,883 lines with the shell interleaved through arcade's five
bodies. The shell is now the framework's, so the conversion DELETES it here
rather than moving it.

**The bestiary is the priority and goes first.** It is the most substantial
working body in the file and it is not self-contained - `DrawKilled` is the
CELL RENDERER that THIS MAP and SKILLS also draw through, and it brings
`DrawCard`, `DrawResists`, `DrawScrollBar`, `CursorBox` and `Caret` with it.
So:

- `CSH_Tab : PDA_Tab` is arcade's shared base and owns the cell renderer, the
  card, the resists, the scrollbar and one `PDA_Grid`. One renderer, three
  callers - which is the whole reason the shared row format exists (UI.md).
- `CSH_TabBestiary : CSH_Tab` first, and verified working before any other tab
  is touched. Its data path is `RosterSource()` -> `CSH_Table.Open('csh_bestiary',
  ...).PackRows()`, which the store probe already covers.
- then THIS MAP, SKILLS, PROGRESS, ARMORY.
- SAVE and LOAD are DELETED here, not converted: `PDA_TabSave`/`PDA_TabLoad`
  already provide them. That is ~150 lines of save wiring that goes.

Per-view cursor/scroll (`gridScrollSaved[]`/`gridCursorSaved[]`) disappears:
each tab owns its own grid, so the arrays that saved and restored one shared
cursor have nothing left to do.

## Then, in this order (all now tab-shaped)

1. Main menu entry - `AddListMenu "MainMenu"` APPENDS (`menudef.cpp:842`), so
   the stock menu is untouched. `CTX_TITLE`/`CTX_LEVEL` already work.
2. Opt-in "replace the engine UI" - a dispatcher on MainMenu reading a cvar,
   `Menu.SetMenu` to hand off to stock when it is off.
3. A SETTINGS tab hosting the REAL MENUDEF rows:
   `MenuDescriptor.GetDescriptor(Name)` -> `OptionMenuDescriptor.mItems`, and
   each item's own virtual `Draw`/`MenuEvent`/`MouseEvent`
   (`menuitembase.zs:21-37`). MENUDEF stays the single source of truth, so the
   66 existing settings appear with no new code per setting. **With real-time
   search** - an item's label comes back from `GetString(0)`, so filtering as
   you type is a substring test over the descriptors.
4. SKILLS -> abilities/tutorial, with a link out to an expanded parry range.
   ARMORY -> weapon showcase, with a link to a firing range. `Built()` false
   until the content exists, so the rail stays honest.

   **WHAT ART PB ACTUALLY HAS - reconnaissance done 2026-11-15, PB_Staging.**
   The suspicion that not every upgrade has a full weapon shot is CORRECT, and
   there is better news than expected alongside it:

   | | |
   |---|---|
   | 3D models in the repo | **52**, and `MODELS/PBVP/Weapons` is a real weapon set (47 files, `.md3` + `.pal.png` skins) |
   | weapon models DEFINED | **22** `Model` blocks across `MODELS/Definitions/MODELDEF.Slot1-9.txt` |
   | distinct weapon classes covered | ~18 - incl. `PB_Deagle`, `PB_SMG`, `PB_Revolver`, `PB_MP40`, `PB_AutoShotgun`, `PB_SSG`, `PB_Shotgun`, `PB_Minigun`, `PB_Carbine`, `PB_Nailgun`, `PB_DTechRifle`, `PB_Axe`, `PB_Chainsaw` |
   | PB weapon classes in total | **34** (18 `: PB_WeaponAmmo`, 15 `: PB_WeaponBase`, 1 `: PB_Weapon`) |
   | classes named `*Upgrade*` | **4** - `PB_MinigunUpgrade`, `PB_FlamethrowerUpgrade`, `DragonBreathUpgrade`, `MinigunUpgraded` |
   | of those, with a model | **2** (`PB_MinigunUpgrade`, `PB_HDMRUpgrade`) |

   So: **roughly half the weapon classes have a model, and upgrades almost
   never do.** Upgrades are not consistently classes either - they are partly
   cvars (`pb_asg_upgrade_name`, `pb_minigun_upgrade_tag`,
   `pb_flamer_upgrade_pickup`, `pb_m2_upgrade_name` ...), so an upgrade has a
   NAME and sometimes a PICKUP but usually no portrait of its own.

   What that means for the showcase, and it is good news:

   - The models are **pickup/world replacements** (named for the sprite frame
     they replace - `8GUNA0.md3`, `DEGTA0.md3`), so they are the weapon as an
     object, which is exactly a showcase image rather than a HUD view.
   - They are `.md3` with their own skins, so drawing one needs a MODEL
     renderer, not a texture - and a Menu cannot render a model. **Check first
     whether `Screen.DrawModel`-equivalent exists for ui scope; if it does
     not, the showcase falls back to the pickup SPRITE,** which every weapon
     has because it has to be collectable.
   - `PDA_SpriteView` already solves the sprite case for free: a weapon class
     has a SpawnState like any actor, so pointing the existing widget at
     `PB_Deagle` animates its pickup exactly as it animates a monster. That is
     the cheap first version of the showcase.
   - For upgrades with no art, the honest display is the upgrade's NAME from
     its cvar over the BASE weapon's model - never a blank cell, and never a
     wrong portrait.

   Not yet checked: whether PB's weapons expose their upgrade state readably
   (a token, a counter or a cvar per weapon), which is what a showcase needs
   to say "you have this one". Also not checked: the HUD/psprite sets, which
   are the other candidate art source.
5. PROGRESS -> a PAGING screen, one page per map of the current mapset, from
   `csh_score_table` filtered by SET plus the map-titles cvars. This is also
   what finally gives `csh_runs` a reader - it is write-only dead data today.
6. Parry: `ParryRange_Picker` onto `PDA_Grid` through a generic data-driven
   framework picker, with parry's existing ListMenu as the runtime fallback so
   bare GZDoom still works. Design is in AUDIT-2026-11-14.md's tail.

---

# 2026-11-15 — the PDA owns the end screen

`PDA_StatusScreen` (in the pda mod) is now the end-of-level screen. The whole
intermission state machine moved there: the `PDA_Bridge` publish at
`initStats`, opening the page, and the three different ways an intermission can
end. `CSH_StatusScreen` is **41 lines** where it was 229 — four overrides
saying which page, which mode, whether to animate, and whether there is
anything to show. MAPINFO still names `CSH_StatusScreen`, so the consumer opts
in; the PDA sets `statscreen_single` for nobody.

`PDA_Input` is the framework's input mailbox now - cursor, nav travel, wheel,
click/move counters, the menu's tick count. It was `CSH_MouseProbe`, which meant
the framework had to name an arcade class to read its own input. What was
genuinely this mod's is the wall clock, and that is all `CSH_Clock` is now
(`csh_classes/mouse.txt`, 33 lines, registered in MAPINFO under its new name).
`PDA_Input` is registered by the framework's own MAPINFO.

`dismiss` and `menuGone` moved from the old probe to `PDA_Bridge`. They were
never input — they are the page and the SCREEN agreeing — and keeping them on
an arcade class meant the framework had to name an arcade class to end its own
intermission.

**The trap this cost a crash on:** `Menu.Init` is not virtual (`menu.zs:152`);
`GenericMenu` exists only to introduce a virtual one (`menu.zs:376`). Opening
the page through a `class<Menu>` ran the base `Init`, so the page was never
initialised and every intermission aborted with "tried to write to address
zero". The virtual is `class<GenericMenu>` for that reason — do not widen it.

Verified by driving a real intermission with no keypress (`E:/tmp/screen_probe`
+ `screen_run_mode.ps1`): all four `csh_tally_page` modes reach the next map,
and the bridge's `valid`/`skip`/`revealDone`/`menuGone` all fire. `dismiss` is
still only set by a real press, which the harness cannot inject.

`tools/audit_dependencies.py` now knows the pda mod is a declared PREREQUISITE
rather than a foreign mod, reading its class list from `../pda/zscript` so a
typo in a base class still fails.

---

# 2026-11-14 — the PDA is its own mod

> **An audit brief for this session's work is at**
> `Addons/CUSTOM/AUDIT-BRIEF-2026-11-14.md`. It carries the claims with the
> evidence for each, what is explicitly unverified, the places to look first,
> and the mistakes I made so the repairs can be checked rather than trusted.
>
> **That brief has since been audited, and the answer is at
> `Addons/CUSTOM/AUDIT-2026-11-14.md`.** All its findings are fixed and both
> pk3s repacked. Three things from it are worth knowing before you touch
> anything here:
>
> - **`nosave` does NOT mean unarchived.** It keeps a cvar out of savegames
>   and off the wire; the cvar is still written to the ini. Only `noarchive`
>   stops that. `tools/audit_dials.py` had this wrong and so believed none of
>   this mod's 18 persistent cvars persisted.
> - **The PLAYER half must stay `server`.** All 66 menu settings are read from
>   play scope — `csh_headshot_enabled` inside `csh_Brain.ModifyDamage`, which
>   writes `newdamage`. Per-client values would desync co-op. An audit finding
>   that said otherwise was retracted; do not re-raise it without reading that
>   section.
> - **`csh_skills` is versioned now.** `CSH_ShotStates.SKILLS_FORMAT` leads the
>   string. Bump it if you reorder `TierAt`, or every stored lifetime count
>   lands on the wrong technique.

`Addons/CUSTOM/pda` -> `Addons/GAMEPLAY/pda.pk3`, 22 KB. **It must load BEFORE
joshs_arcade_doom.pk3.** The player's ZDL config has been updated (pda is
file27, arcade file28); a backup of the original is at
`E:/tmp/Project Brutality.zdl.backup`.

What moved, as a FILE MOVE: PDA_Grid, PDA_Tabs, PDA_Chrome, PDA_Text,
PDA_Bridge, PDA_SavePanel, and CSH_TextDraw -> PDA_TextDraw (the drawing
primitive had to travel or the framework would depend on the mod). Arcade's 11
call sites were renamed. pda.pk3 carries its own mapinfo registering
PDA_Bridge.

## Two load-order facts, both measured

- A COPY is fatal: a second archive declaring PDA_Grid fails with
  **"Class name PDA_Grid already exists"**.
- ORDER matters: a consumer loaded first fails with **"Unable to resolve
  PDA_Grid as a type"** / **"unknown base class"**, which says nothing about
  load order. This bit the player's real launcher immediately.

## Every harness had to be taught the prerequisite

`shot.ps1`, `bank_run.ps1`, `stack_files.ps1`, `tools/port_matrix.ps1` (which
gained a `-Before` parameter and reported **0 of 9 ports** until it had one),
plus ~20 older scratch scripts in `E:/tmp`.

**A bulk edit to do that went wrong twice**, both times because the Bash tool
collapses backslashes in heredocs, so `[\/]` became `[/]` and every Windows
path missed. It rewrote two `param()` defaults to point at the framework
instead of the mod, and duplicated whole lines. `one_port.ps1` and
`ver_check.ps1` were deleted (mangled, and superseded by `port_matrix.ps1`);
`psp_ab.ps1` and `bank_run.ps1` were repaired.

**Write regex-heavy scripts with the Write tool, never a heredoc.** The
checker that found all this is
`<scratchpad>/audit_harness.py` - it reports 0 now.

## A probe lesson worth keeping

The bank probe reported `map 33 kills | lifetime 31` and nothing was wrong:
the per-map tally is LIVE, the lifetime tables only catch up when
SaveProgress runs on its clock, and the monsters go on killing each other
during the six seconds the probe waits before reporting. It now calls
`h.SaveProgress()` immediately before comparing, which also made the test
stronger - the kill count now varies run to run (20, 40, 36) instead of always
being exactly the 20 the probe performed, and the invariant holds anyway.

# 2026-11-14 — every table is on CSH_Table

`csh_last_tally` was the last unbounded string this mod wrote: one row per
species killed on the map, with nothing stopping it. Now a CSH_Table with the
SAME COLUMNS as the lifetime bestiary, sorted by count and capped at 200 rows.

A single map cannot field more distinct species than the loaded roster holds
(312 in this stack), so the cap never fires in practice - it exists because
"no cap at all" is how a config quietly becomes a problem on a stack nobody
tested with.

The shared columns are the point: THIS MAP and BESTIARY now differ by which
cvar is opened and nothing else. `RosterSource` is three lines.

Verified: the results grid renders 40 species with counts, scrollbar and
profile card from the migrated table, and the bank probe still MATCHes.

## What is still on an ad-hoc format, and why that is fine

- **`csh_skills`** - positional, one count per `CSH_ShotStates.TierAt` index.
  A fixed-length vector keyed by an index code already owns. A table would
  store the technique NAME a second time; the names, art and colours are
  already canonical in the tier table.
- **`csh_last_sources` / `_zones` / `_elements`** - small, transient, already
  bounded (sources clamps to 12 rows, the other two are fixed-size).

**`csh_last_summary` IS a real candidate** and was left alone deliberately: it
is one record of 28 POSITIONAL fields, and the readers are littered with
`sum.Size() >= 23 && sum[21].ToInt()`. Named columns would make that safe and
legible. It touches many call sites, so it is its own job, not a loose end.

# 2026-11-14 — three tables migrated, run history added

## On CSH_Table now

`csh_armory`, `csh_bestiary`, `csh_score_table`. Every hand-rolled
find-merge-pack in this mod is gone, and with it both bug classes that came
out of them. `MergeBestiary` went from ~70 lines plus three helpers
(`ParseBestiary`, `PackBestiary`, `RowCount`) to about ten; `records.txt` lost
`FieldFor`, `EvictToFit`, `TableLength` and `CHAR_CEILING`.

Caps are in ROWS now, with real numbers behind them: bestiary 400 (the loaded
stack is 312 identities), records `csh_records_max` 200, armory 200.

**`csh_skills` stays positional on purpose.** It is one count per shot state
indexed by `CSH_ShotStates.TierAt` - a fixed-length vector keyed by an index
code already owns, not a table. A row format would store the technique NAME a
second time, and the names/art/colours are already canonical in the tier
table. Convert it only if a technique ever needs a second number.

## The runs table - per-map history

`csh_runs`, columns `MAP;TITLE;SCORE;RANK;KILLS;TIME;SET;WHEN`, newest first,
capped by `csh_runs_max` (500 ~ 30 KB). Written by `MergeRun` at map end only,
guarded by `runWritten` because WorldUnloaded AND OnUnregister can both fire
for one map.

This is the thing the totals cannot do: every other table folds each result
into a number that forgets. Nothing reads it yet - that is the next screen.

**A wall clock had to be bridged.** `SystemTime.Now()` is
`native static ui int` (base.zs:778), and the writer is play scope - so a run
could be ordered but never dated. `CSH_Clock.UiTick` republishes the
epoch into `csh_clock` once a second; `MergeRun` reads it. Zero means undated,
which is honest, rather than a wrong date.

Verified live: `MAP01;Entryway;19136;SS;20;28;;1794713096`.

## Task 4 is BLOCKED on a packaging decision, not on code

Porting `ParryRange_Picker` onto `PDA_Grid` would make the parry mod depend on
the arcade mod. Its README is explicit that it does not: *"Loads on bare
GZDoom"*, *"Arcade Doom scores all of this if it is loaded. Without it,
counters still work."*

A copy is not an option - MEASURED, not assumed: loading a scratch pk3
declaring `PDA_Grid` beside the arcade pk3 fails with
**"Class name PDA_Grid already exists"**.

So the choice is:

1. **A shared `pda_framework.pk3`** both mods require. The thing UI.md always
   said had to happen, and the only option that actually ends duplication.
   Costs: one more pk3 in the load order, and parry stops being
   single-file standalone.
2. **A renamed copy** (`ParryPDA_Grid`). Avoids the collision, preserves
   standalone, and is exactly the duplication the framework exists to prevent -
   now with a canonical version AND a stale copy.
3. **Leave the picker alone** until the framework moves.

**Recommendation revised to 3 - leave it - after measuring the load-order
cost.** A consumer loaded BEFORE the archive defining its base class fails with
"Class FW_User has unknown base class FW_Base", which says nothing about load
order. So option 1 is not "one more pk3": it is a third file, hard-required by
both mods, that must load FIRST, failing obscurely when it does not.

Against that, the framework is already proven against four consumers inside the
arcade mod, the parry picker works, and the drift is cosmetic (132 vs 142 cell
units). Do the move when something ELSE needs the framework too, so the
packaging cost buys more than one port. Option 2 stays off the table for good.

## Probe lessons from this round

- The bank probe reported MISMATCH on the migrated bestiary: it counted the
  new format's HEADER as a data row (six fields passes a ">= 3 fields" test).
  The sum was right because the KILLS cell held the word KILLS, whose ToInt is
  0 - exactly the kind of half-wrong a probe exists to catch. Any new reader
  must skip BOTH the version and the header.
- The run row lands at WorldUnloaded, AFTER the probe's own report, so it can
  only be seen once the next map loads. The probe's MAP01 report used to print
  the word the RUNNER stops on, so the process was killed before MAP02 existed.

# 2026-11-14 — CSH_Table is in, ARMORY runs on it

## The data layer exists

`csh_classes/store.txt`. Read its header before adding a table; it carries
every measurement and every citation.

One table is one `nosave` cvar, self-describing:

```
1|SPRITE;NAME;KILLS|TROOA1;IMP;412|SPOSA1;ZOMBIEMAN;88
^ ^header           ^rows
version
```

`Open(cvar, columns)` parses; `ColOf` resolves a column name to an index ONCE;
`Find` / `FindOrAdd` / `Bump` / `SortByInt` / `Trim` / `Save`. The three data
bugs this session all came from three hand-written copies of that, so there is
now one copy.

Four decisions worth not re-litigating:

- **Columns resolve by NAME**, and a canonical column the stored data lacks is
  appended empty on open. That IS the migration story - adding or reordering a
  column costs nothing and there is no migration code.
- **The version is branched on**: an unrecognised one is treated as an empty
  table, never parsed as if it were this format. Proven on the armory, whose
  old hand-packed string was discarded rather than misread.
- **Arity check on read**: a row whose field count differs from the header is
  DROPPED, not padded. A stray delimiter shifts every later field, and padding
  would hand back one column's value for another's.
- **`Sanitize` strips only `|`, `;` and newlines.** `:` and `=` are legal
  inside a field - the old scattered strippers removed them for no reason.

## There is deliberately no Flush()

It had one, calling `CVar.SaveConfig()` - measured at 3 ms even on a 1.4 MB
config - so tables reached disk at map end instead of only on a clean exit.

**That native is GZDoom 4.14.0+.** `tools/port_matrix.ps1` caught it the first
time it ran after store.txt was added: 4.12.2, 4.13.1 AND VKDoom all failed
with "Unknown function SaveConfig", silently taking the floor from 4.12 to
4.14. There is no conditional compilation in ZScript, so calling it at all is
the whole cost.

Kept at 4.12 on purpose. The symptom that motivated flushing - an empty
lifetime bestiary - turned out to be a STALE SHIPPED PK3 that did not contain
`csh_bestiary` at all, so the case for it was never as strong as it looked.
If the floor ever rises to 4.14 the flush is four lines, at map end only.

## ARMORY is migrated, as the proof

`MergeArmory` went from ~60 lines of find-merge-pack, with its own copy of the
Split bug, to six. `CSH_ArmoryPanel.Build` reads through the same table, so
reader and writer cannot drift.

Verified end to end, not just compiled:

- the bank probe still banks deltas across several SaveProgress passes -
  `1|NAME;KILLS|NONE;20` after 20 kills, and the bestiary invariant still
  MATCHes
- the ARMORY tab renders identically from the new format in a capture

## Still on the old parsers

`csh_bestiary`, `csh_score_table`, `csh_skills`, and the five `csh_last_*`.
Migrate them one at a time, compiling and capturing each - that is how this
one went and it caught the version-branch behaviour on the way.

`csh_skills` is the odd one: it is POSITIONAL (one count per tier index), not
row-shaped. It is honestly fine as it is, and forcing it into a table would be
ceremony. Leave it unless it grows a second field.

# 2026-11-14 — the version floor and the data review

## The mod did not run on the versions its README promised

`README.md` has always said **"Needs GZDoom 4.12 or newer"**. It did not. A
`WorldHitscanFired` override in `csh_classes/commit.txt` required **4.14.0**,
and 4.12 / 4.13 failed to load with *"Attempt to override non-existent virtual
function"* - a message that neither names the mod's requirement nor tells the
player to upgrade. This was a regression against a documented promise, not a
decision.

That override incremented **one debug counter** behind `csh_commit_debug`,
printing one number in one `Console.Printf`. It is gone. Hitscans are no longer
observed at all; projectiles still come from `WorldThingSpawned` and melee from
`WorldThingDamaged`, both old API.

**Measured floor now: GZDoom 4.12.2.** 7 of 9 installed ports load, VKDoom
included. 4.11.3 and 4.10.0 refuse on the version directive, which is correct -
`VisualThinker` is 4.12+ and the comic word system is built on it. Going below
4.12 would cost that feature, and ZScript has no conditional compilation, so
the choice is binary.

**`tools/port_matrix.ps1`** compiles the mod against every installed port and
reports this. Run it after touching anything that overrides an engine virtual,
derives from an engine class, or calls a recent native - a declared version and
a required version are different numbers and nothing else checks they agree.
It takes `-Target` so it can check the shipped pk3 as well as the tree.

Harness note: a version-directive refusal reaches **neither** redirected
stream - the engine writes it to its own console window - so a FAIL with no
reason is almost always that. Two earlier versions of this check reported
refusing ports as OK for exactly that reason.

## The expert review: the P0 is FIXED

`server` string cvars are **broadcast in full on every write**.
`FBaseCVar::SetGenericRep` routes any `CVAR_SERVERINFO` change through
`D_SendServerInfoChange` (`c_cvars.cpp:291`, `d_netinfo.cpp:654`), which does
`Net_WriteString(value.String)` into the shared net/demo command stream. The
packet buffer is `MAX_MSGLEN = 14000` (`i_net.h:23`) and overflowing it is
`I_FatalError("Netbuffer overflow!")` (`i_net.cpp:231`).

**`csh_last_tally`, `csh_last_summary`, `csh_last_sources`, `csh_last_zones`
and `csh_last_elements` are declared `server`**, rewritten every ~20 s by
`SaveProgress`, and `csh_last_tally` is uncapped by its own comment. In a
netgame that is a crash; in co-op a non-host client also hits the "Only setting
controllers can change server CVAR" branch, so the write is dropped and the
console spammed every 20 seconds.

**Fixed.** All five are `nosave` now, which sets CVAR_CONFIG_ONLY and strips
CVAR_SERVERINFO (`d_main.cpp:1698-1702`), so nothing is transmitted and nothing
is serialised into a savegame - also correct, since loading a save should not
restore the last map's tally. Nothing about these was ever server state: they
are a play-to-UI channel read by a menu that cannot reach play scope.

**A sixth was found by the audit, not by me**: `csh_selftest`, a `server int`
that MaybeRun DISARMS by writing 0 from play scope (`selftest.txt:33`). In
co-op a non-host client's write is refused, so mode 1 would stay armed and the
self-test would run on every map load forever. Also `nosave` now.

**`tools/audit_store.py`** holds the line: every cvar this mod writes at
runtime must be `nosave`. 275 declared, 15 written, 0 wrong. Run it whenever a
table is added - the failure mode is a crash in somebody else's netgame, so it
is worth over-reporting, and it does (a FindCVar within 25 lines of any Set* is
treated as a write).

Verified after the change, because a scope change that silently stopped the
writes would look exactly like success at compile time:

- the play-scope writes still land - `csh_last_tally` 477 chars,
  `csh_last_summary` 76, `csh_last_sources` 7 on a real 20-kill map
- bare-identifier READS still compile and work; `nosave` binds the same way
  `server` did, which `csh_bestiary` already demonstrated
- the whole results page still renders in a capture, mapset context included

## What the config can actually take

Measured, because every persistence decision rests on it and nobody had:

| | |
|---|---|
| File I/O in ZScript | none - no FileReader/Writer/socket/stream anywhere in the engine pk3 |
| One archived cvar | **>= 1,400,000 chars**, exact round trip, on UZDoom 5.0.3 / 4.14.3 and GZDoom 4.14.2 |
| `CVar.SaveConfig()` | script-callable (`base.zs:720`), **3 ms** at 1.4 MB |
| Startup cost of a 1.4 MB ini | none measurable (902-942 ms either way) |
| 10,000-row table (399 KB) | build 4 ms, split 0 ms, all 60,000 fields 1 ms, 100 linear finds 0 ms |
| Current real usage | 7 KB in a 243 KB config |

So capacity is not a constraint and the existing caps (20,000 / 8,000 / 4,000
chars) are guesses about two orders of magnitude too small. **But that ceiling
only holds for `nosave`** - the same payload on a `server` cvar is the P0 above.

Two further engine facts worth keeping:

- **The config write is NOT atomic.** `FConfigFile::WriteConfigFile`
  (`configfile.cpp:781`) opens the real path and truncates in place - no temp
  file, no rename. A crash mid-write costs the player their whole config, not
  just this mod's data. Flush at quiet moments, never on a per-kill path.
- `SaveConfig` rewrites the ENTIRE file and walks every cvar in the game
  (`m_misc.cpp:267`), so cost is O(whole config), not O(changed data). Only
  flush when something is actually dirty, and check the return - failure is
  currently silent.

## The data layer, designed but NOT built

One `CSH_Store` owning every data cvar; one self-describing table per cvar
(`version | column header | rows`) with columns resolved by name; `Find`,
`Bump`, `SortBy`, `Trim`, `Flush`. The point is not capacity, it is that ten
bespoke parsers across five files produced all three of this session's bugs.
Review notes to honour when building it: resolve column names to indices ONCE
per open; make the version an actual branch or drop it; cap in ROWS not chars;
and add an audit asserting no data cvar is ever `server`.

# 2026-11-14, later still — seven of eight destinations

The PDA now has **seven working destinations** out of eight: THIS MAP,
PROGRESS, BESTIARY, ARMORY, SKILLS, SAVE, LOAD. Only LORE is a placeholder. The rail is `THIS MAP, PROGRESS, BESTIARY, ARMORY,
SKILLS, LORE, SAVE, LOAD` — reference destinations first, housekeeping last.
TUTORIAL is gone; ARMORY and SKILLS are new placeholders.

Gate green: compile 57 standalone, `stack_compile -Mode src` EXIT=1337 with the
baseline 9 errors and 5 warnings, and all four audits pass.

## What got built

- **`PDA_SavePanel`** (`csh_classes/ui/savepanel.txt`) — the PDA's own save and
  load screen on `SavegameManager`. Slot list left, thumbnail + engine comment
  right. Read UI.md's save section before touching it; the flag table there is
  the contract and every row of it is a way to lose a player's data.
- **`PDA_Grid.CreateList`** — a list is the grid with `colsMax=1, stretch`.
- **`PDA_Chrome.Panel`** — a sunken well. The first two panels were a bare dim
  of near-black and were INVISIBLE over this mod's backdrop.
- **BESTIARY has its own heading and figure column** — the defect the last
  capture found. Headline is KILLS summed from the roster, not the lifetime
  score: the score already headlines THIS MAP, and a lifetime counter reads 0
  on a profile that has never banked a run.

## Two structural fixes, both found by looking rather than by reasoning

- **The shell now owns the tail.** The `Built()` gate returned straight out of
  the draw, so the placeholder tabs had no CONTINUE panel, no seeker lines and
  no way to click out. `DrawBody` is split out; the transition, the continue
  panel and `pageSpan` live outside it.
- **`DrainInput()` runs last, every frame.** The probe's counters are running
  totals drained by subtraction. A tab that reads none of them hands the next
  one the whole backlog. Backstop, not the drain — the real readers still act.

## The engine refuses to save between maps

`gamestate == GS_LEVEL` or `G_SaveGame` writes nothing and prints
`TXT_NOTINLEVEL` (`g_game.cpp:2203`). The PDA opens at the intermission, so the
SAVE tab CANNOT WRITE THERE and says so on screen. Everything else about the
tab works. It starts working the day the PDA opens in-game, with no change.
**Do not "fix" this by calling DoSave anyway** - it is silent, not an error.

## The harness was lying, and now is not

`shot.ps1` gained `+set vid_activeinbackground 1` and
`+set i_pauseinbackground 0`. Without them an unfocused engine stops ticking
and rendering, and `PrintWindow` keeps handing back the SAME composited frame:
two frames four seconds apart came back pixel-identical, mouse highlight
included, and a tab-walk that was working looked like a hook that never fired.
A sandboxed session can never win the foreground, so this is permanent.

Also: **`frames: N` from `shot.ps1` is not the frame index.** Early polls
before the window exists write nothing, so the files are `f21..f79` while the
count says 59. That is not a crash.

And the old trap again, with its real mechanism: `E:/tmp/inspect.py` shadows
the stdlib for any script **stored in `E:/tmp`**, whatever the working
directory is - it is the SCRIPT'S directory that goes on `sys.path`. Analysis
scripts live in the scratchpad now.

## Measured, not assumed

- The save thumbnails render black because the **savepics are black**:
  `auto00.zds` mean luminance 2.7 of 255, `thvsavetest.zds` 42.2 with a max of
  244. Read straight out of the `.zds` (they are zips, `savepic.png` inside).
  Not a panel bug.
- Font Awesome 6 **Free** has no gun. `f507` is Pro, and in the free OTF it
  renders as an unrelated person-and-tag glyph. ARMORY is `person-rifle`
  (`e54e`), the only armed figure in the free set; SKILLS is `hand-fist`
  (`f6de`), because `ranking-star` reads as PROGRESS. Both picked by
  rasterising candidates and LOOKING, which is the only way - a render test
  cannot tell a real glyph from `.notdef`.

## PROGRESS is built

`CSH_ProgressPanel` (`csh_classes/progress.txt`). Every map in the current
mapset with a record, best score and grade, sorted by map name. Heading is the
set total over `n / m MAPS` with BEST and AVG grades.

CSH_ prefixed, not PDA_: the widgets are framework, the data is this mod's.

**Where this data lives is the thing to understand before touching it.**
`csh_score_table` is `nosave`, which in the CVARINFO parser sets
CVAR_CONFIG_ONLY and strips CVAR_SERVERINFO (`d_main.cpp:1677-1702`), and a
savegame serialises exactly the CVAR_SERVERINFO set (`g_game.cpp:2144`). So the
board is NOT in savegames and loading one does not rewind it - which is the
point: records are facts about the player, not about a playthrough. The full
consequence list (it is global, it reaches disk on clean exit, it is capped at
`csh_records_max` and evicts lowest-score-first) is in the file's header.

A per-playthrough campaign tracker would be a different feature with different
storage - a serialised Thinker, not a cvar.

## ARMORY and SKILLS are built, on new lifetime banking

They were not drawing jobs: nothing banked per-weapon or per-technique totals.
Two new `nosave` cvars and two merges in `SaveProgress` fixed that for both.

- **`csh_skills`** - one count per shot state, in `CSH_ShotStates.TierAt`
  order, joined by ":". Positional rather than named because the tier table is
  already the canonical list of techniques (a name, a value and a piece of
  callout art each) and a name would be a second copy of it. Counted in
  `AwardShot`, which is the ONE place a shot's states are resolved - counting
  at the callout would miss everything the throttle silenced. `CSH_GLORYKILL`
  comes in by its own door in `GloryKill()`, because nothing ever ORs it into
  `shotFlags` (`hitlocation.txt:430-435`).
- **`csh_armory`** - lifetime kills per damage source, in the SHARED row format
  with an empty sprite field (`;NAME;count`).

**SKILLS draws through `DrawKilled`**, the roster's own cell renderer, because
its rows ARE the shared row format and the callout art is already one icon per
technique. That is the row format earning its keep - one string is the whole
difference between the tabs (`RosterSource`).

**ARMORY is a list with a share bar**, not a grid: a weapon has no art, and
resolving a class to a sprite is impossible from ui scope at the intermission.
It would have to be captured at the kill like the monster tally does.

## The duplicate-species bug, found and fixed

**This is the thing the whole project started with**: "the same sprite will be
listed for multiple monster groups". The cause is one line.

**`FString::Split` PUSHES. It does not clear** (`zstring.cpp:1265-1291`). A
search loop that reuses one array therefore keeps growing it, so after the
first row `old[1]` is that row's name for the rest of the loop - and the test
can only ever match `rows[0]`. Every other species failed to find its own entry
and had a DUPLICATE pushed beside it.

Measured: with the fix removed as a control, 8 species became **15 lifetime
rows**. With it, 8 and 8.

Note the failure mode: it does NOT inflate the totals, it FRAGMENTS them. A
species with 11 kills shows up as 4 + 4 + 3 in three separate cells, each with
its own sprite. That is exactly what was reported.

Both sites in this mod had it - `MergeBestiary` (pre-existing) and
`MergeArmory` (mine, written to the same pattern). A sweep of every `Split`
called inside a loop over an array declared outside it found those two and
nothing else; the detector is worth re-running after any new table parser.

## A second defect in the same function

**`MergeBestiary` was also double-counting.** `SaveProgress` runs on a clock - every
`csh_record_autosave` seconds, not once at the end - and the merge was adding
the map's RUNNING TOTAL on every pass. A five-minute map merged fifteen times,
so ten kills could bank as a hundred, and the lifetime roster drifted further
from the truth the longer a map ran. Every other lifetime figure in
`SaveProgress` was already banked against exactly this; the roster was the one
that was not. Fixed with `bankedTallyCount` / `bankedTallyTook`, and the two
new tables bank the same way.

**Existing `csh_bestiary` values in anyone's config are inflated** and there is
no way to tell by how much. It corrects itself only by being cleared.

## The banking IS verified, by playing

`E:/tmp/bank_probe` + `E:/tmp/bank_run.ps1`. It plays MAP01 for real, pins
`csh_record_autosave` to its 5-second floor, and does 20 kills over 20 seconds
so they STRADDLE four or five merge passes - a single-pass run would have
passed before any of these fixes.

**The invariant it checks**: the lifetime tables start empty, so afterwards
they must hold exactly what the per-map tally holds, same totals and same
number of species. Raw sums are NOT comparable between runs - how many
monsters kill each other varies - which is why the test is map-vs-lifetime
within one run.

Result: MATCH on five consecutive runs, across species counts of 8, 9 and 10.
Control with the fix removed: MISMATCH. The test can fail.

Two traps it cost real time to find, both worth knowing before writing another
probe like it:

- **A player death RESTARTS the level**, so the probe began again from tic 1
  and never reached its report. `CF_GODMODE | CF_NOTARGET`.
- **PB class names resolve through a SPAWNER on a later tic.** Spawning
  `DoomImp` and damaging it the same tic kills the spawner, which has no
  health and counts as nothing: the per-map tables came back empty with no
  error anywhere. Spawn one, kill a different one.

## Still not built

LORE. It is the only destination left, and the only one with no data source at
all - PB ships no published lore, which is where this started.

## Not verified

- **The set KEY is now measured; the PROGRESS board on top of it is not.**
  `csh_setkey` / `csh_mapcount` are ours as of 2026-11-15 (`CSH_MapIdent`) and
  a live probe reads them back through `FindCVar`: DOOM2 32 maps / 88C2,
  Equinox 32 / 24D2, Ancient Aliens 32 / 426E, Arrival 32 / A5AE - distinct
  keys, correct counts. What is still unseen is the PROGRESS board rendering
  with a real set key behind it; the filter itself was proven separately, a row
  tagged to set AAAA with a 9,999,999 OMEGA score being correctly absent.
  **A probe must never DECLARE those two cvars now that this mod does**: two
  archives declaring one cvar is fatal (`d_main.cpp:1639`).
- **The map title card has never been drawn on screen.** `CSH_TitleCard`
  compiles, is registered, and the title it would draw is verified correct in
  three mapsets - but the card itself, its position, size, fade and font
  metrics, has only been reasoned about.
- **Nothing in the save screen has been exercised by a real keypress.** The
  list, the thumbnails, the comment, the flags and both notices are confirmed
  in a capture. Loading a save, naming a save, the delete confirmation and the
  TextEnterMenu round-trip are NOT - the harness cannot inject keys.
  That is the next thing a human should sit down and do.
- `bOldVersion` / `bMissingWads` colouring has never been seen, because no such
  save exists on this machine.

# Session handoff — 2026-11-07, extended through 2026-11-14

Read `CLAUDE.md` first (ways of working), then `AGENTS.md` (per-mod state).
This file is **session state only**: what shipped today, what is broken, and the
exact next diagnostic for each open problem. Delete entries as they are closed.

---

# 2026-11-14, earlier today — the PDA framework

This session turned the results page into a **PDA**: a tabbed, mouse-driven
console that owns the whole screen. The framework is real and shared; five of
its seven destinations are not built yet.

Gate green throughout: compile 57 standalone AND on the PB stack,
`audit_grid`, `audit_statscreen_bounds`, `audit_dials`, `audit_dependencies`
all pass. **Read `UI.md` before touching any of this** — it is the contract,
not a description.

## The architecture, and the one rule

`UI.md`: **every navigable screen is a `GenericMenu`.** Not a `StatusScreen`,
not a `ListMenu`, not a HUD overlay. That is not style — it is the only
surface that can take a mouse at the intermission AND exist in-game, and the
file carries the engine citations for why.

What exists now, all `PDA_`-prefixed and framework-level:

| Class | File | Owns |
|---|---|---|
| `PDA_Grid` | `csh_classes/ui/grid.txt` | layout, cursor, scroll, hit-test |
| `PDA_Tabs` | `csh_classes/ui/tabs.txt` | the vertical rail |
| `PDA_Chrome` | `csh_classes/ui/chrome.txt` | scanlines, chassis, UAC header, flares, transition |
| `PDA_Text` | `csh_classes/ui/text.txt` | outlined text + ring maths |
| `PDA_Bridge` | `csh_classes/ui/bridge.txt` | the engine figures a menu cannot reach |

And the two halves of the page:

- **`CSH_ResultsPage : GenericMenu`** (`csh_classes/resultspage.txt`) — the
  clock, all drawing, all input.
- **`CSH_StatusScreen`** (`csh_classes/statscreen.txt`) — ~200 lines. Only what
  a StatusScreen can do: publish `wbs`/`Plrs`, own `acceleratestage`, run the
  three `csh_tally_page` mode exits.

They agree about exactly two booleans on the bridge: `skip` and `revealDone`.

## Things that will bite, all measured

- **`wbs` and `Plrs[]` are instance fields on `StatusScreen`**
  (`statscreen.zs:87-88`). No mutable statics in ZScript, so a menu can NEVER
  read them. That is what `PDA_Bridge` is for, and why the split exists at all.
- **An open menu holds `paused`**, so the screen job's ticker stops
  (`screenjob.zs:478`). The page therefore carries its OWN clock in
  `Menu.Ticker()`. `EffTic` is gone — do not reintroduce it.
- **`EventHandler.Find` ≠ `StaticEventHandler.Find`** (`events.cpp:1638` vs
  `:1649`). A static handler is invisible to the first. Compiles clean, feature
  silently never happens.
- **Do not turn on GUI capture to get a mouse.** Every left-click then opens
  the main menu (`menu.cpp:784`) and NOTHING in script can stop it -
  `m_use_mouse` is refused by the VM, `M_EnableMenu` has no binding. Being a
  menu is the only way past it. Full autopsy at the top of `mouse.txt`.
- **`out` is a reserved identifier**; ZScript has **no bool constants**;
  `GetClassName()` returns a Name so a ternary against a string literal fails.

## Scale and responsiveness

`u = min(H / DESIGN_H, W / DESIGN_W)` — **fit-scale, not height-scale.** It was
height-only, which is exactly backwards in portrait: a 1080x1920 phone gave
`u = 1.78`, drawing everything 1.78x LARGER on a screen narrower than 1080p.

`audit_statscreen_bounds.py` now runs **12 resolutions** including portrait and
ultrawide, and has two checks beyond overflow:

- `figure_column` — does the LABEL+VALUE column still fit its widest row?
  Portrait did not overflow, it COLLAPSED, and the old audit passed it.
- `tab_rail` — is there content width left beside the rail?

Measured before/after on 1080x1920: needed 653px with 398 available; now needs
207 with 461.

## The look

Settles, per the decision: motion on ARRIVAL and on CHANGE, stillness at rest.

- Scanlines (8 design units), chassis rules, corner brackets, **UAC header**.
- The **rail is flush left and OUTSIDE the chrome** — it is the device's edge,
  the glass starts where it ends.
- **Flares** on selection change and tab switch. The loud half, because a flash
  that means something beats one that means the page exists.
- **Transition**: content flashes away, two seeker lines hunt across and down
  and cross at a bright node, content flashes back. 20 tics. Folded into
  `LabelAlpha`, so **no call site knows a transition exists** — a new tab gets
  it free.
- The chassis uses `RevealAlpha` (no transition dip) so the rail and header
  hold steady. A PDA whose casing blinks on every tab change is rebooting.
- `csh_pda_chrome` toggles it; `csh_tally_animate` off skips the sweep but
  keeps the look.

## Safety rules the page now follows

- **Clicking continues ONLY on the CONTINUE panel.** It used to continue on any
  click off the grid, which made the whole page a minefield.
- **Esc BACKS UP** to the map view; only from the map view does it continue. So
  there is never a state with no way out.

## NOT BUILT — five of seven destinations

The rail shows `THIS MAP, PROGRESS, BESTIARY, SAVE, LOAD, LORE, TUTORIAL`.
Only **THIS MAP** and **BESTIARY** are real. The rest draw an honest
"NO DATA - THIS PANEL IS NOT BUILT YET" panel via `DrawComingSoon`, gated by
`Built(view)`.

That gate sits **above the heading** deliberately. Below it, the map name,
score and grade drew on every tab - TUTORIAL showed this map's result with a
"not built" panel under it, which is a worse lie than an empty screen.

**PROGRESS is the cheapest to make real**: `csh_score_table` already holds
per-map outcomes keyed by mapset.

## Save/load is OURS to build

`SavegameManager` is a fully exposed native `ui` struct
(`loadsavemenu.zs:46-70`): `ReadSaveStrings`, `SavegameCount`, `GetSavegame`,
`LoadSavegame`, `DoSave`, `RemoveSaveSlot`, `DrawSavePic(x,y,w,h)`,
`ExtractSaveData`, `SaveCommentString`. The stock menu has NO privileged
access. `TextEnterMenu.OpenTextEnter(...)` gives the name field.

Honour these or you lose player data: `bMissingWads`, `bOldVersion`,
`bNoDelete`, netgame blocking, and a delete confirmation.

## Settings search — researched, feasible, one wrinkle

- `MenuDescriptor.GetDescriptor(Name)` fetches any options page (`menu.zs:377`).
- `OptionMenuDescriptor.mItems` is a readable native array (`optionmenu.zs:49`);
  each item's `mLabel` is public.
- **Wrinkle:** `mAction` — the cvar/submenu target — is `protected native Name`
  (`menuitembase.zs:10`), so external code cannot read it. Discovery has to
  come from parsing MENUDEF lumps with `Wads` (every loaded mod's, PB's
  included); `GetDescriptor`/`mItems` then gives live labels and values.

## Verified in a capture, 80 frames

A temporary hook in `Ticker()` walked the rail through `mp.wantTab` - the SAME
path a click takes - one destination every 40 tics, deliberately out of step
with the 450ms capture interval so frames landed at every phase of the 20-tic
transition. The hook was reverted; compile and all four audits re-run after.

- **The chassis holds.** Mean luminance of the rail strip stayed between 18.27
  and 20.39 across all 80 frames, and what movement there is tracks WHICH tab
  is filled, not alpha. The UAC header sat on 35.80 in 76 of 80 frames; the
  four exceptions are 49-73, i.e. UPWARD - the flare. A dip would have been the
  bug, and there is none. Content over the same frames swung 15.5 to 59.
- **The `Built()` gate is right.** TUTORIAL draws chrome, rail, header and the
  NO DATA panel. No map name, no score, no grade.
- **The transition is now verified on the real path**, not a stand-in trigger.

## Unverified

- Anything about the five placeholder tabs beyond "it draws the panel".
- **BESTIARY still shows THIS MAP's heading and figure column** - the map name,
  score, grade, NEW RECORD and all 20 figure rows draw unchanged while the grid
  shows lifetime data. That is the same class of lie the `Built()` gate just
  fixed for unbuilt tabs, and it is the next correctness job on the page.

## Harness

- `E:/tmp/shot.ps1 -Src -Settle N -Interval N` — working tree, not the pk3.
- **The harness sets `csh_tally_animspeed 0.25`**, stretching the reveal to
  ~19s. Frames before that look like MISSING CONTENT and are not. This cost a
  false "regression" report once - check the clock before calling one.
- `E:/tmp/account_probe`, `arm_probe`, `bestiary_probe`, `csh_probe`.
- **Extend `csh_probe`'s payload whenever a summary or tally field is added.**
- `audit_dials.py` must run **from the repo root**; a new player-facing cvar
  must be added to its `PLAYER` set on purpose.
- Icons come from `tools/make_icons.py` (Font Awesome). Run it with
  `PYTHONPATH=E:/tmp/pylibs`.
- `E:/tmp/inspect.py` shadows the stdlib — run Python from anywhere but
  `E:/tmp`.

## Next

1. Look at the two unverified fixes above.
2. **PROGRESS** — the cheapest real destination, data already exists.
3. **SAVE/LOAD** — the API is fully open; it is the piece that makes this a
   front end rather than a results screen.
4. Port `ParryRange_Picker` onto `PDA_Grid` — the first real test of the
   abstraction against a second consumer.
5. The framework must eventually MOVE to a shared pk3, as a file move, not a
   copy: two archives declaring one class is fatal, like two declaring one cvar
   (`d_main.cpp:1639`).

---

# 2026-11-14 — earlier session (the tally screen)

The tally screen session. Compiles clean alone and on the real PB stack
(exit 57 both). `audit_statscreen_bounds` and `audit_dependencies` green.

## What shipped

**The kill account closes.** `SlayerOf` in `score.txt` resolves the killer ONCE
from the lethal blow's own `DamageSource` and buckets every monster death into
exactly one of KILLS / INFIGHTING / ENVIRONMENT. Measured with
`E:/tmp/account_probe`: three identical victims, all pointed at the player on
the tic they died, land 1/1/1 with `bucketed=3 deaths=3`.

**CLEARED was unreachable and is fixed.** It divided `sc.kills` by
`mapMonsters`; `mapMonsters` counts *spawn events*, and PB's replacement chains
raise several per eventual monster. Measured MAP01: `mapMonsters 79` against the
engine's `total_monsters 45`, with a census showing only ONE living actor the
two predicates disagreed about — so the gap is transient spawns, not monsters
standing anywhere. `Cleared()` now uses `level.killed_monsters /
level.total_monsters`, the same figure the MONSTERS n/total row prints. A full
player clear measures 100% where it used to read 57%.

**Consequence worth knowing: this unlocked the top seven ranks.** The gate is
`csh_rank_clearreq 0.75` and below it `csh_rank_clearcap 7` caps the grade at
rank 7 of 14. A perfect clear topped out near 0.60, so the cap fired on EVERY
map and ranks 8-14 were unreachable. Note also that `Cleared()` now counts every
death, not only the player's — a map cleared partly by infighting satisfies the
gate. One line to change if that is not wanted.

**Grid cells are labelled, always.** Two rows showing the same sprite is
CORRECT: identity is the default tag, art is a captured sprite *name* carrying
no translation, and PB/GK build families off one base sprite. The label is what
makes that readable.

**Monster profile card** under the grid — HP, damage dealt, average, and only
non-neutral resistances. Every figure is taken off the monster as it dies;
`ApplyDamageFactor` (actor.zs:761) runs the engine's real lookup, so inheritance
and all four pk3s are already resolved. No parser needed, and nothing published
online carries this data (checked — only prose and videos).

**Reveal is parallel.** The grid used to wait for every figure row, because
`Reveal()` hands out slots from one cursor in draw order. Two tracks now.

**The grid is navigable from its first cell**, not from the end of the reveal.
Both `pageFull` guards are gone.

## The mouse: why it is a Menu and must stay one

A `StaticEventHandler` with `IsUiProcessor`/`RequireMouse` is the obvious route.
It cannot work, and the reason is not fixable from a handler:

```
else if (ev->type == EV_GUI_Event && ev->subtype == EV_GUI_LButtonDown &&
         ConsoleState != c_down && gamestate != GS_LEVEL && m_use_mouse)
{ M_StartControlPanel(true); M_SetMenu(NAME_Mainmenu, -1); }   menu.cpp:784-790
```

The title-screen rule. The intermission is `GS_CUTSCENE`, so it fires on every
left-click once anything turns GUI capture on — reported from play as "when I
click on the monster panel, the game options come up".

- It cannot be swallowed downstream: `M_Responder` runs BEFORE `G_Responder`
  (`d_event.cpp:96-101`) and mod handlers are only reached through the latter.
- Every term is out of reach: `m_use_mouse` is refused by the VM ("Attempt to
  change CVAR 'm_use_mouse' outside of menu code"), `M_EnableMenu` has no
  ZScript binding (`menu.h:305`), `ConsoleState`/`gamestate` are not writable.

So `CSH_TallyMenu` is a menu that draws nothing and exists to be OPEN. It also
removes the whole hazard the handler route needed: GUI capture follows
`menuactive`, so gameplay never loses the mouse and no teardown can be missed.

**An open menu freezes the page's ticker.** The reveal stalled half-drawn. The
menu now carries the clock (`Menu.Ticker` runs regardless of pause) and the page
reads `EffTic()` instead of `pageTic`. Measured: `pageTic` frozen at 455 with
`full=1 menuUp=1`.

## NOT VERIFIED — do not promote this

**Hover has never been seen working on the menu route.** The harness cannot give
the game window focus (`foreground: False`, even with the `AttachThreadInput`
workaround — this session has no input desktop), so Windows sends the game no
mouse messages and zero UI events arrive. The menu is proven to open
(`current=CSH_TallyMenu`) and the clock is proven to work. The pointer path is
not. Indicative only: under the OLD probe route two captures showed the
selection on cells 10 and 31 with no key input.

**Everything else about clicking is unverified too** — that clicking no longer
opens options, that the wheel still scrolls, that Enter/Esc still dismisses.

## Traps hit this session

- **`EventHandler.Find` and `StaticEventHandler.Find` are different natives over
  different lists** (`events.cpp:1638` vs `:1649`). A static handler is
  invisible to the first. Compiles clean; measured `found=0` for a whole level
  transition before it was corrected.
- **`Die` sets `target = source` immediately before firing `WorldThingDied`**
  (`p_interaction.cpp:388-391`). So `e.Thing.target` IS the killer when there is
  a source, and is the victim's stale target when there is not. An earlier claim
  this session that KILLS and INFIGHTING overlapped was WRONG for that reason;
  the probe caught it.
- **Under GUI capture the wheel changes channel** — `EV_GUI_WheelUp/Down`
  (`win32/i_input.cpp:292-306`) instead of `KEY_MWHEELUP`, so `Key_MWheelUp`
  cases silently stop firing.
- `out` is a reserved identifier; the error lands on the NEXT statement.
- ZScript has no bool constants — `const X = false` is "Bad type for constant
  definiton".
- `GetClassName()` returns a Name; a ternary against a string literal is
  "Incompatible types for ?: operator".
- **At low `csh_tally_animspeed` the reveal outlives the engine's `StatCount`
  state that hosts the page's ticker.** At 0.25 the span is 656 tics (~19s) and
  `pageTic` froze one tic short of completing, permanently. The menu's clock
  masks it; it is still real when no menu is open.

## Harness

- `E:/tmp/shot.ps1` gained `-Src` (load the working tree, not the pk3),
  `-Settle` and `-Interval` — the default 20s settle is long past the reveal.
- `E:/tmp/account_probe` — the three kill buckets, with a counterfactual that
  reproduces the OLD credit chain read-only, so one run is a before/after.
- `E:/tmp/arm_probe` — watches the mouse flags across a level transition.
  **Load it BEFORE arcade**: `WorldUnloaded` walks the handler list backwards
  (`events.cpp:669`), so loading it after made it report a feature that was
  about to work as dead.
- `E:/tmp/bestiary_probe` — counts the roster. 312 distinct identities.
- `E:/tmp/csh_probe` payload now has 28 summary fields and 6-field tally rows.
  **Extend it whenever a field is added.**
- `E:/tmp/inspect.py` shadows the stdlib and breaks PIL for anything run with
  cwd `E:/tmp`. Run Python from elsewhere.
- `audit_dials.py` must be run **from the repo root** - its paths are relative
  and it raises FileNotFoundError from anywhere else.
- `audit_statscreen_bounds.py` now reads the cell geometry from the file and
  models the cell's VERTICAL stack. It previously carried a hardcoded name scale
  that had already drifted, and only ever checked horizontal overflow.

## Next

1. **Verify the mouse in play** — the four things above. Nothing should be built
   on it until that is known.
2. **The bestiary - BUILT.** TAB switches the grid between this map and the
   lifetime roster. Captured working: heading `BESTIARY 68 SPECIES`, hint
   flipped to `TAB THIS MAP`, scrollbar `1-15 OF 68`, sorted by lifetime count,
   and the profile card rendering off a lifetime row unchanged.

   **The row format is the whole design.** `csh_bestiary` rows are EXACTLY
   tally rows - `SPRITE;NAME;count;HP;TOOK;f:f:f:f:f` - with lifetime numbers
   in the count and damage fields. So `DrawKilled`, the cell renderer, the
   scrollbar, the cursor and `DrawCard` are all unaware there are two sources;
   switching view swaps one string. The first version stored
   `NAME;count;SPRITE` and would have needed a second parser and a second
   card - do not "tidy" it back.

   Scroll and cursor are stowed per view, so a trip to the bestiary and back
   lands where you left off. The view always opens on VIEW_MAP: a page that
   opened on the bestiary would bury the result just earned.

   **Still open:** species never killed do not appear at all - there is no
   locked/unseen state, because that needs a roster lump the mod does not
   have (312 identities; art and stats are class properties, so generate it
   offline and read it with `Wads.ReadLump`, which also dodges the UI-scope
   problem). And 68 species is already 5 pages; the real roster is ~21, which
   wants filtering or sorting.

   Superseded notes on the data layer: `csh_bestiary`
   (nosave, so archived to the ini and out of savegames) holds
   "NAME;count;SPRITE" rows merged at every level end by
   `CSH_ScoreHandler.MergeBestiary`. Deliberately the same row shape as the
   tally, so one parser and one cell renderer serve both. Verified across two
   maps in one run: empty at MAP01, `243 chars, 11 species` at MAP02, sorted by
   lifetime count - `IMP;16;TROSA1`, `ZOMBIE MAN;14;PSSSA1`, and so on. That
   extrapolates to roughly 7,000 characters for the full roster against a
   20,000 backstop, so the cap should never fire.

   **What is left is the VIEW**, and it needs the mouse verified first because
   it is the same grid: a way to switch between "this map" and "lifetime",
   locked/unseen entries for species never killed, and - since 312 cells is
   about 16 pages - some way to filter. Species never killed have no art and no
   stats, which is what an offline-generated roster lump would be for; that is
   still unbuilt.

   Original sizing: 312 identities; progress (name+count)
   packs to ~5,990 chars, under the records table's 8,000 ceiling. Art and stats
   must NOT go in a cvar (8,486 / 17,846) — they are class properties, so they
   belong in an offline-generated lump read with `Wads.ReadLump`, which also
   dodges the UI-scope problem. The grid, cells, selection and card are already
   the renderer a bestiary needs; what is new is a lifetime data source,
   locked/unseen entries, and that 312 cells is ~16 pages, which wants
   filtering.
3. **The module split** — still not yet. Decide after the bestiary's data shape
   settles, because that is what crosses the seam.

---

# 2026-11-14 — earlier session

Session of 2026-11-12 to 11-14. Everything below shipped and is in
`Addons/GAMEPLAY/joshs_arcade_doom.pk3`. Full gate green throughout: eight
audits pass, and the real four-pack stack compiles to the documented baseline
of **9 script errors and 5 warnings** (8 droplets + 1 PB translation). Anything
above either number is yours.

**The next topics are at the bottom of this section**, seeded with what this
session already measured about them.

## What shipped

**Batman Beatdowns** (`csh_classes/comic.txt`, `comic_words.txt`,
`comic_stings.txt`, `tools/make_comic.py`, `tools/make_stings.py`). A fist
landing hangs a 1966 fight-card word in the world BEHIND the monster. Own menu
page. `CSH_PUNCH` is a real shot state at tier 10.

**The threat panel** (`csh_classes/threat.txt`). Three rows at the top naming
the damaging projectiles closing on you, over a bar for how many monsters are
aimed at you. Three is a measured ceiling, not a budget.

**The results screen is now THE end-level screen.** `csh_tally_page` mode 1
means instead of the engine tally: the page carries the engine's own figures,
and dismissing it calls `End()` so the next map loads with no tally between.

**The kill grid carries every species.** The `csh_tally_rows` cap and the
OTHERS skull are gone, along with the cvar and the icon.

**INFIGHTING** is tracked (`CSH_ScoreHandler.mapInfights`, summary field 25)
and shown on the results screen.

Each has its own section in `AGENTS.md` (6r, 6s, 6e) with the measurements and
the reasoning. **Read those before changing any of it** - most carry a "this
was tried and removed, do not re-add it" note.

## What is NOT verified

State these as unverified if you report on them; do not quietly promote them.

- **The infighting melee branch.** Four probe runs produced only projectile
  kills; a weakened `PB_Demon` pair still outlasted the harness window. The
  melee resolution is derived from engine source
  (`DamageMobj(self, self, ...)`), not observed firing. **Land this case before
  trusting the figure.**
- **A real fists combo.** Everything about the comic word was driven through
  `DamageMobj` from a probe, because keyboard injection does not reach this
  engine. Nobody has watched a live punch combo.
- **The GloryKills blood-punch path** (`BloodPunchPuff`, `BPImpactPuff`).
- **How often the comic word is clipped by a wall in real play.**

## Harness changes - these bit, and they will bite again

`E:/tmp/shot.ps1` (intermission capture) had **three** faults, all fixed:

1. It used the stale `Start-Process -PassThru` handle and reported "no window"
   for 60 polls against a healthy game. Re-acquire with `Get-Process -Id`.
2. It loaded PB from `Repos/Project_Brutality` as a DIRECTORY - 60833 lumps -
   leaving the engine in `Texman.Init` after 68 seconds. Use the staging pk3.
3. **It never deleted its ini.** A `wi_autoadvance` passed once stayed
   archived, so a capture meant to HOLD the results page silently skipped to
   the next map. It now takes `-Advance N` and deletes its ini every run.

`E:/tmp/comic_run.ps1` passed `-nosound`, which makes `IsActorPlayingSound`
return false for EVERYTHING - a run read as "the new stings do not load" while
a known-good generated WAV was reading 0 in the same line. It now runs with
sound enabled and `snd_mastervolume 0`.

Two audits were dead and are fixed:

- `audit_dependencies.py` used a case-SENSITIVE regex and missed 50 engine
  classes declared as `Class`, including `VisualThinker` - which it then
  reported as a hard dependency on another mod.
- `audit_headshot_balance.py` had been broken since the cvars were split: its
  regex could not match `server noarchive float`, and it still named
  `csh_critical_factor` / `csh_perfect_bonus`, which the counter system took
  over.

**The capture probe's payload was stopping at field 20**, so it had never
exercised DAMAGE DENIED, BIGGEST SAVE, the scope counts or INFIGHTING. Extended
to 26. **Extend it whenever you add a summary field**, or the new row is drawn
by nobody and tested by nothing.

## ZScript traps hit this session

- A local named `out` is reserved, and the error lands on the NEXT statement as
  `Unexpected 'out'`.
- A method `Damaging()` collides with a field `damaging` - identifiers are
  case-insensitive - reported as `Attempt to redefine`.
- `const` is not allowed inside a function body.
- `String.Length()` is unsigned; comparing an `int` against it warns.
- `GetClassName()` returns a `Name`; a ternary against a String literal is
  `Incompatible types for ?: operator`.
- `Actor.Spawn` with a String that does not resolve does NOT return null - it
  aborts the VM with "tried to read from address zero in parameter type".
  Resolve to `Class<Actor>` and null-check first.

---

# NEXT: the three topics this hands off to

## 1. End screen accuracy

The screen now shows two kill figures that legitimately disagree, and nothing
explains the gap to the player:

- `MONSTERS n / total` - the engine's, `Plrs[me].skills` against `wbs.maxkills`
- `KILLS n` - arcade's `sc.kills`, incremented only when the killer resolves to
  a `PlayerPawn` (the gate above `AddTally`)

`INFIGHTING` now accounts for part of that gap. **The open question is whether
`MONSTERS - KILLS - INFIGHTING` is exactly the environmental kills** (crushers,
slime, telefrags, barrels with no player owner) or whether something is being
lost. That is one probe run away, and it would turn three loosely-related
numbers into an account that closes.

Also worth checking, in rough order of suspicion:

- `CLEARED %` comes from `Cleared(pnum)`, which divides `sc.kills` by
  `mapMonsters` - a DIFFERENT denominator from the engine's `wbs.maxkills`. Two
  completion figures on one screen that disagree is exactly the class of defect
  this mod has been cleaning up.
- `tools/audit_statscreen_bounds.py` passed throughout a visible layout
  collision (`SET AVERAGE` drawn on `HIT ZONES`). It does not model the
  full-payload column. The collision is fixed by `leftFit`, but the audit still
  cannot see that class of fault.
- The engine figures are drawn only in mode 1, deliberately - in modes 2 and 3
  the engine's own screen still runs. Do not "fix" that into always-on without
  re-reading 6e on stating a figure twice.

## 2. Monster card profiles

The grid cells today are a sprite and a count. Everything needed to make them
real profiles exists but is thrown away at the wrong moment:

- **Art**: `csh_Brain.artSprite`, captured from the monster's LIVE rendered
  frame in `DoEffect` (`CSH_TallyArt.FromLive`), because a state walk infers
  the wrong branch on this stack. A cell with no sprite falls back to its name
  as text.
- **Identity**: `TallyNameFor` keys on the class's DEFAULT TAG - researched and
  documented at `score.txt:2824`, including why species over-collapses (the GK
  packs share one species across whole groups) and why the live tag is no good
  (PB names former humans individually).
- **The data a card would want is already on `csh_Brain` per monster** -
  `elemDamage[]` per element, the zone tallies, `srcIndex` for what finished
  it - and it dies with the monster. Capturing a per-SPECIES rollup into the
  tally at `AddTally` time is the obvious move, and nothing currently does it.

The grid scrolls and has no cap, so there is room for richer cells. The
constraint is the cvar handoff below, not the screen.

## 3. Should the end screen be its own module?

`csh_classes/statscreen.txt` is **1290 lines** and now owns the engine's
figures as well as the mod's. The case for splitting is real. Two facts decide
how it can be done:

**There is already a module boundary, and it is the cvar handoff.** The score
handler is DESTROYED before the intermission runs, so every figure crosses as
an archived string: `csh_last_summary` (26 fields), `csh_last_tally`,
`csh_last_sources`, `csh_last_zones`, `csh_last_elements`. That contract is the
seam. It is also why field order can only ever be APPENDED to - readers check
`Size()` before reaching for later fields.

**A separate pk3 cannot carry its own CVARINFO.** `d_main.cpp:1639` loops
`FindLump("CVARINFO")` over every lump in the filesystem, so a nested
`cvarinfo.txt` is parsed whenever anything loads it, and two archives declaring
one cvar is a hard failure. This is why `intent_sim` lives outside the mod's
`tools/` despite `pack.py` excluding that directory. Any split keeps ONE
cvarinfo.

So the realistic options are a file split inside the same pk3 (cheap, keeps one
CVARINFO, buys only readability) or a genuine second mod that reads the cvar
contract and ships no cvars of its own (buys independence, costs a documented
wire format and a version-skew risk the parry/GK pairing already demonstrates).

Worth deciding BEFORE the monster-card work above, because richer cards mean
more fields crossing that seam, and the seam is the thing under question.

---

# 2026-11-09 — earlier session (superseded where it overlaps)

Companion docs, all current: `PLAN.md` (forward plan, dependency order),
`AUDIT-SCALING.md` (damage scaling, the measurement and the principle),
`AUDIT-GAMEPLAY.md` (what writes to the world),
`../intent_sim/SCHEMA.md` (the attack-data contract),
`../intent_sim/COUNTER-SPLIT.md` (the counter/parry split, designed),
`../intent_sim/GROUND-TRUTH.md` (the reverse capture, designed).

---

## The principle everything now follows

**This mod surfaces the data that is already there, not only what it adds.**

Project Brutality already runs a locational damage system with authored
per-monster zone multipliers, 118 distinct damage-type spellings, elemental
statuses and gore states. Almost none of it was ever visible to a player as a
number. This mod's job is to make that legible and then build on top - not to
invent a parallel set of figures that talk about itself.

The parts that already work this way are its best parts: `CSH_Zones` reads
PB's own locational verdict instead of guessing from geometry, and
`language.txt` colours all 118 of PB's damage-type spellings. Scaling was the
place it had drifted into reporting only its own share, which is item 1 below.

---

## THE ATTACK DATA IS CAPTURED AND VERIFIED

This was the session's main deliverable and it is done.

```
rows attempted              1449 of 1451   (2 crash the engine, see below)
table rows                  1452 over 191 monster classes
addressed by sprite         1450 of 1450   (100%)
addressed by position       0
load cost                   5ms, 1ms of it the one-off class index
all six gates               PASS
compile, real stack         clean (PB's own "translation" line only)
compile, standalone         clean - still degrades to vanilla
```

Live, on the player's own stack:

```
intent t350: 1438 attacks known (all maps), 1450 of them pre-seeded from
1452 table rows (0 unresolved, 0 inert, 0 not in this stack, 2 drifted;
1450 by sprite, 0 by position) in 5ms | 0 hits
```

**1438 attacks known with 0 hits taken.** That is the whole point: the chain no
longer has to be hit to know anything.

`2 drifted` on a clean table is not corruption - those are rows whose sprite
does not match what sits at that position, the identity-collision case
`audit_attack_table.py` already reports (`DarkDiscipleGK BOS8E1I1` holds leads
of both 1 and 7). The guard is correctly refusing to apply a row it cannot
confirm.

### Regenerating it

```bash
cd Addons/CUSTOM/intent_sim
mapfile -t P < packs.txt
python build_manifest.py "${P[@]}"          # 1451 rows from the packs' own tables
MAP=SIMARENA GAPFILL=1 TRIALS=2 LOG=/e/tmp/sim_full.log ./run_sim.sh
./finish_capture.sh                          # merge, gates, compiles, live tests
```

Budget about 45 minutes for the capture on this stack. `finish_capture.sh`
**refuses** a trace containing more than one map - see the warning below.

---

## THE OBSERVATION FROM TODAY THAT MATTERS MOST

> "the monster fires away from the player, it never hits the player"

**That is the harness working as designed, and it is also the method's one real
weakness.** `PrepareArena` lifts the player 320 units up with `bNOCLIP` and
`bINVULNERABLE`, each monster is given `mon.target = dummy`, and `SIMHIT` only
counts `e.Thing == dummy`. So shots go at the dummy and the player is a
spectator on purpose - splash from the attacks under test would otherwise end
the run.

**The limitation it exposes:** every damage figure in `csh_attacks.txt` is
monster-against-dummy, never monster-against-player. `IntentSim_Dummy` is
`+SHOOTABLE` and not a `PlayerPawn`, so anything in PB that treats a player
differently - and PB has plenty of player-specific code - is not represented.
Also measured at **skill 3** only, and against a victim held at full health on
even trials and 15% on odd ones (which exists precisely because
`Commando.zc:101` picks a different attack under `target.health < 50`).

**Closing it properly** is a spot-check, not a redesign: run a short capture
with the dummy replaced by a real player pawn held invulnerable, and diff the
damage per (class, label) against the table. If they agree, the caveat goes
away. If they do not, the dummy's damage figures need a correction factor and
that is worth knowing before anything is tuned against them.

---

## WHAT SHIPPED TODAY

**Damage composition is bounded by design.** Bonuses were MULTIPLIED, which
reached **911x** on all nine against a 12x clamp - so the clamp was the balance
and the sliders mostly were not (62% of all 1-5 bonus combinations already
exceeded it). They are summed now and composed by a curve:

```
mult = 1 + (csh_damage_maxmult - 1) * (1 - exp(-bonus / csh_damage_curve))
```

All nine bonuses now give 10.16x; a lone heavy headshot 4.12x against its old
4.00x, so ordinary shots are unchanged and only pile-ons are reined in. The cap
is an asymptote, never reached, so nothing added later can run off the chart
and no slider is ever dead. New dial `csh_damage_curve` (9.0). **No legacy
switch, deliberately** - preserving a model that reaches 911x as an option is
preserving a bug.

An additive rule (`1 + SUM(f-1)`) was tried first and rejected: it still
reaches 17.1x and still needs the clamp.

**`csh_damage_curve` is now measurable.** It was set by anchoring one point. The
records command reports `Bonus/hit : mean X, worst Y over N hits (curve 9.0)`,
taken before the curve flattens it, so it can be tuned against real play.
**Nobody has read that number yet** - it is the first thing to look at after a
map.

**Scoped and sighted shots**, `CSH_SCOPED` (1 << 14) and `CSH_ADS` (1 << 15).
Detected from `DesiredFOV / FOV`, so nothing from PB is needed and any
magnifying weapon works. Thresholds measured over PB's 525 `A_ZoomFactor`
calls: sights cluster 1.1x-1.5x, scopes 3x-4x, and recoil is on the OTHER side
of 1.0 (0.80-0.995), so aiming and kick cannot be confused. Complete: callout
art, stings, per-run counters, results rows, lifetime stats, cvars, menu.
Placed quietest in the tier order on purpose - a scoped headshot should still
announce HEADSHOT.

No scoped damage factor, deliberately: that waits until the ground-truth work
below, because a new multiplier is meaningless until the numbers are true.

**The live commit layer** (`csh_classes/commit.txt`). Observes shots already in
the air and publishes `csh_commit_tics` / `csh_commit_dmg`, kept separate from
the chain's PREDICTION so a consumer can tell "seen" from "expected". Measured
live: 155 shots watched against 706 cosmetic ignored, matching the 3-of-4 ratio
in the trace. **It never rolls anything and never writes to the world** -
`GetMissileDamage` performs the roll (`p_mobj.cpp:3274-3305`) and consumes the
playsim RNG, so where a number is not already in a field this reports 0 and the
table supplies it.

**The published intent channel**, proven by a foreign reader mod that loads and
runs both with and without this mod present.

**Two new gates**, bringing the total to six:
- `tools/audit_attack_table.py` - schema, bounds, duplicate addresses,
  key-level identity collisions, coverage. Caught 6 lead-0 rows in the shipped
  table on its first run.
- `tools/audit_dials.py` - every setting must be reachable from the menu. Found
  `csh_rank_d`, the grade FLOOR, with no slider while the other thirteen rungs
  had one - and "a good run reads D" is the top complaint about the ladder.

---

## NEXT STEPS, IN DEPENDENCY ORDER

> **SUPERSEDED 2026-11-10 — see `PLAN.md`, which was verified against the
> code rather than carried forward.** Of the four items below, three are
> done: ground truth (the rig works, §1 says so itself), the counter/parry
> split (the counter system lives in `../parry` now) and the pk3 build
> (rebuilt many times since). Only **Playtest** is still open, and it is
> item 1 of `PLAN.md`. The detail below is kept for its reasoning, not as
> a list of things to do.

### 1. Ground truth — the highest-value item open

Designed in `../intent_sim/GROUND-TRUTH.md`.

**STATUS CORRECTED 2026-11-09 — the rig IS implemented and now works.**
`intent_sim/groundtruth.zs` + `run_gt.sh` exist and, after two fixes, produce
clean per-zone data validated against PB's own fallback multipliers (leg 0.68,
low torso 1.00, torso 1.50, head 2.00 - see the table at the end of
GROUND-TRUTH.md). The two fixes were:

* `A_Face` never aimed it. `max_pitch` defaults to 270 and the engine skips its
  whole pitch block above 180 (`p_enemy.cpp:2979`), so `z_ofs` was never read
  and all 40 logged shots flew at pitch 0. The sweep sampled ONE height band
  all run, which read as "these monsters have no leg zone".
* The design's central claim was false: PB relabels only FOUR zones of six.
  Torso (`MathNMixins.zsc:492`) and low torso (`:510`) multiply and pass the
  incoming type through, so they arrive as `'None'`. An unlabelled row is not
  a miss - it is torso-or-low-torso, and low torso is the x1.0 denominator the
  whole design needed. It was in the data all along.

**And the loop is now CLOSED.** A 40-class sweep (400 shots, 374 measured,
38 classes, all six zones) was checked against the corpus with
`intent_sim/verify_corpus.py`:

```
derived base dmg   21.43  <- the weapon's unscaled damage, FITTED
fit                374 of 374 land on a corpus multiplier (100%)
zone groups        144 agree, 0 differ
```

Not just the fallback table - the per-monster zonesets check out where they
differ from it: `ArmlessDemon` head 1.03x vs corpus 1.00x (a head it ignores),
`AracnorbQueen` head 1.54x vs 1.50x, `DarkDisciple` head 1.21x vs 1.20x.
`csh_pbscale.txt` is independently confirmed by in-engine measurement.

So what is still missing here is not the measurement - **it is the
CONSUMPTION**: nothing on the damage path uses `csh_pbscale.txt` to correct a
displayed multiplier. The number is sitting in the mod, proven right, unused.
See "PB's scaling: measured, reported, STILL NOT APPLIED" below.

Beware one interaction when wiring it: `csh_Brain.ModifyDamage` runs TWICE per
PB bullet (confirmed, 30/30), so whatever correction is applied must not be
applied twice either.

The problem: `PB_LocationalDamage.GetLimbDamage` applies its per-monster zone
multiplier and hands the SCALED damage to `DamageMobj`, so by the time
`csh_Brain.ModifyDamage` sees a number PB has already moved it. A headshot is
already ~2x on a PB monster before this mod adds anything, and
`csh_zone_headbonus` (1.5) has been stacking on a figure never accounted for.
So every multiplier displayed is this mod's own share, not what the player
experienced - smaller than the truth and about the wrong thing.

PB's multipliers are properties on `PB_Monster` and cannot be read without a
compile-time cast to a foreign class, which is the one thing this mod refuses.
**So measure them.** Verified mechanisms:

| need | how | source |
|---|---|---|
| fire a weapon with no input | `player.SetPsprite(PSP_WEAPON, st)` | the engine does this itself, `player.zs:391` |
| find the fire state | `weapon.FindState('Fire')` | `weapons.zs:166` |
| aim at a chosen height | `A_Face(target, 0,270,0,0,0, z_ofs)` | `actor.zs:1138` |
| confirm the aim | `BulletSlope` / `AimLineAttack` | `actor.zs:742`, `:789` |

And the measurement is direct: **PB REPLACES the damage type with the zone it
chose**, so every hit reports which zone it struck alongside the scaled damage.
Hold the weapon constant and the ratio between two zones on one monster IS the
ratio of its two authored multipliers.

Then a callout can say what actually happened - PB's scaling and ours together,
which is the whole "surface the data that is already there" principle applied
to the one place it is currently violated.

### 2. The counter/parry split

Designed in `COUNTER-SPLIT.md`. The counter system owns detection, the window,
PERFECT and its own damage scaling; arcade consumes a published verdict and
scores it, keeping turbo knobs that AUGMENT rather than define.

The contract is a **verdict, not inputs**: one int per monster - 0 not
counterable, 1 counterable, 2 counterable and inside the perfect band. Arcade
never sees a tic count or a band width, so it cannot drift from the producer,
and the fallback path (13-20% of windows, measured) is covered for free. Do not
let arcade derive it from the published countdown: that is arcade deciding what
a counter is, and it is wrong on the fallback path where `Amount` is 0.

**The hard constraint:** a cvar has exactly one owner. Every cvar in the move
list leaves `cvarinfo.txt` in the same pass it arrives in the counter system's,
and every arcade read becomes a runtime lookup at the same time. There is no
intermediate state that loads, so it is one atomic change with
`tools/audit_dependencies.py` as the gate.

Standalone defaults should DROP so counters are mild outside the arcade amp;
the archived values stay as they are, so nobody's tuned config changes under
them.

### 3. Playtest

**Nothing in any of this has been played.** Every figure above is a compile
result, a source citation, a measurement or a live readout. The table, the
counter window, the commit layer, the scoped states, the bounded scaling, the
two new stings - all arithmetic and instrumentation.

Specific things only play can settle:
- whether `csh_damage_curve` 9.0 feels right (read `Bonus/hit` first)
- whether the two new stings sit correctly against LONG SHOT, which they were
  pitched against by reasoning rather than by listening
- whether the counter telegraph reads - `cues 74` fired in a live map, the
  first time that has been observed outside a purpose-built range

### 4. The pk3 build

**No pk3 has been built this session.** `tools/pack.py` excludes `.git`,
`tools`, `__pycache__` and the docs by name - `AGENTS.md`, `CLAUDE.md`,
`HANDOFF.md`, `AUDIT-GAMEPLAY.md`, `AUDIT-SCALING.md`, `PLAN.md`. Always re-run
the `-norun` check **on the pk3 you just wrote**, never on the source
directory: under concurrent edits they are not the same content.

---

## WARNINGS THAT COST REAL TIME TODAY

**Never ship a trace with more than one map in it.** A log that looked complete
at 993/1451 rows was not usable: 16 of its 24 capture sessions ran on MAP01,
before the arena existed, so those rows were measured under placement
conditions since replaced. On the clean re-run, sprite-addressability went from
683/1001 to **1450/1450**. `finish_capture.sh` now refuses such a trace. The
bad log is at `/e/tmp/sim_heterogeneous.log` as a fallback only.

**Two attacks crash the engine when forced**, with 0 trials and no script
error: manifest rows **44 (`BehemothGK|missile`)** and **810**. Their classes
are fine - `BehemothGK` produced 18 trials under its other labels - so it is
those specific attacks. The runner gives up on a row asked for twice running
and records it in `/e/tmp/sim_dead_rows.txt`, which `next_row.py --skip`
honours. Costs 2 rows of 1451 rather than the run. If a capture stalls
repeatedly with 0 trials, look for this shape first.

**`i_pauseinbackground` defaults TRUE** (`s_sound.cpp:51`) - the playsim stops
when the window loses focus. Five sweeps died at 2, 33, 69, 126 and 29 rows
with no crash dump before this was found. Always `+i_pauseinbackground 0`.

**`FindInventory("LiteralName")` is a HARD DEPENDENCY.** A string literal there
converts to a class at COMPILE time, and the reader is refused outright when
the owner is absent: `Unknown class name 'Counter_IntentTracker' of type
'Inventory'`. The previous handoff proposed exactly this as the cast-free
channel; it is not one. Resolve by name at runtime first, the way
`FindOptionalInv` does (`score.txt:487`).

**Nothing touching sprites or textures can run at `OnRegister`.** Sprite data
is not set up, so `State.ValidateSpriteFrame()` fails for every state and
`CSH_TallyArt.FromState` returns `""`. The drift check sat there and reported
352 of 352 rows unnameable - it compiled, loaded, and could never fire. Use
`WorldLoaded`, with a lazy call in the accessor because handler registration
order across mods is not guaranteed.

**A debug-gated print cannot speak at `OnRegister` either** - command-line
`+cvar value` has not been applied yet, so the cvar is still false. Use a
counter printed later.

**`A_ZoomFactor`'s argument IS the magnification** - `weapons.zs:469` does
`zoom = 1 / clamp(zoom, 0.1, 50)`. Easy to read backwards.

**A UDMF map needs no node builder** - GZDoom builds the nodes, so an arena is
three lumps of generated text (`make_arena.py`, 972 bytes). Linedefs must wind
**CLOCKWISE** or every front side faces outward and the player loads into the
void.

**Do not run a compile check while a capture is going** - the runner's
between-segment `taskkill` takes out every `uzdoom.exe`, including yours.

---

## THE SHAPE OF MY OWN MISTAKES, WHICH IS THE MOST USEFUL THING HERE

Five separate bugs this session were **one error**: inferring a state from a
SINGLE observation, then doing something destructive about it.

- the watchdog killed healthy runs because `tasklist` returned nothing once
- the resume logic abandoned gaps because `next_row` pointed backwards once
- the step-over inferred "already skipped" from the cursor position instead of
  recording it, so the sweep oscillated between rows 44 and 45 for five
  segments while the real work sat untouched
- the drift guard was reported as working because it compiled
- "the data is fine" was inferred from coverage while homogeneity was the
  property that actually mattered

Every one of them was written as robustness and every one destroyed work or
hid a defect. **If a heuristic concludes "stuck" or "done" or "fine", make it
require two observations, or make it non-destructive, or make it a gate that
fails loudly.** Three of the six gates in `tools/` exist because of this.

---

## 1. THE TWO LIVE BUGS — both reported by the player, neither diagnosed in game

> "I'm still not seeing any kind of parry state when a monster attacks, or a
> colour state when a projectile is close."

Both cues use `A_AttachLight`, so a shared cause was suspected and **ruled out**:
the saved configs have `gl_lights=true`, `r_dynlights=true`, `vid_rendermode=4`.
Lights are enabled. The causes are separate.

### 1a. No visual change on an incoming shot — SOLVED, now an aura

Four channels were tried. Three were dead ends and each was killed by a
measurement, not an opinion. The range (`Addons/CUSTOM/parry_range`) is what
made each one checkable.

| channel | why it failed |
|---|---|
| dynamic light, 28/56 | invisible. A shot in mid-air has no surface near it to light; frames show the room unchanged. 57/115 lights a pool at your feet, 200/400 floods the corridor |
| bigger light, 160 | same problem, and the sprite is `BRIGHT` + `RenderStyle "Add"` so it takes no light at all |
| `SetShade` recolour | impossible without hijacking the shot's RenderStyle: the renderer reads `fillcolor` only for styles carrying `STYLEF_ColorIsFixed` (`hw_sprites.cpp:1263`) |
| growing the sprite | worked (x1.80 measured) and still read as nothing, because keyed to time-to-contact it has no MOMENT: a mancubus shot was already x1.62 the first tic it was visible, and a cacodemon ball did not start until 337 units out |

**Now:** `Parry_Aura`, a generated soft glow (`tools/make_aura.py` ->
`graphics/PAURAG.png`, centred by `TEXTURES.txt`), respawned on the shot every
other tic, `AddStencil` in the element's colour, and **strobing white and wide
at ~9Hz for exactly as long as a swing started now would still be live**. The
flash is a change rather than a state, which is the part that can be seen.

Nothing is attached to the foreign actor and nothing has to be restored: the
aura is a two-tic actor of our own that follows the shot.

Measured in the player's stack on the range: auras spawn and ramp
(`span 70 -> 84, alpha 0.34 -> 0.47` on approach) and hit `span 105.6,
alpha 1.00` on a flash frame. Visible in captured frames as distinct halos.

Cvars: `parry_glow_aura` (on), `parry_glow_flash` (on), `parry_glow_grow`
(0.8, now the aura's growth - kept its name because it is archived in configs).
The size cue is gone entirely, along with the `baseSX/baseSY` tracker arrays.

**Unverified:** whether it is too busy with seven monsters firing. That is a
play judgement.

### 1a-b. A real attack the parry still drops

`ArachnoArtyPlasmaBall`, speed 40, is a genuine attack that declares
`Damage 0` and hurts from its Death state, so `parry_require_damage` throws it
away. Measured on the range. The `Damage == 0` test needs replacing with
something that separates real attacks from flame trails; until then
`parry_require_damage false` admits it at the cost of tracking gore.

### 1b. No cue when a monster attacks — KNOWN HOLE, NOT YET ADDRESSED

The arcade windup light (`Counter_Controller.UpdateCue`, `core.txt`) only runs
when a windup is **detected**, and detection has a documented hole:

- `MF_JUSTATTACKED` is set on **missile commit only** (`p_enemy.cpp:2658`).
- Melee gets a bare `SetState` — no flag (`p_enemy.cpp:2642`).
- The state fallback aims at the first held frame, but **89 of PB's 106 attack
  entries are zero-tic** `A_Jump` dispatch, which `SetState` consumes before any
  tic boundary.

So melee windups mostly open no window at all. Nothing is wrong with the cue;
there is nothing for it to report.

**Next step:** `csh_debug_crits 1` prints every detected windup and whether it
came via the flag or the state test. If missile attacks print and melee does
not, that confirms the hole and the fix is in detection, not presentation.
`csh_selftest 1` writes a per-map bucket count (`window held=/zero=/none=`) to
`csh_selftest_result` in the ini.

---

## 2. DO NOT REBUILD: the windup timing indicator

> **REOPENED 2026-11-08 — read section 2d first.** This section's own stated
> precondition ("fix the window so it tracks the monster, and close the melee
> hole, before drawing anything else") is now met: the counter window comes
> from the intent chain and tracks the monster's real swing. The objection
> below — that the window shown was a fixed count from detection and therefore
> "an honest picture of a number nobody cares about" — no longer applies.
> The warning that survives is about the DRAWING, not the data: three attempts
> failed, and the parry mod independently concluded that a *change* reads where
> a *state* does not. A fourth static dial will fail for the old reason even
> with good numbers behind it.

Three attempts, two removed, and the third is deliberately *not* a timeline:

| Attempt | Why it failed |
|---|---|
| Ring of arcs | Radius `clamp(2600/dist, 10, 90)` floored at 10px past 260 units. Three arcs in a 10px circle is a dot. A dial needs two dimensions. |
| Bar | Fixed exactly that — legible at 20x3px, colour carried state. **Still no use in play.** |
| Light (current) | Reports the mechanic, not a prediction. No geometry at all. |

That the bar failed *despite* fixing the ring's measured defect is the signal:
**the problem was never the drawing.** The window shown is a fixed
`csh_critical_window` tics from detection, unrelated to how long the swing
takes — an honest picture of a number nobody cares about.

The parry mod reached the same conclusion independently; its notes record an
early build that "ringed the shot with particles and it read as a circle
hovering over whichever monster had just fired."

**Fix the window so it tracks the monster, and close the melee hole, before
drawing anything else.** Note the animation length cannot be derived statically
on PB — the zero-tic `A_Jump` entries make the state chain unwalkable.

---

## 2b. The results grid — CLOSED, with numbers

Reported as "we still need to pull more sprites" and "part of the screen runs
off". Both were real and both are now measured rather than asserted.

**The missing portraits were a stale build, not missing art.** The shipped pk3
read exactly one state - `mo.SpawnState.GetSpriteTexture(0)` - with no chain
walk and no `ValidateSpriteFrame`. The monster pack's MeleeZombie opens Spawn
on `ZMFW S 0`, and frame S of ZMFW was renamed to `OLD_ZMFWS*` and no longer
exists, so that read fell off the end of the sprite's frame table and the cell
printed the word MELEE ZOMBIEMAN instead. Identical in the `06-Oct-26` pack the
player runs and in the older `26-07-25` (`zscript/Monsters/MeleeZombie.zsc:55-62`,
`Sprites/Monsters/MeleeZombieman/`).

Measured with `csh_debug_tallyart 2`. On the repo checkout + `06-Oct-26` pack +
GK `11-1-26`, 443 countkill classes (on the player's own stack it is 447, and
the numbers below become 310 / 366 / 367 / 367, so **57** of 367 drew as a
word):

| search | resolves art |
|---|---|
| first Spawn frame only (what shipped) | 307 |
| whole Spawn chain | 362 |
| + See | 363 |
| + Missile/Melee/Pain/Raise/Death | 363 |

**56 of 363 monsters drew as a word.** Now 0, and `lookup-fails=0` - every
name resolved also survives the `CheckForTexture` the grid draws it through,
which is the half a resolver cannot see on its own. The 80 that resolve
nothing are Heretic/Hexen/ID24 classes with no art loaded under Doom 2; they
cannot spawn and do not matter.

Resolution now has two sources, in `CSH_TallyArt` (`score.txt`): what the
monster was really drawing while alive, captured once per monster by
`csh_Brain`, and the chain walk as the fallback. A rendered frame is not an
inference - the walk cannot follow `A_Jump`, so on a dispatch chain it is
guessing which variant you fought.

**The off-screen element was the PRESS A KEY hint**, drawn FROM the right
margin instead of right-aligned ON it. Measured against the real glyph widths
it overran at every resolution tested - 4px at 2560x1440, 45px at 1024x768 -
because the margin is clamped to `40*u` from the edge and the string is wider
than that gap at every scale. `tools/audit_statscreen_bounds.py` now models
every text element at 7 resolutions and exits 1 on any overflow; it was
confirmed to fail on the old geometry before being trusted on the new.

Also: the text fallback is now shrunk to its cell. Names are capped at 18
characters and 18 wide glyphs measure 1.11x a cell at every scale, so
FRESH HORRORSPAWN ran through its neighbours. And the OTHERS cell carries a
generated skull (`tools/make_icons.py`) rather than being the one cell that
is always a word.

**Verified by rendering, not by reasoning.** `E:/tmp/csh_probe` is a scratch
mod that disarms `CSH_ScoreHandler`, injects a worst-case payload and exits
MAP01 on a timer, so the page can be captured with `PrintWindow` without
playing a map. Two traps it cost: `SaveProgress` runs at **both**
`WorldUnloaded` and `OnUnregister`, so a probe that writes the cvars at
WorldUnloaded gets overwritten; and a server cvar set from play scope does not
take effect until the next tic, so the disarm cannot share a tic with the
exit.

**One thing to tell the player, not fix:** their config has
`csh_tally_rows=6` (`Game_Config/christmas_doom.ini:2351`). The default is 16,
but the cvar is archived, so an old value sticks - which is why 18 of their 37
kills collapsed into OTHERS on a grid with room for four rows.

**Do not reconstruct the player's stack from a `.zdl`.** `roms/Christmas
Doom.zdl` is stale and describes a stack that cannot load - PB Staging
`11-11-25` against GK `7-26-25` fails on `Unknown identifier
'pb_ScaleXWeapons'`. The real stack, read off their launcher 2026-11-08, is PB
Staging **`11-1-26`** + GK **`11-1-26`** + the `06-Oct-26` monster pack and its
GK patch, and it compiles clean. Scripted at `E:/tmp/user_stack.ps1`. Its only
script errors are PB's own `translation` line and 9 pre-existing
`Replaced type 'blueblood' not found` from `droplets_1.3.1.pk3` - PB removes
the vanilla blood actors that mod replaces. **No patch to PB is needed for any
of this.** On that roster: 447 countkill classes, `frame=310 spawn=366 see=367
all=367`, so 57 monsters drew as a word before this change and 0 do now.

---

## 2c. The results grid - scrolling, a cursor, and not being dismissed

All three reported in play, all three now in.

**It was being dismissed by anything at all**, "even touching the mouse".
Not a figure of speech: `ScreenJobResponder` hands EVERY event to
`StatusScreen.OnEvent` (`screenjob.cpp:200-230`), which sets `accelerateStage`
on any `Type_KeyDown` (`statscreen.zs:798-805`) - and both mouse wheel
directions and every mouse button arrive as KeyDown, NOT as `Type_Mouse`. So
the keys meant to move the page were closing it.

The page now claims input instead of filtering it. While it is open only
Enter, Space, Escape, Mouse1/2 and the pad's A/Start dismiss it, and only
after `csh_tally_holdtics` (25, ~0.7s) has passed since the figures finished -
which is what stops the fire button still held from the last kill of the level
from eating the card. Everything else is swallowed. Console and screenshot
binds are unaffected; `ScreenJobResponder` handles those first
(`screenjob.cpp:202-215`). The footer now says ENTER OR ESC, because "press a
key" stopped being true.

**Scrolling.** A stacked map kills more species than the grid holds. Rows are
computed from the real available height, the cursor's row drags the view, and
the wheel moves the view on its own. The gutter for the scrollbar is reserved
whether or not a bar is drawn - taken only when scrollable, it could drop a
column, which adds a row, which can make the grid scrollable: a layout that
depends on its own outcome.

**The affordance**, because nothing else on this screen has ever taken input
and a player has no reason to try: a track with a thumb sized to the visible
fraction, a caret at each end that dims when there is nothing that way,
"n-m OF t", and the keys named. Carets are generated at 96px and drawn at ~20
- `OUTLINE` in `make_icons.py` is in FINAL pixels, so at 32 the ring was a
third of the icon and ate the triangle.

**The cursor** is a red box on the selected cell, hidden until the first
arrow press - before that the scrollbar is the affordance and a highlight on
a cell nobody chose is just a thing to wonder about. Arrows move it, PgUp/PgDn
by a screen, Home/End to the ends, and the view follows.

Row cap: the menu slider offered 24, the cvar defaulted to 16, and
`CaptureTally` clamped to 12 - so the setting silently did nothing above 12
and the default was unreachable. All three are 40 now.

**Unverified:** input cannot be injected into this engine (see
[[doom-live-harness]]), so the scroll and cursor KEY HANDLING is proven only
by compile plus the player's own testing - they confirmed scrolling and the
dismissal fix in play. The rendering is verified from captured frames.

### A hazard this session hit twice

**Do not `pack.py` while another agent is editing the tree.** Two builds
shipped broken from a torn snapshot: `intent.txt` was packed referencing
`csh_counter_cue` / `csh_counter_window` / `csh_counter_reach` /
`Counter_IntentCue` in the window before they existed in `cvarinfo.txt`. The
source compiled clean a minute either side. Always re-run the `-norun` check
**on the pk3 you just wrote**, not on the source directory - they are not the
same file and under concurrent edits they are not the same content.

---

## 2d. The counter window now comes from the intent chain

This is the fix section 2 named as the precondition for everything else:
*"Fix the window so it tracks the monster, and close the melee hole, before
drawing anything else."* Both now hold, so **section 2 is formally reopened** -
a timing indicator is legitimate for the first time, because the number it
would draw is finally real.

**What changed, all in `core.txt` - `intent.txt` was not touched:**

- `Counter_Controller.IntentTics()` reads the tracker by name through
  `FindInventory`. Null tracker, or `intentTics <= 0`, means "unknown".
- When the chain knows the attack, **the countdown IS the window**. `canStun`
  follows the monster's real swing instead of a fixed `csh_critical_window`
  tics from whenever detection happened to fire.
- **PERFECT is anchored to the hit**, not to detection: `csh_counter_perfect`
  (4) tics before the blow lands.
- The old `curState` test survives as a **fallback for attacks not yet
  learned**, because "no counter at all until it has hit you once" is a worse
  failure than an approximate window.
- On the intent path the old cue is torn down (`EndCue()`), so **no `bBRIGHT`
  or `A_AttachLight` is written to the monster**. P10 in `AUDIT-GAMEPLAY.md`
  now fires only on unlearned attacks.

**Two new cvars rather than redefining the old ones.** `csh_perfect_lead` and
`csh_perfect_window` are archived in the player's config against the old
meaning - tics measured *forward from detection* on a 26-tic fixed window, and
the player has tuned one of them to 4. Silently changing what a number somebody
tuned *means* is worse than renaming it, which `CLAUDE.md` already forbids. The
old pair still governs the fallback path, and the menu labels them FALLBACK
ONLY.

**Receipt - measured, not asserted.** Live on PB + `06-Oct-26` monster pack +
GK `11-1-26` + the parry range, melee partner, ~30s, `csh_debug_crits 1`:

```
csh crit: Crackodemon began an attack (age 34, via flag)    <- fallback
csh crit: Crackodemon began an attack (age 70, via flag)
csh crit: Crackodemon hits in 1 tic for 15 (intent)         <- chain takes over
...
26 fallback detections, 120 intent-driven windows
intent t1050: 4 attacks learned (all maps) from 11 hits
```

The handoff between the two paths is exactly as designed, and `(all maps)`
confirms the `StaticEventHandler` fix is holding.

Harness: `E:/tmp/intent_test.ps1`. It uses the parry mod's own range
(`+map PARRYRNG`, `parryrange_melee`), which sets BUDDHA - the right cheat,
because GODMODE zeroes damage and `WorldThingDamaged` only fires on
`realdamage > 0`, so the chain would learn nothing.

---

## 2e. DAMAGE DENIED - the first thing built on the chain's data

Presentation only, at the player's explicit direction: *"maybe not do them, but
use them to be presentational elements."* Nothing acts on this number.

`Counter_Controller.IntentDamage()` returns what the attack a counter just
cancelled would have landed for. **No consumer could produce this before** -
PB decides attack damage inside action functions ZScript cannot read, so "how
bad was the thing you just stopped" had no answer. The chain has one because it
watched the attack land and recorded the real `e.Damage` from
`WorldThingDamaged`.

- Read **before** `initStun`, which clears the intent it just cancelled and can
  destroy the owner outright.
- Accumulated as `denied` / `deniedBest` on `CSH_PlayerScore`.
- Summary cvar **fields 21 and 22**, appended - an older summary simply has no
  row. Readers must keep checking `Size()`.
- Results screen: **DAMAGE DENIED** and **BIGGEST SAVE**, shown only when
  non-zero. The second exists because the total cannot distinguish one
  cyberdemon rocket from thirty zombie punches.

**Receipt.** Same live run, `csh_debug_crits` now prints the learned damage:

```
distinct values for ONE class (Crackodemon): 15, 19, 20, 107, 109
```

One monster, two clearly different attacks - a ~15-20 claw and a ~107-109
heavy. That is `intentKey` separating attacks *within* a class, which is the
post-`A_Jump` identity no static analysis can reach, and it proves `DamageFor`
is populated rather than returning zeros.

---

## 2f. READ THIS BEFORE MOVING `intent.txt` TO THE PARRY MOD

The note below records that the player has ruled counters belong to the parry
mod and the chain is expected to move. **That move will break Arcade Doom's
load unless the interface changes first.**

`core.txt` reads the chain with two casts:

```zscript
Counter_IntentTracker(owner.FindInventory("Counter_IntentTracker"))
Counter_IntentChain(StaticEventHandler.Find("Counter_IntentChain"))
```

A cast to a class name is a **compile-time** reference. While `intent.txt`
lives in this mod that is fine. The moment it moves, those become references to
a foreign class and this mod will not load without the parry mod - the exact
hard-dependency trap `CLAUDE.md` forbids and `tools/audit_dependencies.py`
exists to catch. **Run that audit immediately after any such move; it will
fail, and that failure is the point.**

The cast-free fix, agreed in principle and not yet built: have the tracker
mirror its countdown into **`Inventory.Amount`**, which is readable off the
base `Inventory` pointer that `FindInventory` already returns, with no
reference to the concrete class at all:

```zscript
let t = owner.FindInventory("Counter_IntentTracker");
int tics = t ? t.Amount : 0;          // no cast, no dependency
```

That costs the producer one assignment per tic and makes the chain consumable
by **any** mod, which is the pattern both repos already use for everything else
that crosses the boundary (`csh_intent_tics`, `Parry_Mark`, `Parry_Impact`).
`DamageFor` would need a second channel - a published cvar, or a second item
whose `Amount` carries it - decide that before the move, not after.

---

## 2g. Everything else this session, briefly

- **`AUDIT-GAMEPLAY.md` is new** - the full gameplay-logic audit the player
  asked for. Verdict: the mod is **not** a consumer; twelve things write to the
  world (P1-P12), most on by default. It names what to segregate and in what
  order. Read it before adding anything that touches play.
- **`tools/audit_stale_cvars.py` is new.** CVARINFO cvars are archived, so
  raising a default never reaches anyone who has already launched - it had
  bitten three times. The tool uses git history to tell a *stale default* from
  a *deliberate setting*: a value equal to a default this mod once shipped was
  never chosen; a value matching no default ever was. **24 stale values were
  written back** in the player's `christmas_doom.ini` (backup
  `.bak-20261108-190936`), including the whole grade ladder, which was 2.5-3.5x
  harder than current defaults.
  - **Consequence to remember:** per-map ranks in `csh_score_table` are stored
    as TEXT and par is not stored beside them, so old maps cannot be re-graded.
    SET BEST / SET AVERAGE mix the old and new ladders until those maps are
    replayed.
  - It is **game-aware** (`--game Doom`): a config holds one copy per game and
    `[Heretic.*]` legitimately differs. Reading the wrong section misreads the
    value.
- **`tools/audit_statscreen_bounds.py` is new** - models every results-screen
  text element against the real glyph widths at 7 resolutions, exits 1 on
  overflow. It was confirmed to **fail** on the old geometry before being
  trusted on the new.
- **`csh_debug_tallyart`** now also reports the max FName index and the
  headroom to the intent key's real ceiling. Current: **46898 of 65536, 28%
  margin**. Note the ceiling is 65536, **not** 32767 - keys past 32767 go
  negative, which is harmless, and two classes collide only if their indices
  match modulo 65536.

### Open, in the order I would take them

**Items 1 and 2 shipped on 2026-11-10. Item 3 is still deliberately undone.**

1. ~~**The mastery readout.**~~ **DONE**, and in the PARRY mod rather than
   here, because the chain moved there: `Counter_SelfTest.AttackMastery()`
   sweeps `AllActorClasses` at every `WorldLoaded` and prints
   `countered N of the M attacks this stack can offer`. Built from a runtime
   sweep, never a shipped table, as this item insisted. Measured on the real
   stack: **731 attacks offered, 0 countered** so far, because a counter has
   never been landed in play. `BossCoverage()` is the same shape for bosses:
   **44 bosses, 12 with an attack the chain can name.**
2. ~~**Rare-moment recognition.**~~ **DONE** as the element-pair composite,
   `CSH_ScoreHandler.ElementPair`. It escalates on how many facts were true at
   once — the pair, a parried shot, the victim mid-windup, a boss victim — and
   names no combination anywhere, exactly as this item required.
   **CORRECTION: "bits 14+ of `CSH_ShotState` are free" was wrong.** Bit 14 is
   `CSH_SCOPED` and bit 15 `CSH_ADS` (`hitlocation.txt:39-40`); the first free
   bit was **16**, and 16-18 are now `CSH_RETURNED` / `CSH_PARRYKILL` /
   `CSH_SOULPUNT`. See `../INTEGRATION-HANDOFF.md`.
3. **Section 2's timing indicator**, now that the data is honest. Heed the
   parry mod's conclusion: a *change* reads where a *state* does not. A fourth
   static dial will fail for the old reason even with good data.
   **Still open on purpose.** Edge C went the other way for this reason — it
   makes a parry CHANGE what you can do next (it opens a counter window)
   rather than drawing another number.

### Hazards this session hit

- **Do not `pack.py` while another agent is editing the tree.** Two builds
  shipped broken from a torn snapshot - `intent.txt` packed referencing cvars
  that landed a minute later. **Always re-run `-norun` on the pk3 you just
  wrote**, not on the source directory; under concurrent edits they are not the
  same content.
- **`intent.txt` line numbers drift.** Grep the symbol.
- **Do not reconstruct the player's stack from `roms/*.zdl`** - they are stale
  and describe stacks that cannot load. The real one is in
  `doom-player-stack` memory: PB Staging `11-1-26` + GK `11-1-26` +
  `06-Oct-26` pack. Scripted at `E:/tmp/user_stack.ps1`.
- **`parry_range.pk3` was deleted** and folded into the parry mod as
  `zscript/range.zs` + `maps/PARRYRNG.wad`. It is still in the player's
  launcher list; GZDoom hard-fails on a missing `-file`.

---

## 3. What shipped today

`Addons/GAMEPLAY/joshs_arcade_doom.pk3` — **251 entries, 1,635,333 bytes**
as of 2026-11-08 21:06. The 2026-11-07 build was 246 entries / 1,602,324.
Backups, oldest first: `E:/tmp/joshs_arcade_doom.prev.pk3` (pre-2026-11-08),
`.prev2.pk3`, `.prev3.pk3`.

Verified on the pk3 ITSELF, not the source directory: standalone 0 script
errors, and on PB + `06-Oct-26` pack + GK `11-1-26` only PB's own
`"translation" line 1`. `tools/audit_dependencies.py` clean — 23 files, 77
classes, no compile-time reference to any foreign class.

- **Damage-type colours** — `language.txt` rewritten. PB deals 118 distinct
  spellings; 97 had no colour. Now 0 mismatches against the element pips.
- **Blast** — fifth element (`CSH_EL_BLAST`), CONCUSSED status, FIRESTORM combo.
- **PB hit zones** — `CSH_Zones` reads PB's own locational verdict instead of
  guessing. Gated on the **inflictor descending from `PB_Projectile`**, never on
  the damage-type name (Brutal Doom uses `Head`/`Leg`/`Dick` too, with no
  multiplier behind them).
- **Headshot rebalance** — was x2.13–x2.67 of a body shot by accident; now a
  flat x2.00 via `csh_zone_headbonus` (default 1.5).
- **Damage-source bar chart** on the results screen, from the `styleMap` /
  `styleKills` histogram that was always collected and never shown.
- **Enriched element pips** — damage number and stack bar, gated on measured
  pixel size, dimming when a status stops being refreshed.
- **Champion scoring** — affix + mutation callout, elite tier, results row.
- **Windup light** — ramps amber → white → grey off `IsPerfectWindow()`.
- **Removed:** the Target Spy bridge (only hard dependency in the tree), the
  ring, the bar.

### Third-party files modified

**`Addons/GAMEPLAY/mk-champions[20210309].pk3`** — the only foreign file touched.
Four `if(!e.Thing) return;` guards added to event hooks that dereferenced it
unguarded; PB destroys NaN-position projectiles in its own spawn hook
(`PBHandler.zc:366-372`) and Corruption Cards destroys projectiles it replaces
(`projectileman.zscript:303`), either of which nulls `e.Thing` for the next
handler. Backup: `E:/tmp/mk-champions[20210309].orig.pk3`.

---

## 4. Rules this session established

- **No hard dependencies, enforced.** `tools/audit_dependencies.py` fails the
  build on any compile-time reference to a foreign class. Its engine class list
  is read from `Repos/VkDoom` — a hand-written whitelist produced 7 false
  positives on first run.
- **`Name` comparison is case-INsensitive** (`name.cpp:116` stricmp,
  `superfasthash.cpp:75` tolower). Three files justified a lowercased-String
  pass with the opposite claim.
- **`out` is a reserved word** (parameter modifier), like `states`.
- **Never gate PB-locational behaviour on a damage-type name** — Brutal Doom
  uses the same names for unrelated things.
- **Legibility gates belong in real pixels**, read from `fnt.GetHeight()` and
  the texture's drawn size — not in distance bands. Distance and readable size
  stop tracking wherever a scale clamps.

### Audit tools (all parse their constants from the real files)

```
tools/audit_dependencies.py     hard-dependency check, exits 1 on violation
tools/audit_damagetypes.py      PB vocabulary vs Classify + language.txt
tools/audit_headshot_balance.py damage before/after deferring to PB
tools/audit_pip_legibility.py   pip detail thresholds in real pixels
tools/audit_statscreen_bounds.py results screen overflow, 7 resolutions, exits 1
tools/audit_art_names.py        8-char lump collisions vs path-form art refs
```

---

## 5. Other open items

- ~~`PB Monster Pack 10-02-25` does not compile~~ **CLOSED 2026-11-08.** The
  working pack is `Monster-Pack-LOAD-BEFORE-GK-06-Oct-26.pk3` + its
  `-GK-Patch-LOAD-AFTER-GK-` companion, which is what the player runs, and it
  compiles clean against both the repo checkout and their own PB Staging
  `11-1-26` with GK `11-1-26`. The `26-07-25` pack is not an alternative. Root
  cause is that GK and the monster pack each ship a FORKED copy of PB's
  `zscript/weapons/baseweapon_functions.zsc`, so each build only works against
  the PB it was forked from — match PB and GK by date. Nothing to patch in PB.
- **`csh_windup_lightsize` default raised 72 → 160**, but it is archived, so an
  existing config keeps 72. Set it in the console to see the intended scale.
  **That cvar moved to the PARRY mod** with the counter system; it is declared
  in `../parry/CVARINFO` now, and this note is kept only because the advice
  still applies to anyone reading it here.
- **CLAUDE.md says "Never write to C: — the drive is full, 0 bytes free."**
  Measured again 2026-11-10: **C: has 169 GB free and E: has 74 GB**, so the
  drive the rule sends all scratch TO is the tighter of the two. The rule may
  still be policy — it keeps scratch out of the user's profile — but its
  stated reason is false, and a rules file with a false justification teaches
  the next reader to discount the rest of it. Reworded in all three
  `CLAUDE.md` copies on 2026-11-10 to give the real reason.
- **Nothing in this build has been playtested.** Every threshold, colour and
  timing is arithmetic. Compile and audit prove it loads and that the tables
  agree; they prove nothing about what appears on screen.

---

## The parry and counter work lives next door

`../parry/HANDOFF.md` carries the full state of the parry mod as of
2026-11-08, and most of this session went there. Read it before touching
either mod. The parts that reach back into THIS repo:

- **`csh_classes/intent.txt` is now a `StaticEventHandler`.** It was per-level,
  so everything it learned died on unload and every map began blind. Statics
  still receive the world events it needs (`events.cpp:686`, `:1842`), and the
  lookup moved to `StaticEventHandler.Find`.
- ~~**The counter MECHANIC is still unwired.**~~ **WIRED 2026-11-08, later the
  same day — see section 2d below.** `Counter_Controller` now takes its window
  from the chain and keeps the old `curState` test only as a fallback for
  attacks not yet learned. Measured live: 26 fallback detections, 120
  intent-driven windows.
- **The player has ruled that counters belong to the PARRY mod**, so the chain
  is expected to move there. Coordinate before moving it — two sessions have
  had this file open today.
- **Arcade Doom is a consumer.** The parry mod publishes `Parry_Flash` (the
  catch) and `Parry_Impact` (the outcome - victim, trigger, element, and flags
  for returned-to-sender / boss / kill / soul / perfect). Match them by NAME;
  a literal cast to a class from the other mod makes this one fail to load
  without it.
- **`tools/__pycache__/*.pyc` is staged** and should not be committed.

---

## 6. The doom-engine audit, resolved (2026-11-08, late)

The skill's five-pass audit over this mod, the parry mod and the intent chain.
Every item below is closed, with the receipt.

| Finding | Resolution |
|---|---|
| **P1** `players[consoleplayer]` in play scope, `intent.txt` TryCue | fixed in-session: loops `playeringame[]`, sight check last |
| **P1** same in `parry.zs` GlowTell — it SPAWNS auras | loops players, plus a per-tic dedupe (`glowedThisTic`) because the aura is deliberately respawned every other tic and two players would have doubled the additive brightness on one shot |
| **P2** intent key packed sprite into 11 bits | replaced with an FNV-1a hash over the full class/sprite/frame. Measured on PB + Oct-26 pack + GK: **18,431 attack states walked, 3,451 distinct positions, 0 hash collisions** |
| **P2** `csh_intent_tics` was archived | `nosave noarchive`. `nosave` sets only `CVAR_CONFIG_ONLY` and leaves `CVAR_ARCHIVE` on (`c_cvars.h:75`), so a per-tic value was landing in the ini |
| **P3** `Counter_IntentCue` aged through a freeze | `isFrozen()` guard before `age++` — it still follows the monster, it just stops fading during slowmo and Bullet Time X |
| **P3** duplicate `csh/parry` in `sndinfo.txt` | removed |
| **P3** art referenced by bare name would break | `tools/audit_art_names.py` + a CLAUDE.md prohibition. 96 graphics, 7 colliding 8-char lump groups, 118 path-form references, 0 bare |

**Not done, deliberately:** folding `Counter_IntentTracker` into `csh_Brain` to halve
per-monster `DoEffect` calls. It is only correct if the chain STAYS in this mod,
and that is the open decision.

**Verified clean, so the absence means something:** the `chain` field on every
tracker is nulled across save/load (static handlers carry `OF_Transient` while
registered, `events.cpp:337`) and both readers re-derive it, so it self-heals;
`CheckSight` in TryCue is bounded to `csh_counter_window` tics per attack per
nearby monster by the two tests in front of it; both mods load on their declared
minimums (arcade on GZDoom 4.12.2, parry on 4.14.0, both exit 57).

**pk3tool.py's 7 errors on the shipped pk3 are false positives** *given* the
path-form rule above — real truncation, no reader. Do not rename 48 files over
them; `audit_art_names.py` is the check that actually matters.

**Also fixed:** `audit_statscreen_bounds.py` exited 1 on every run because it
inserted `E:/tmp/pylibs` ahead of a working Pillow and got a half-installed one
(`cannot import name _imaging`). It now prefers the interpreter's own Pillow. A
build gate that always fails is a gate nobody reads.

### The cvar constraint, measured

Two facts that settle how `intent.txt` can move, both measured rather than
reasoned:

```
foreign cvar read, standalone   exit 127  Unknown identifier 'pb_usemodernblood'
same, with PB loaded            exit 57
two mods declaring one cvar     exit 127  cvar 'csh_dup_test' already exists
                                          "Execution could not continue."
```

So a bare cvar identifier is a hard dependency exactly like a class literal, and
a cvar has exactly **one owner**. That — not the class cast in §2f — is the real
blocker on moving the chain, and `tools/audit_dependencies.py` now checks it
(237 cvars declared here, 833 engine cvars read from the port source; proven to
fail on both an undeclared name and a foreign one).

**The `Name`→`int` fear in the parry mod's §9 is disproven:** the exact `KeyFor`
expression compiles clean at `version "4.12"`, `"4.14"` and `"5.0"` on UZDoom
5.0.3, as does `Map<Name, int>`. The version header is not an obstacle to the
move.

---

# 2026-11-09 — counters, the telegraph, and the move corpus

**Nothing below has been compiled.** The engine was reserved all session for
the attack-data sweep. `-norun` is step one, and run it from `E:\M.Doom` —
relative paths fail silently elsewhere and exit 127, which looks exactly like
a script error.

Note this mod has **concurrent edits from the sim agent** (`csh_attacks.txt`,
`commit.txt`, `hitlocation.txt`, `score.txt`, `csh_projectiles.txt`,
`mapinfo.txt`, `sndinfo.txt`, `zscript.txt`). Compile this mod alone before
the full stack so a failure can be attributed.

## The counter telegraph was rebuilt

**The defect:** `core.txt`'s intent branch was `if(cueOn) EndCue()` — the
windup light was torn down the moment the chain learned an attack, leaving
`Counter_IntentCue` as the only tell. That flare is bounded by
`csh_counter_reach` (160) and `CheckSight`, so anything shooting from across a
room had an open counter window and **nothing on screen saying so**. Measured:
a range session logged 433 countdowns and `cues 0`, because the range bands
are at 128/256/384 units. Learning an attack removed its telegraph.

`UpdateCue` now ramps off `IntentTics()` where there is a countdown and the
old forward clock otherwise, and the intent branch *starts* the light. The
flare and the light are different statements: the light is "a blow is coming,
here is how close", the flare is "counter NOW, you are in range to".

**`csh_counter_style`** — six styles, because the right one is taste:
0 off · 1 light · 2 fullbright flash · 3 rhythm · 4 light+rhythm (default) ·
5 pulse+rhythm.

The rhythm is the part worth trying first. Three beats keyed to the countdown
— window opening, midpoint, band — and because the countdown is linear the
gaps close on their own, so it accelerates without anything timing it. A
fourth sound fires **only** when the band opened, was announced, and was not
taken, so a miss is audible as a miss. Three sounds synthesised by
`tools/make_sounds.py` (stdlib, deterministic, verified byte-identical on
regeneration) with `$limit` so a crowd cannot stack them.

**`csh_counter_window` 8 → 14**, and the number is arithmetic: reaction to a
visual cue is ~9 tics, `csh_counter_perfect` is a 4-tic band, so a cue must
arrive ≥13 tics out to be actionable. At 8 you had to already be swinging.
**An existing config keeps its archived 8 and does not get this.**

## The move corpus

`csh_attacks.txt` is now **1453 rows, 194 classes, 13 fields**. The loader
(`LoadTable`, sim agent's work) already honours the three constraints: no
keys in the file, `sprite` verified against `CSH_TallyArt.FromState` with a
`tableDrift` counter, and `index` clamped before walking because `NextState`
can cycle (`d_dehacked.cpp:585`).

Added on top of it this session — **the move's name reaches other systems**:

* `leadMove` map on `Counter_IntentChain`, keyed like `leadTics`.
* `MoveFor(key)` on the chain; `IntentMove()` on `Counter_Controller`.
* `Offer()` carries the name with the countdown, so a reader gets both from
  one tic's snapshot.
* **`csh_intent_move`** published beside `csh_intent_tics` — any mod can read
  the name of the soonest incoming attack with `CVar.FindCVar`, no dependency
  either way.
* The counter debug line names the move instead of printing `(intent)`.

Empty means unnamed and callers **must** branch on it: a move learned by being
hit has no name, because the chain sees a `State` and never the label it was
reached through. A blank callout is worse than no callout.

### What the corpus makes possible, not yet built

* **Callouts** — `CSH_Feedback` already draws timed callouts. "COUNTERED —
  IMP BALL" instead of "PERFECT".
* **Scoring that means something.** A counter is flat today —
  `csh_val_critical` 120, `csh_val_perfect` 250 — whether you beat a 4-tic jab
  or a 40-tic wind-up. `lead` is the difficulty weight that fixes it.
* **The heavy-attack tell.** Six telegraph styles all say "a blow is coming".
  `dmg_max` is what lets one say *which* — the red-kanji moment.
* **Telegraph colour** from `damagetype`, through `CSH_Elements.Classify`.
* **`pfactor` `-` means the attack cannot hurt the player at all.** Those
  probably should not open a counter window, or at least should not warn.
  Unexamined.

### Two cautions on the corpus

* `lead` is **tics-to-next-hit, not authored windup**. For driving a window
  that is correct and conservative. For *displaying* "this is a slow heavy
  attack" it is the wrong number — the schema's own example has
  `aracnorbqueengk missile` at 24 tics authored against 1 measured, because
  the monster is still volleying. A difficulty weight built on `lead` would
  mis-rank every volleying monster.
* `dmg_med` is what the **player takes**, measured at skill 3 against a
  4000 HP dummy. Fine for ranking moves against each other; not a number to
  show someone as "this hits for 47".

## Also this session

* `intentTics` now clears on a transition to an unknown state — "the monster
  changed its mind" existed in the comment but not the code, so a flinched
  monster kept an open counter window for up to 45 tics.
* `Counter_IntentTracker.TryCue` loops `playeringame[]` instead of branching an
  `Actor.Spawn` on `consoleplayer` — that is a playsim divergence, the defect
  PB's own PR #1498 was opened for.
* `KeyFor` is FNV-1a, not a bit-pack. The pack needed 16 bits of class index +
  13 of sprite + 5 of frame = 34, so it masked the sprite to 11 and aliased
  **275 of 443** countkill monsters. Measured after: 18431 attack states
  walked, 3451 distinct positions, **0 hash collisions**.
* `AUDIT-GAMEPLAY.md` no longer ships inside the pk3.

## Unverified in play

The telegraph styles and their sounds, `csh_counter_window 14`, the
`intentTics` clear, the move names, the `playeringame[]` loop. Only the key
hash is verified, because it is measurable without playing.

**Test with `buddha`, never `god`.** `P_DamageMobj` returns at
`p_interaction.cpp:1318-1326` for `CF_GODMODE` *before* `WorldThingDamaged` is
raised, so under god the chain learns nothing and every window falls back to
the state test — 41 of 41 openings read "via flag" across two sessions before
this was noticed.

---

# 2026-11-09, later — the counter system left, and PB's share is still not applied

## What left this mod

`Counter_Controller`, the whole intent chain, the two counter delayers,
`csh_attacks.txt`, `csh_projectiles.txt`, 31 cvars and 111 menu lines are now in
the PARRY mod. `core.txt` went 1353 -> 738 lines and `csh_Brain` no longer does
anything during a hit except read one int.

The contract is a VERDICT, never inputs: `Counter_Controller.args[0]` is
0/1/2 and `args[1]` is the denied damage. `csh_Brain.CounterVerdict()` resolves
the class by NAME and reads base-class ints off the `Inventory` pointer, so this
mod loads with the counter system absent — proven by compiling it alone.

New here: `csh_counter_amp` / `csh_counter_amp_perfect` (default **1.0**, and that
is load-bearing: an existing config holds `csh_critical_factor = 2.0` which now
lives in the counter system under the same name, so an amp above 1.0 would make
it 3.2 silently) and `csh_commit_debug`, because the commit layer's readout used
to ride on the chain's `csh_intent_debug`.

**One counter per tic** is now enforced by `lastCounterTic` on `csh_Brain`. It
used to come for free from `isStunned` flipping inside the hit; that state belongs
to the counter system now and is not ours to read. Without it a shotgun would
score the same counter once per pellet.

## PB's scaling: measured, reported, STILL NOT APPLIED

Traced end to end. `csh_PBScale` is registered and does run, but its complete
consumer set is three call sites and **none of them change a number the player
sees**:

* `csh_Brain.ModifyDamage` -> `sc.NotePBShare(...)` (`core.txt:648-654`) — feeds
  `pbHits`/`pbSum`/`pbMax` in `score.txt:1330-1337`, which are read in exactly
  one place: the `csh_showstats` console readout (`score.txt:2226-2235`).
* two diagnostic printouts (`selftest.txt:86-126`, `pbscale.txt:297/326`).

The displayed multiplier is computed at **`core.txt:656-658`** from `bonus`
alone, formatted at **`feedback.txt:865`** (`fx.tagMult = "X%.1f"`). **PB's share
is not in it.** So the GROUND-TRUTH bug is still live: the figure on screen is
this mod's own contribution, not what the player experienced.

There IS a partial mitigation predating the corpus, at `core.txt:464`:
`if(pbHead) factor = max(1.0, csh_zone_headbonus);` — where PB labelled the hit
`Head`, this mod's species-guess `headScale` is REPLACED rather than multiplied.
The double-dip is reduced, not removed: `csh_zone_headbonus` 1.5 still multiplies
damage PB had already roughly doubled.

### Two defects found while tracing — BOTH CLOSED 2026-11-10

> Heading was stale: #2 was fixed and #1 turns out not to be a defect. The
> original text of each is kept below for its reasoning.

**#1 is NOT a defect.** The claim is that `PBShare` "overstates by the damage
factor" because `ApplyDamageFactor` runs at `p_interaction.cpp:1201`, after
our `ModifyDamage` at `:1197`. The ordering is right; the conclusion is not.
Check the arithmetic:

```
actual damage  = truedamage x zm (PB's zone) x capped (ours) x df (engine, after us)
displayed mult = capped x pbShare
               = capped x zm x df          <- the same product
```

The figure annotates the multiplier the player EXPERIENCES, not the damage as
it stands at that instant, so including a factor the engine is about to apply
is correct. `core.txt:919` passes `capped * pbShare` for exactly this reason.

Worth noting it was only made correct by the double-pass fix: while the
composition ran twice the actual damage carried `capped` squared, so the
display *understated* by one factor of `capped` — the opposite of what this
entry claimed.

One real omission remains, and it is small: `source->DamageMultiply`
(`p_interaction.cpp:1186`) is not in the displayed figure. It is 1.0 unless a
powerup changes it, in which case the display understates.


1. **`PBShare` overstates by the damage factor.** It returns
   `zoneMult * ApplyDamageFactor` (`pbscale.txt:275-285`), but PB pre-applies only
   `GetModifiedDamage` (`MathNMixins.zsc:513`). The engine applies
   `ApplyDamageFactor` later, inside `DamageMobj` at
   `p_interaction.cpp:1183` — i.e. AFTER `csh_Brain.ModifyDamage` has run. The
   `df` term is not yet in the figure being annotated.
2. **This mod's `ModifyDamage` probably runs TWICE per PB bullet hit.**
   `csh_Brain` is an `Inventory`, so `GetModifiedDamage` reaches it; PB calls that
   itself at `MathNMixins.zsc:513` and `DamageMobj` calls it again at
   `p_interaction.cpp:1179`, with flags `0` at `BulletProjectile.zsc:72` so
   neither `DMG_NO_ENHANCE` nor `DMG_NO_PROTECT` suppresses it. The
   `csh_HeadshotDelayer` damping at `core.txt:468-469` softens but does not
   prevent a second application of the bonus.
   **CONFIRMED IN PLAY, 2026-11-09.** `csh_debug_passes 1` counts passive
   passes per monster per tic and prints only when the count exceeds 1. Live on
   the real stack: **30 occurrences, every one "pass 2 this tic", never 3.**
   Samples: `PB_ZombieManGK: pass 2, type None, dmg 27`,
   `PB_FreshHorrorspawnGK: pass 2, type None, dmg 43`. (`type None` is itself
   the torso/low-torso case - PB relabels only four zones of six.)

   Because `newdamage` is an ALIAS for the running damage - GetModifiedDamage
   passes `&damage` (`p_mobj.cpp:7657`) - the second pass sees the figure the
   first pass already multiplied, and multiplies it AGAIN. Every bonus this mod
   **FIXED 2026-11-10, and the premise this was parked on was wrong.**

   The reason given for not fixing it — "both share inflictor and tic" — is
   true but not the obstacle it looks like. **PB's bullets are real actors**:
   `PB_Projectile : FastProjectile`, one per pellet
   (`BulletProjectile.zsc:1`). So the inflictor is unique PER PELLET, and the
   same inflictor twice on one tic with one damage type is the engine's second
   call and never the next pellet. That is the discriminator this entry says
   does not exist.

   The first call is load-bearing rather than a query, which is what makes it
   a squaring and not a harmless duplicate: `GetLimbDamage` ends
   `scaledDamage = victim.GetModifiedDamage(...)` and **returns that value**
   (`MathNMixins.zsc:511-512`), which `Handle_MissileHit` hands straight to
   `DamageMobj`; `P_DamageMobj` then calls `GetModifiedDamage` again at
   `p_interaction.cpp:1197`, gated only on `DMG_NO_PROTECT`, which PB does not
   set (it passes flags `0`).

   `csh_Brain` now keys on `(inflictor, tic, damageType)` and returns on the
   repeat without touching anything — no second multiply, no second element
   stack. `damageType` is in the key so a projectile that damages on impact
   AND explodes on the same tic keeps both, since PB relabels the impact to
   the hit ZONE and the blast arrives as its own type.

   **What it was costing, computed at the shipped defaults**
   (`E:\tmp\double_pass_sim.py`): the multiplier was applied to its own
   output, so the effective figure was `capped²`.

   | shot | was | correct | inflation |
   |---|---|---|---|
   | body shot, point blank | x1.69 | x1.30 | 1.30x |
   | airshot, point blank | x3.53 | x1.88 | 1.88x |
   | headshot, long range, airborne | x5.04 | x2.53 | 1.99x |
   | **backstab** | **x63.26** | **x7.95** | **7.95x** |

   A backstab reached **x65 against the x12 cap the sliders are tuned
   against** — the clamp was being squared too, so the real ceiling was 144.
   That is the scaling confusion `AUDIT-SCALING.md` could not account for.
   Headshots were already half-protected by `csh_headshot_stackfactor`, which
   is why a headshot was the wrong thing to probe with.

   **Measured live, A/B, on the real stack.** `E:\tmp\dblpass` fires real PB
   bullets with the player as their source — a bullet is an ordinary actor and
   `target` is what `DamageMobj` reports as `source`, so an unattended probe
   CAN produce player hits, which this file assumed it could not.
   `E:\tmp\dblpass_run.ps1 -Mode pk3|src`:

   ```
   MODE=pk3 (no fix)   hits=396  pass2_lines=406  suppressed=0    modal dmg 18
   MODE=src (fixed)    hits=384  pass2_lines=386  suppressed=386  modal dmg 14
   ```

   **Every second call caught — 386 of 386 — none missed, none over-caught**,
   and damage per hit fell 18 to 14, a ratio of 1.286 against the 1.3015 the
   arithmetic predicts for one application at point blank. Prediction and
   measurement agree to integer rounding.

   **Scoring was NOT doubled** and never was: `burstFlags` already absorbs the
   second pass (`core.txt:838-843`), so `freshFlags` is 0 on it and `AwardShot`
   returns before awarding. Element STACKS were doubled, because `ApplyElement`
   runs before that gate — `csh_elem_threshold 3` was reached in 2 hits.

   **The balance consequence is yours, not fixed here.** Every bonus now lands
   once, so every tuned slider does roughly what its number says for the first
   time. Damage will feel lower, most of all on backstabs. The sliders were
   tuned against the squared behaviour, so they may want rescaling — that is a
   play decision, and the correctness fix should not pre-empt it.

---

---

> **Cross-mod work is in `../INTEGRATION-HANDOFF.md`** (2026-11-10): what this
> mod consumes from the parry/counter mod and a surveyed cleanup list covering
> both trees. Read it before touching the verdict channel or anything else that
> crosses the boundary.
>
> **Read its START HERE block first**: it carries the verified state, the two
> decisions still waiting on you, and six places where that document predicted
> something that turned out to be wrong. The performance/organisation audit is
> in `AUDIT-PERF.md` beside this file.
>
> All three parry edges are consumed now. `Parry_Impact` arrives in
> `CSH_ScoreHandler.ParryImpact` and scores `CSH_RETURNED` / `CSH_PARRYKILL` /
> `CSH_SOULPUNT` — bits 16-18, because 14 and 15 are the magnification tiers.
> The wire numbers are copied into `CSH_ParryOutcome`, deliberately: naming the
> other mod's class would be a compile-time link to an optional dependency.
>
> The verdict channel is now `Counter_Controller`, read by name in
> `csh_Brain.CounterVerdict()`. That literal is the whole contract and breaks
> silently — the live probe's `verdict: channel up` is how you check it.
>
> Part 3 of that file is **what can now be ADDED** — including why the combo
> grammar is the wrong shape post-integration, and one combo that may already
> be firing unnamed.
