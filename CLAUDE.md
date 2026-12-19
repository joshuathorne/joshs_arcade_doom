# Josh's Arcade Doom: working rules

Architecture, hooks, state and open items: [AGENTS.md](AGENTS.md). Player-facing behavior: [README.md](README.md).

Sections Pre-implementation gate through Working principles are shared by the CLAUDE.md files of `joshs_arcade_doom`, `meteor_smash`, `parry`, `pda`, `satans_recall` and `thermal`; change them in all six.

## Pre-implementation gate

Read the source before hooking any engine API, damage type, actor field, event, cvar, menu class or another mod's class. Cite it in the comment: engine sources by file:line, mod sources by file and symbol.

| Source | Location (under `E:/M.Doom`) |
|---|---|
| Engine ZScript and C++ | `Repos/VkDoom`, `Repos/gzdoom-rt` |
| Project Brutality | `Repos/Project_Brutality` |
| GloryKills | `Repos/glorykills` (damage-type table in its `AGENTS.md`) |
| The player's engine: shipped ZScript, MENUDEF and strings; option rows differ from the repos | `Source Ports/UZDoom 5.0.3/uzdoom.pk3` |
| Shipped builds, which can differ from the repos | `Addons/GAMEPLAY/*.pk3` |
| Other mods in this tree | `Addons/CUSTOM/<mod>` |

Both engine repos approximate UZDoom 5.0.3 and lack its own APIs, such as `AllEpisodes`/`AllSkills`.

Skip the gate only for edits confined to this mod's own logic that touch no engine or cross-mod surface.

Behavior the name does not predict:

- `WorldThingDied` sets only `Thing` and `Inflictor`; `e.DamageType` is always empty there (`events.cpp:1756-1767`).
- A bullet puff spawns at `trace.HitPos`, on the hitbox cylinder (VkDoom `p_map.cpp:4906-4927`).
- `A_Die` passes a null source and inflictor (VkDoom `actor.zs:1061-1064`).
- PB's acid damage type is `Disintegrate` (`Repos/Project_Brutality`).

## Post-implementation gate

A clean compile proves only that the archive loads. Ship every change with one of these proofs, stated to the user:

1. Citation: the source line that settles the behavior.
2. Measurement: numbers from a script or a live run, with a control.
3. Readout: a debug cvar that prints what the code sees. Add one whenever a feature depends on another mod's data.

With none of the three, report the feature as unverified.

Verify the edit landed:

- Assert each replacement anchor exists before replacing.
- After patching, grep for what you added and for what you removed.
- After a structural edit, check brace balance and the file head.
- Report success only from a script that can fail.

## Compile loop

Run from `E:/M.Doom`; relative paths resolve only there.

```bash
"Source Ports/UZDoom 5.0.3/uzdoom.exe" -iwad "Source Ports/DOOM2.WAD" \
  -file "Addons/CUSTOM/<mod>" -norun -nosound -config "E:/tmp/scratch.ini" -stdout
```

- Exit 1337 is clean (`d_main.cpp:3571`); the shell sees its low byte, 57. Exit 127 is script errors, with file and line.
- A mod directory loads directly; iterate without packing. Standalone baseline: 0 errors.
- Then compile a profile: `bash E:/tmp/zdl_compile.sh "roms/<profile>.zdl" E:/tmp/<name>.log [Addons/CUSTOM/<mod> ...]`. Each mod directory takes its pk3's place in the load order. It prints the exit code, the script errors outside the baseline, and the log's tail on an unclean exit.
- Stack baseline: 9 script errors and 5 warnings from other archives (8 in `droplets_1.3.1.pk3:decorate.txt`, 1 PB `"translation" line 1`). Treat any other error as caused by the edit.
- `-norun` never fires `WorldLoaded`. Anything that draws or self-tests needs a live run.

## Prohibitions

ZScript:

- Never use a reserved word as a variable or method name. Keywords match case-insensitively: `Case()`, `States`, `Class`, `Const`, `Replaces`, `until`, `Play()`, `Extend()` and a local `stop`, `play` or `map` break the parse (measured).
- Never assign to a variable named after a type (`name`, `color`, `sound`, `state`, `vector2`, `class`). `name = x;` parses as a declaration and fails with `Unexpected '='`; declaring and reading it compile clean.
- Never give a method and a field, or a local and a `static const` array, names that differ only in case. The error points at the other declaration.
- Never read a `static const` array inside a `static` function; it fails with `Unknown identifier` or `Numeric type expected`. Use a `switch` that returns each element.
- Qualify every `static` in a non-Actor class: `clearscope static` for pure helpers, `play static` for anything that spawns or touches handlers. ui scope reads play state and never writes it.
- Never pass a runtime-chosen label to `FindState`; a `StateLabel` resolves at compile time. Use `FindStateByString` (`actor.zs:823-824`).
- Never push into another class's `Array<>` field. Add a static push helper to the owning class.
- Register every `EventHandler` in the mod's MAPINFO `AddEventHandlers`; an unregistered one compiles clean and never runs.
- Null-check `player.ReadyWeapon` and every other pointer before dereferencing.
- Bounds-check every array index derived from a cvar; the console can set any value and an out-of-range read aborts the VM.
- Return "missing" and "legitimately zero" as distinct values on any path a caller branches on.

Cross-mod:

- Never name another mod's class in ZScript, as a cast or as `FindInventory("Literal")`; a literal converts to `class<Inventory>` at compile time (`actor.zs:921`) and the mod then fails to load without it. Hold the name in a variable, resolve it at runtime, or go through a cvar or `ServiceIterator.Find` (`engine/service.zs:129-135`).
- Reference art and sounds by full path with extension. A bare name resolves through the 8-character lump name and can hit another file (`filesystem.cpp:114-172`); a name containing `/` bypasses truncation (`texturemanager.cpp:244-250`). A `Patch` line in `TEXTURES` takes a bare lump name.
- Never edit generated assets. Edit the generator in `tools/` and rerun it.

Cvars and config:

- Never modify `Game_Config/project_brutality.ini` without telling the user. It is the player's live config; the engine rewrites it on exit, so check `Get-Process uzdoom` first and keep a backup.
- Rename a cvar in one pass: grep `^oldname` in `Game_Config/project_brutality.ini` and migrate the key, then grep every archive in the tree, pk3s included, for `FindCVar('oldname')`. A cross-archive `FindCVar` is a string no compiler checks; the reader gets null (`pda_watching`, declared by the PDA, read by `joshs_arcade_doom/csh_classes/feedback.txt`).

Environment:

- No git actions unless asked.
- Scratch goes to `E:/tmp`; never write to `C:`. Python tools live in `E:/tmp/pylibs`. Run Python from a cwd other than `E:/tmp`, where `inspect.py` shadows the stdlib.

## Working principles

- Keep no shims, aliases, dead re-exports or `// removed` markers. Delete every trace of a removed thing, and delete dead code when you touch it.
- Comments are short, present tense and instructive: state what the code is, and cite the source for a non-obvious reason.
- Fix every pre-existing bug you find.
- Finish whatever you touch; ship no temporary fix.
- Tune in cvars: every tunable number lives once in `cvarinfo.txt`. A hardcoded balance number or a literal fallback beside a cvar read is a defect.
- A player setting is whether a feature runs, where it sits on screen, how loud it is, and which reward the player picks; it gets a menu entry. Every other number is a design constant and stays out of the menu. `joshs_arcade_doom/tools/audit_dials.py` enforces the split both ways.
- Express player-facing values in player terms: seconds (35 tics = 1 s), percent, map units with a sense of scale.
- Player copy (menu help, notices, SKILLS pages, ARMORY notes) is the fewest plain words: what a thing does and when, the exact rule, `Label: effect` lines, plain category nouns. No chat, no cleverness, no explaining what players know. The PDA's own SKILLS pages are the template (`pda/pda_classes/screens/pdapages.txt`).
- A move that takes more than one input is a MOVE row (`pda_themes/docs/skills.md`, Moves): `Slide=Run + [+crouch]`, `Super kick=Run + [+crouch] -> [+altattack]`. A word is a control with no key of its own (Run, which Always Run may hold), `[command]` the player's keys for it; `+` held together, `->` then, `,` the next press of a series.
- Treat presentation feedback ("unreadable", "too noisy") as a defect report; look for the cause in layout or effect caps before changing sizes or colors.
- Re-measure a cataloged number before relying on it.

## Arcade prohibitions

Engine and scope:

- Use no API newer than GZDoom 4.12.2, the oldest port that loads this mod (measured). Keep `version "4.12"` in `zscript.txt`. `WorldHitscanFired` and `CVar.SaveConfig` are 4.14+ and fail the load on 4.12.2/4.13.1 (measured; `csh_classes/store.txt`). `tools/port_matrix.ps1` finds the minimum engine version.
- Reach a newer API, such as `Wads.GetLumpContainer`, only through `CSH_EngineCaps` (`csh_classes/engine/caps.txt`), which selects the gated native call or its 4.12 equivalent. Gate rules: `../pda/CLAUDE.md`, Engine requirement. Run `../pda/tools/audit_enginetier.py <this mod>` after editing it, and `../pda/tools/engine_matrix.py <this mod>` before adopting a new engine.
- Never use `InStateSequence` as an is-attacking test; it walks only states adjacent in memory and flickers on `goto`/`A_Jump` attacks (`p_mobj.cpp:469`).
- Never call `GetMissileDamage`; a `DamageFunction` consumes playsim RNG (`p_mobj.cpp:3274-3305`).
- Roll gameplay RNG only in play-scope gameplay code (`Cancel_Controller.ModifyDamage`, `random[CshGroin]`). Self-tests call the `clearscope static` helpers (`CancelRoute`, `GroinTakes`) and roll nothing.
- Initialize an int field in `AttachToOwner` when 0 is a valid enum value or index (`csh_Brain.AttachToOwner` sets `finisherKind = CSH_FIN_NONE`).
- Never name a class after a cvar, or a local `out`; identifiers are case-insensitive (`CSH_TitleCard` beside `csh_mapcard`, `CSH_Diagnostics` beside `csh_selftest`). `tools/audit_name_collisions.py` checks members.

Dependencies:

- Name no PDA class; the arcade loads without the PDA (`tools/audit_dependencies.py`). The PDA reads the arcade through cvars and `CSH_RosterService`.
- `csh_classes/replay.txt` reaches Satan's Recall only through `ServiceIterator.Find("SatansRecall")`. It supplies points (chain tier, damage burst) that count when they land inside the moment that mod picks; whether a replay plays, its framing, timing and hero belong to that mod.
- `csh_classes/partners.txt` hears Meteor Smash and Cook Grenades through the Services they notify; a listener carries the notifying mod's word in its class name (`CSH_MeteorSmashListener`, `CSH_CookGrenadesListener`). Contracts: AGENTS.md, Cross-mod contracts.
- Forced damage (`DMG_FORCED`, `'Massacre'`) scores nothing and never advances the chain, so a probe cannot exercise a chain trigger. Use a live run with `csh_replay_debug 1`.

Vendored code and assets:

- Never modify `csh_classes/SBS/`, comments included; it is Lewisk3's library and diffs clean against upstream.
- Space HUD lines with `Adv(fnt, scale)` and draw text with `Label()` (`csh_classes/score_hud.zsc`); constant advances overlap when the font changes.
- Draw icons from Font Awesome geometry through `tools/make_icons.py`. `credits.txt` carries the attribution and ships while the icons do.
- Preserve each file's line endings. Some files are CRLF (`records.txt`, `threat.txt`, `SBS/*.zsc`, `compat/*.txt` among them); check with `tr -dc '\r' < f | wc -c` before patching.

Numbers and cvars:

- Keep every cvar in the root `cvarinfo.txt`; a CVARINFO in a subdirectory of a directory-loaded mod is not read (`tools/split_cvars.py` docstring).
- Declare every cvar the mod writes at runtime `nosave`; a `server` cvar's whole value is resent on each change and overflowing `MAX_MSGLEN` 14000 is fatal (`csh_classes/store.txt` header).
- Keep measured tables and chosen numbers in separate files. Measured: `csh_pbscale.txt`, `csh_attacks.txt`, `csh_projectiles.txt`. Chosen: `cvarinfo.txt`.
- Regenerate `csh_attacks.txt` with `Addons/CUSTOM/intent_sim/make_table.py`; never edit its rows. `intent_sim` stays a separate mod because a duplicate cvar declaration across loaded CVARINFO lumps fails the load: every CVARINFO lump is parsed (VkDoom `d_main.cpp:1639`) and "cvar '%s' already exists" is a `ScriptError` (VkDoom `d_main.cpp:1741`).
- Renaming the `csh_` prefix migrates 161 keys in `Game_Config/project_brutality.ini` (measured) and the `csh_` cvars parry declares (`tools/audit_csh_owner.py`).

