# The PDA UI framework

The contract for every navigable screen in this stack. Read this before adding
a screen, a tab, or a widget — the reason it exists is that the same grid got
written twice, independently, and had already drifted apart by the time anyone
noticed.

## Why there is a framework at all

Two sprite grids exist today:

| | Arcade Doom | Parry mod |
|---|---|---|
| Class | `CSH_ResultsPage.DrawKilled` | `ParryRange_Picker : ListMenu` |
| Design space | `DESIGN_H 1080` | `DESIGN_H 1080` |
| Cell size | `CELL_W 142`, `CELL_H 150` | `CELL 132` |
| Cursor + view-follows | yes | yes |
| Scroll + scrollbar | yes | yes |
| Mouse hit-test | yes | yes |
| Tabs | TAB, two data sources | mode row above the grid |
| Video pane | no | `MoviePlayer`, `.ivf` |

`ParryRange_Picker`'s own header says it was *"Ported from Arcade Doom's
end-of-level score screen"* and lists what it kept: *"a design-space canvas
scaled by u, cells sized in design units, a cursor that moves and a view that
follows it."* Two copies, already diverged on cell size and label rules. A third
copy for the PDA is the point where this stops being maintainable.

## The one rule

**Every navigable screen is a `GenericMenu`.** Not a `StatusScreen`, not a
`ListMenu`, not a HUD overlay.

This is not a style preference, it is the only thing that works in every
context the stack needs:

- **Input.** With a menu open, `M_Responder` takes its first branch
  (`CurrentMenu != nullptr && menuactive != MENU_Off`, `menu.cpp:619`) and
  never reaches the title-screen rule at `:784` that opens the main menu on any
  left-click outside a level. Anything else that wants a mouse at the
  intermission has to turn on GUI capture, and then every click opens the
  options. There is no way round it from script — see
  `csh_classes/mouse.txt` for the full autopsy.
- **Absolute coordinates.** `MouseEvent(type, mx, my)` is handed real screen
  pixels for free (`menu.zs:226-259`). A `StatusScreen` is given an
  `InputEvent`, which has no cursor position at all.
- **Both contexts.** A menu opens in-game and over the intermission. A
  `StatusScreen` only exists at the intermission; a HUD overlay only exists
  during play.
- **`GenericMenu`, not `ListMenu`/`OptionMenu`,** because those impose a
  descriptor and an item model that a sprite grid spends its time working
  around — which is what `ParryRange_Picker` does today.

### What that costs, and the one workaround

An open menu holds the engine's `paused`, so the intermission's screen job
stops ticking (`screenjob.zs:478`). Drawing continues; only the clock stops.
A screen that animates under a menu must therefore **carry its own clock**:
`Menu.Ticker()` runs regardless of pause. `CSH_ResultsPage.pageTic`, bumped in
its own `Ticker`, is the worked example - the page is its own clock for as long
as it owns the screen.

## Scope rules, stated once

- A `Menu` is **ui scope**. It cannot read play state and cannot touch an
  actor.
- Therefore **every figure a screen shows about THE RUN must have been captured
  in play scope and handed across**, or read from a lump.
- **CORRECTED 2026-11-15: a Menu CAN call `GetDefaultByType(cls)`.** This file
  said it could not. The resolver only type-checks its argument
  (`codegen_doom.cpp:631-670`) — there is no scope test at all, and the engine
  calls it from its own menu item (`playerdisplay.zs:96`). A class's DEFAULTS
  and its STATES are static data, not play state, so a screen may read them
  freely: health, speed, flags, `SpawnState`, `SeeState`, `MissileState`.
  `PDA_SpriteView` animates a monster in a menu on exactly that, and is
  measured doing it.
  - The real constraint is different and is a COMPILER one: `GetDefaultByType`
    **refuses a String or Name variable**, erroring with the engine's own
    comment *"this is the ugly case… For now error out"* (`:650`). Resolve the
    Name to a `class<Actor>` first — which is the form that keeps a foreign
    monster optional anyway.
  - What this does NOT change: an actor's LIVE state — its position, its
    current health, what it is doing — is still unreachable, and at an
    intermission there is no actor left to ask.