## Build and pack

Run from `E:/M.Doom`. `A=Addons/CUSTOM/joshs_arcade_doom`.

| Step | Command |
|---|---|
| Compile alone | the Compile loop command with `-file $A`; `bash E:/tmp/arc_compile.sh` runs it under Doom II, Hexen and Heretic, then BlooM and PB+GK (`quick` stops after Heretic) |
| Compile with the developer module | `-file $A Addons/CUSTOM/joshs_arcade_doom_dev` in the compile loop command |
| Pack the shipped build | `python $A/tools/pack.py $A Addons/GAMEPLAY/joshs_arcade_doom.pk3` |
| Regenerate cvar defaults | `python $A/tools/make_defaults.py` |
| Rebuild the ACS mode readers | `python $A/tools/make_acs.py` |
| Regenerate art or sound | `PYTHONPATH=E:/tmp/pylibs python $A/tools/make_<name>.py` |
| Check the minimum engine version | `powershell -File $A/tools/port_matrix.ps1` |
| Check every supported engine and the compile gate | `python Addons/CUSTOM/pda/tools/engine_matrix.py $A`, with `--before` or `--after Addons/CUSTOM/pda` for the pair |

- The launcher stack loads `Addons/GAMEPLAY/joshs_arcade_doom.pk3`; a source edit reaches play only after a repack.
- `pack.py` skips `.git`, `tools`, `__pycache__`, `.ruff_cache`, `.gitignore`, `.gitattributes` and every `.md` except `README.md`, then prints entry counts.
- `make_defaults.py` writes `../joshs_arcade_doom_dev/csh_defaults.txt`, which `netevent csh_report` diffs live values against. Rerun it after any default changes.
- `make_acs.py` compiles `tools/acs/csh_modes.acs` to `acs/CSHMODES.o` and checks all seven `CSH_RD_*` scripts.
- Generators: `make_callouts`, `make_comic`, `make_font` and `make_themeart` (each `--set ghost`, `--set facet` or `--set praetor` for the arcade's own themes, drawn by its renderers in `tools/themes/`; `--set <set> --root ../arcade_themes` draws a theme module's set through its renderer, `../arcade_themes/tools/themes/<set>.py`), `make_bloom_names`, `make_game_names`, `make_icons`, `make_sounds`, `make_stings`, `make_species`, `make_iwadnames`. The ARMORY's weapon crops, weapon models and equipment generators live in `../pda/tools/`. `make_font` and `make_icons` render through the PDA's tools and write only here. The theme sets need numpy and scipy: `C:/Users/e-bla/miniconda3/envs/computer/python.exe`. Pillow, Font Awesome and miniaudio install with `pip install --target E:/tmp/pylibs`.

## Developer module

`Addons/CUSTOM/joshs_arcade_doom_dev` holds the arcade's developer tooling and ships in no pk3:

| Tool | Use |
|---|---|
| Self-test | `csh_selftest 1` (next map) or `2` (every map); findings in `csh_selftest_result` and the console |
| Stack report | `netevent csh_report` (alias `csh_stackreport`); diffs live cvars against its `csh_defaults.txt` |
| Loadout probe | `csh_loadoutprobe`; `csh_loadout_verbose` lists unchanged items too |
| Comic test | `csh_comictest` raises a comic word on the nearest monster ahead |
| Tally-art sweep | `csh_debug_tallyart` 1 or 2, at each fresh map |
| pbscale check | `csh_intent_debug`, at the session's first map |

- Load it after the arcade in every proof run that reads one of these: `-file $A Addons/CUSTOM/joshs_arcade_doom_dev`, then the PDA.
- The module names arcade classes and cvars; the arcade names none of the module's and compiles without it. After editing either, compile the arcade alone and with the module.
- Its handler `CSH_DevTools` is a `StaticEventHandler`, so a savegame stores none of its classes.
- A readout the module needs reads a public member of an arcade class; add the member to the arcade, the readout to the module.

## Audits

Run each as `python $A/tools/<script>` from `E:/M.Doom`. Exit 1 is a violation unless noted.