- The two channels are:
  - **cvars**, for per-run and lifetime data. Written by a play-scope handler,
    read by the ui. `csh_last_tally`, `csh_last_summary`, `csh_bestiary`.
  - **lumps**, via `Wads.ReadLump`, for anything derivable offline from the
    loaded archives. `rangemon.txt` in the parry mod is the worked example;
    a monster roster for unseen bestiary entries is the next one.
- ZScript has **no mutable statics**, so two ui objects cannot find each other.
  Where they must share state, a `StaticEventHandler` with `ui`-qualified
  fields is the mailbox — it is used only because it outlives the level.
  `PDA_Input` is the worked example.

### The one thing a Menu cannot reach

`wbs` and `Plrs[]` — the engine's own intermission figures, which are where
MONSTERS / ITEMS / SECRETS / TIME / PAR come from — are **instance fields on
`StatusScreen`** (`statscreen.zs:87-88`), populated in its `Start()`. There are
no mutable statics in ZScript, so a Menu cannot read them, ever.

This is the one place the "every screen is a menu" rule needs help, and it is
**done**: `PDA_Bridge` is the mailbox. `PDA_StatusScreen.initStats` copies the
dozen ints across by calling `Publish`, and the page reads them there. It was a
dozen ints that needed a contract, which is all it ever was - not a reason the
rule is wrong.

The same object carries the other half of the handshake, because that is the
same kind of thing: `skip` and `revealDone` for the reveal, `dismiss` and
`menuGone` for opening and closing. Four booleans and a dozen ints is the
entire agreement between the screen and the page.

**The screen itself belongs to the framework.** `PDA_StatusScreen` owns the
intermission - the publish, the open, and the three ways an intermission can
end. A consumer subclasses it, names its page and its policy, and adds
information to it; it does not own an intermission. See `pda/README.md`.

## The row format

Every grid-shaped data source uses **one row format**, joined by `|`:

```
SPRITE ; NAME ; count ; HP ; TOOK ; f:f:f:f:f
```

- `SPRITE` — a texture name captured in play scope. May be empty; the cell
  draws a placeholder and the label carries the identity.
- `NAME` — the display key. For monsters this is the class's DEFAULT TAG, for
  the reasons documented at `score.txt` `TallyNameFor`. Capped at 18 chars.
- `count` — whatever the screen is counting. Per-map kills, lifetime kills.
- Fields beyond `count` are **optional**. A reader checks `Size()` before
  reaching for them and degrades to a name and a count.

This is what lets `csh_last_tally` and `csh_bestiary` share one renderer, one
scrollbar, one cursor and one profile card. **A new source adopts this format
rather than adding a second parser.** The first version of `csh_bestiary`
stored `NAME;count;SPRITE` and would have needed exactly that.

## Resource lifetime

Two things in this UI are not garbage-collected and must be released by hand:

- `MoviePlayer` is a **native struct** (`screenjob.zs:201`), not an Object.
  `Destroy()` on tab switch and on menu close, or clips leak.
- `SavegameManager` needs `ReadSaveStrings()` to populate and
  `UnloadSaveData()` when done.

## Save and load belong to us — built

`PDA_SavePanel`. `SavegameManager` is a fully exposed native `ui` struct
(`loadsavemenu.zs:34-61`): enumerate, load, save, delete, thumbnail, comment.
The stock menu has no privileged access — it is another ZScript consumer of the
same API. So the PDA owns its save/load screen rather than handing the player
out to the stock one, because that hand-off is the exact seam a front end
exists to remove.

Honoured, because the failure mode is lost data rather than a wrong pixel:

| Flag / call | Why |
|---|---|
| `bMissingWads` | Loading anyway gives a broken or crashing game. Coloured, named under the thumbnail, refused |
| `bOldVersion` | Same, different cause |
| `bNoDelete` | Delete is not offered where the engine forbids it |
| netgame | `ListMenu` gets `NetgameMessage` from MENUDEF; a `GenericMenu` must ask. Load is refused, with `$LOADNET` |
| delete | Confirmed through `StartMessage`, answered by `MKEY_MBYes` |
| `InsertNewSaveNode` | Must be PAIRED with `RemoveNewSaveNode`, on tab switch as well as on close, or the load list grows a phantom "new save game" row |
| `DoSave` | From the **Ticker**, never from the event that asked — it tears down the level the menu is drawing over. Stock defers it for the same reason (`loadsavemenu.zs:540`) |

### The thing the engine will not let the PDA do

**Saving requires `gamestate == GS_LEVEL`.** `G_SaveGame` refuses outright
otherwise, printing `TXT_NOTINLEVEL` and writing nothing
(`g_game.cpp:2203`); the stock menu never gets that far because `M_SetMenu`
blocks the whole save menu with `SAVEDEAD` first (`doommenu.cpp:247`).

The PDA currently opens at the **intermission**, where `gamestate` is
`GS_INTERMISSION`. So the SAVE tab cannot write there, and the failure is
silent — a console line nobody reads. The panel therefore asks the same
question the engine does and **says so on screen**; the list, the thumbnails
and the comments still work. It starts working the day the PDA opens inside a
level, with no change.

Loading has no such restriction, and `LoadSavegame` calls `M_ClearMenus`
itself (`savegamemanager.cpp:209-218`), so it works from the intermission and
takes the PDA down with it.

## A list is a grid with one column

`PDA_Grid.CreateList(rowH)` — `colsMax = 1`, `stretch = true`. Two fields, not
a second widget.

The save screen needs a cursor, a scroll, a clamp, a follow and a hit-test,
which is `grid.txt` verbatim; the only thing it needs differently is that a row
spans the content instead of being 142 units of sprite cell. This file exists
because that arithmetic got written twice — writing it a third time for a list
would have been the same mistake in a new shape.

## The input drains are a running total, and draining is mandatory

`PDA_Input`'s counters only ever count up, and each reader subtracts what
it last saw. A destination that reads none of them hands the next one
**everything that happened while it was open** — the sprite grid came back from
a placeholder tab flung to the bottom of its list.

So the page drains unconditionally at the end of every frame
(`CSH_ResultsPage.DrainInput`), after whoever wanted them has had them. A new
tab gets that for free and cannot forget.

Same shape of rule for the permanent chrome: the CONTINUE panel and the
transition are drawn by the **shell**, outside the body, because every
destination may return early and four of them did — so the one panel the player
is told is always there was being drawn on tabs that could not light it and
could not be clicked.

## `String.Split` appends — clear it in a loop

`FString::Split` **pushes onto the array it is given and never clears it**
(`zstring.cpp:1265-1291`). So this, which is the obvious way to search a packed
table, is wrong:

```zscript
Array<String> f;
for(int j = 0; j < rows.Size(); j++)
{
    rows[j].Split(f, ";");          // f keeps growing
    if(f[1] == want) { at = j; break; }
}
```

After the first row `f[1]` is that row's field for the rest of the loop, so the
test can only ever match `rows[0]`. Every other key "is not present" and a
duplicate gets written beside it.

This produced the oldest known bug in this mod — one species appearing as
several cells with the same sprite, its count split between them. `f.Clear()`
before each `Split`. Both of this stack's table merges had it.

`tools/` has no audit for this; the detector is a dozen lines of Python
(find a `Split` whose array is declared outside the enclosing loop with no
`Clear` between) and is worth re-running whenever a new table parser is added.

## Naming and where this lives

Framework classes are prefixed **`PDA_`**. Screens and widgets owned by one mod
keep that mod's prefix (`CSH_`, `ParryRange_`).

The framework currently ships **inside Josh's Arcade Doom**, and moving it to a
shared pk3 costs more than it looks. Both halves of that are MEASURED:

- A copy is fatal. A scratch pk3 declaring `PDA_Grid` beside the arcade pk3
  fails with **"Class name PDA_Grid already exists"**. So it has to be a FILE
  MOVE, never a copy - the same rule as two archives declaring one cvar
  (`d_main.cpp:1639`).
- **Load ORDER matters.** A consumer loaded BEFORE the archive defining its
  base class fails with **"Class FW_User has unknown base class FW_Base"** - a
  hard error that says nothing about load order. So a shared framework pk3 is
  not just a third file, it is a third file that must load FIRST, and getting
  it wrong is an obscure failure.

That is why the parry mod's picker has NOT been ported onto `PDA_Grid` yet. Its
README promises it "loads on bare GZDoom", and the framework is already proven
against four consumers inside the arcade mod (the sprite grid, the save list,
the progress board, the armory). Do the move when something ELSE also needs it,
so the packaging cost buys more than one port.

Whichever pk3 ends up owning the framework also owns its cvars.