| Script | Enforces |
|---|---|
| `audit_dials.py` | The menu names exactly the `PLAYER` set (hand-listed in the script), each archived; no design constant, ghost cvar or `noarchive` cvar in the menu |
| `audit_dependencies.py [MOD_DIR]` | No compile-time reference to a foreign class, PDA and developer module included; no undeclared cvar. With `Addons/CUSTOM/joshs_arcade_doom_dev`, the module may name only the arcade's classes and cvars |
| `audit_name_collisions.py` | No case-insensitive member collision across a class chain; no keyword or type name as an identifier |
| `audit_art_names.py` | No truncated or colliding graphic referenced by bare name |
| `audit_store.py` | Every cvar the mod writes at runtime is `nosave` |
| `audit_strings.py` | Every menu `$CSH_` id exists in `language.txt`, and none is unreferenced; exit 2 on a missing lump |
| `audit_csh_owner.py` | Each `csh_` cvar is declared by exactly one mod (arcade, its developer module or parry); exit 2 on a missing file |
| `audit_comments.py` | Essay-comment lines per mod stay within `BUDGET`; to trim, shorten a header and lower its number |
| `audit_damagetypes.py` | Every PB damage type is classified by `CSH_Elements.Classify` and colored consistently in `language.txt` |
| `audit_attack_table.py` | `csh_attacks.txt` schema, bounds, duplicates, sprite identity and coverage |
| `audit_pbscale.py` | `csh_pbscale.txt` schema, references, ranges, duplicates and coverage |
| `audit_loadout.py` | Every GEAR mode row is a latch PB sets and reads; prints `WeaponWord` per PB tag |
| `audit_statscreen_bounds.py` | Results-screen and PDA elements fit at 12 resolutions, measured with real CSHARCADE glyph widths |
| `audit_grid.py` | `PDA_Grid` layout, hit-testing, cursor and scroll |
| `audit_headshot_balance.py` | Prints headshot damage stacked on PB's limb scaling; no exit gate |
| `audit_pip_legibility.py` | Prints the distances where an element pip's number and bar pass their pixel thresholds; no exit gate |
| `audit_orphan_cvars.py <ini> [--fix]` | Lists ini keys no CVARINFO in the tree declares, or declares only `noarchive`, pk3s included; `--fix` backs up to `<name>.orphanbak` and strips them; exit 2 without an ini |
| `../../pda/tools/audit_enginetier.py $A` | UZDoom 5 code stays inside its compile gate |
| `../../pda/tools/audit_mapname_copies.py` | The shared blocks of `mapname.txt` and `species.txt`, and the shared functions of `engine/caps.txt` match the PDA's copies |
| `audit_stale_cvars.py <ini> [--fix]` | Lists `csh_` ini values equal to a previous default from git history; exits 0 after a scan and 1 when the ini or git history is missing |

Run `audit_dials.py`, `audit_dependencies.py`, `audit_name_collisions.py` and `audit_store.py` after any cvar, class or menu edit. After a developer-module edit, run `audit_dependencies.py` and `audit_name_collisions.py` with `Addons/CUSTOM/joshs_arcade_doom_dev`, and `audit_csh_owner.py`.

## Extension points

Paths are under `csh_classes/` unless shown otherwise.

| Task | Use | Location |
|---|---|---|
| Behave differently in another game | `CSH_Game` (`Id`, `PB`, the fist, swing, kick and throw tests, the attack and projectile tables); keep Doom and PB paths unchanged | `game.txt` |
| Draw anything that should follow the theme | `CSH_Theme`: `Art` for a graphic, `Hud` for the font, `Ink` for a text color, `Panel`/`Plate` for a backing | `theme.txt` |
| Name a callout in player copy | `CSH_ShotStates.Word`: the word the callout's art shows, the worn theme's included | `hitlocation.txt` |
| Add a theme or a game | The checklists in AGENTS.md, "Adding a theme" and "Adding a game" | `AGENTS.md` |
| React to damage on a monster | `csh_Brain.ModifyDamage`; fires twice per PB pellet and the duplicate guard (`dupInflictor`/`dupTic`) keeps one pass | `core.txt` |
| Keep per-monster state | Fields on `csh_Brain`, decayed in `DoEffect` | `core.txt` |
| Score anything | `CSH_ScoreHandler` | `score.txt` |
| Move the chain | `AdvanceChain(pnum, steps)`, the only code that raises `sc.combo`; `BreakChain()` and `ResetMap()` reset it | `score.txt` |
| Add a shot state | A `CSH_ShotState` bit and its `CSH_ShotStates` entries; its place in `TierAt` sets its callout priority | `hitlocation.txt` |
| Price a shot state | A `csh_val_*` design constant | `cvarinfo.txt` |
| Name a weapon mod's own kill | A `CSH_ModKill` kind, a `csh_style_*` design constant, its art in `tools/make_callouts.py` | `game.txt`, `score.txt` |
| Add a per-monster rule | Species/class profiles | `profiles.txt`, `species.txt` |
| Change cancel windows, stagger or routes | `Cancel_Controller`, `Cancel_IntentChain` | `cancel/` |
| Show anything on screen | A `CSH_TimedEffect` through `CSH_UIEffects.PushEffect`, where the caps apply | `feedback.txt`, `handler_HUDEffects.zsc` |
| Place a popup | `CSH_Feedback.PopupPos` | `feedback.txt` |
| Place anything on screen | The design canvas `CSH_Layout.CanvasW()` x `CanvasH()`, `Fit()` real pixels per unit on both axes; a position setting is a 1920x1080 fraction of the screen, scaled by `CanvasW() / DESIGN_W` and `CanvasH() / DESIGN_H`. `DTA_KeepRatio` stretches a virtual canvas to the screen's shape (`v_draw.cpp:752` passes it as `!handleaspect`), so give text a canvas of the screen's shape | `draw.txt` |
| Draw HUD text | `Label()`, spaced with `Adv()` | `score_hud.zsc` |
| Persist across sessions | A `nosave` `CSH_Table` cvar, written through the `CommitRecord` throttle | `store.txt`, `records.txt`, `score.txt` |
| Use another mod's class optionally | `FindOptionalInv` / `FindOptionalActor` (runtime `AllClasses` walk) | `score.txt` |
| Reach another mod's service | `ServiceIterator.Find("<name>")` | `replay.txt`, `loadout.txt` |
| Hear another mod's notices | A Service whose class name contains the word the mod searches for | `partners.txt` |
| Expose data to the PDA | `CSH_Service`, `CSH_RosterService`, or a `nosave` cvar | `service.txt`, `species.txt` |
| Read a PB weapon field | An ACS reader in `tools/acs/csh_modes.acs`, called through `CSH_AcsModes` | `acsmodes.txt` |
| Register a handler | `AddEventHandlers` | `mapinfo.txt` |
| Bind a key | `keyconf.txt` alias, netevent, `CSH_ScoreHandler.NetworkProcess` | `keyconf.txt`, `score.txt` |
| Add a player setting | `cvarinfo.txt` PLAYER half, `menudef.txt`, a `$CSH_` string in `language.txt`, and the `PLAYER` set in `audit_dials.py` | `cvarinfo.txt`, `menudef.txt`, `language.txt`, `tools/audit_dials.py` |
| Add a tuning number | `cvarinfo.txt` DESIGN CONSTANTS half, `noarchive`, no menu entry; then `make_defaults.py` | `cvarinfo.txt` |
| Ask what is loaded and which cvars differ from defaults | `netevent csh_report` (alias `csh_stackreport`), with the developer module loaded | `../joshs_arcade_doom_dev/zscript/joshs_arcade_doom_dev/report.zs` |
| Self-test the stack | `csh_selftest 1` (next map) or `2` (every map), with the developer module loaded; result in `csh_selftest_result` | `../joshs_arcade_doom_dev/zscript/joshs_arcade_doom_dev/selftest.zs` |
| Add a developer readout or console command | `CSH_DevTools` (`NetworkProcess`, `WorldTick`, `WorldLoaded`), a cvar in the module's `cvarinfo.txt`, an alias in its `keyconf.txt` | `../joshs_arcade_doom_dev` |
| Add art, sound or a font glyph | The matching `tools/make_*.py`, rerun | `tools/` |
| Show a weapon model | The PDA's `tools/make_weapon_models.py` lists PB's `GRAPHICS/voxel-sprite-renders` angle sheets for the ARMORY; ZScript draws no model | `../pda/pda_weapon_models.txt` |
| Ship a build | `tools/pack.py` | `Addons/GAMEPLAY/joshs_arcade_doom.pk3` |

If the row you need is missing, read the source before inventing one.
