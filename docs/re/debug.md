# Debug tool

Everything here is **verified** in the emulator by the scenes that use it, unless marked guess. Function addresses can
be read as pseudo-C with `python -X utf8 tools/decomp.py ADDR`.

## Use
| Want | Command (from the repo root) |
|---|---|
| One scene, with pictures | `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" CUE --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='shop05_0'" --frames 4000 --sheet` |
| All scenes, proven | `python -X utf8 tools/scenes.py` (states and shots in `work/states/`; remakes only what changed; `--only REGEX`, `--fresh`) |
| Any string in the game's own window | `SCENE='view'`, `VIEW='80020288,=82a082a2'` (EXE addresses, or bytes in hex after `=`); shots `view0001.png`.. |
| Lines of any EVE file in the dialogue box | `SCENE='eve'`, `EVE='0:4,57:2'` (event number : number of lines; 0 = `ST01A`); shots `eve0001.png`.. |
| Edited saves | `python -X utf8 tools/debug/save.py show|set|fixtures`; load one with `--sav CARD --route tools/routes/load.txt` |

The warp runs on the original, the English and the marker disc alike (`scenes.py --rom build/markers.cue --out
work/qa/markers`): scenes are proven by the game's state, the position of a window, or a phrase given in both languages.

`OUT/text.tsv` of every run lists each string the game started to print: frame, address, bytes (the engine's tokens written
out), box, start column, font and line height, length in memory. Other variables: `GOD=1`, `FAST=1`, `HOLD=1`, `STAGE=n`,
`TEXTSHOT=n` (see the head of `warp.lua`). Scene names: `tools/debug/scenes.tsv`; `tests/test_debug.py`
derives the stages, events, shops and classes from the game's tables and fails when one is missing from the list.

## The tour (phase 8)
`tools/tour.py` plays every scene with text on both discs and lays the English pages beside the original's on sheets for the
reviewer. `tools/debug/pages.lua` runs beside the warp and takes the pictures: it watches the string pointer and cursor of
every text object the warp's log names, and shoots once nothing has moved for a few frames. So a page is complete in its
picture, and there is one picture for each, however long it stands. Subtitles are shot in the middle of their time, by the
engine's own frame counter (`movie_vars`). Scenes `x_*` hold the party at top numbers and the widest weapon names.
Scenes `eve_*` play every line of an event file whose script branches by hero (`BRANCHES`), untouched
(`tools/debug/untapped.lua`); `load_*` load the edited saves from the title (`tools/debug/loaded.lua`). A line wiped before its
last letter is logged as `CUT` and reported by `tour.py sheets`. A run is kept as long as the program, the graphics and the
event files its event opens are the same, so after a changed dialogue line only a few scenes play again; an item, menu or subtitle text changes the EXE, and all play
again. Let `tools/review.py story` finish first: its findings change text. Strings that chance decides (which spell an enemy
casts, which value rises) are shown with the string viewer (`VIEWED`). In this order:
`tour.py run`, `run --jp`, `sheets`, `cover`, then `tools/qa.py --init` and the reviewer.
`tools/centred.py` measures choices and centred lines in those pictures. `tools/qa.py` is the check for all of it.

## The campaign (phase 9)
The tour starts every scene by warp. `tools/campaign.py run` plays the game as a whole instead: `tools/debug/campaign.lua`
starts a New Game, puts the units beside their targets and lets them act through the game's menus, stage after stage, to
the staff roll. The party, items and story variables are the ones a player has by then. It leaves a state of every stage's
first turn, `work/qa/campaign/stNN.sstate`: the starts for the playtesters (`docs/playtester-brief.md`), who play with
`tools/debug/cheat.lua`. `tools/campaign.py check` is a gate of the release.

What a stage waits for is in its table (`8009594C`, scripts.md): each row holds until its condition `8002BD58` comes true.

| Condition | Comes true when |
|---|---|
| 3 | the stage opens |
| 4, 5 / 6 / 8 / 9 | a unit ends a **move** inside a rectangle / units stand on all cells / character n does / another one does |
| 10, 11 / 12 | characters n.. are not alive / an item is in the bag, at the end of a move |
| 13, 16, 17 | unit n is about to be fought (17: its number is in a variable) |
| 14, 18 | unit n is beaten; the boss is 18 |
| 15, 29 | all units of the list are beaten (29: their numbers are in variables) |
| 19, 33 | unit n beat Arc (the defeat scenes) |
| 22 | only once the row before it has come true |

While variable `0EC0` is 1 (stage 1, the duel with Dokati; read by `800321AC`), nobody but Arc is offered Attack.

Setting `800DD8F8` hangs the end of the player's turn: it says "the player is skipping this event".

## How the warp works
- **Party.** `UNI_STAR.UNT` holds, beside each stage's enemies, a full party the developers used for testing (records
  with type 0). The loader `80042854` ignores it after stage 0; the branch at `80042A20` patched to `1000001E` makes it
  place them. (`80042AF4` is a second loader that does the same, but it skips the sprite-list reset `800486E0`: calling
  it hangs the game.)
- **Missing members.** Stage 14's opening and six later events (`JOINED` in `warp.lua`) pose members who join during the
  stage, and whom the test party lacks. An empty slot has number 0, so its sprite gets id FF, the mark of a free one: the
  list closes on itself and `800487DC` never returns. The warp adds the members to the file in RAM before the stage
  reads it; filling the unit table later isn't enough, since their map sprites are loaded with the stage.
- **Event 84** follows movie event 182, whose op 37 closes the map; without that the map loader waits forever.
- **Strings.** Hooks at `800297C0` (window printer, a1 = string) and `80056AAC` (battle window, a0 = string) log each
  string. Install them only once the whole EXE is loaded (last word `800B3A78`): it loads from low to high, and an early
  patch is overwritten.
- **Events.** On the map, point event 190 (turn dispatcher) at the wanted script and end the turn. Openings and movies
  replace the stage's first event. Two things a warp must supply: the variable that the script's first condition tests
  (a shop's "first visit", a story flag), and the unit that set the event off, `800D8934` (number + 1). With 0 there, op 2F
  hands on unit 65535 and the game crashes (event 57).
- **A line or not.** 68 events show no text (`SILENT` in `warp.lua`, checked against the disc by the test): movies, staging,
  and 44 shop greetings that are voice only. Every other event must show a line of its own file to pass.
- **Memory card messages.** `80067EB4` tells how the card is: -1 fails, 0 fine, 1 not formatted, 2 none, 3 no room. The
  `card_*` scenes make it return a constant, so the game shows its own window without a special card. `80067DE0` formats,
  `80067814` looks for a free block, `80044BEC` is the status call while writing.
- **Refusals.** The holy sword (item 25) and key items (37) have price 0: can't be sold; item 25 can't be traded either.
- **Winning a stage.** Op 38 sets the win flag `800BC454`. Scripts stop the music with op 1E first; without that the
  loader `80040FC8` waits forever.

## Flow
Task handler (task + C): `80040A28` init, `80040BB0` logos and title, `80046884` title menu, `80040FC8` stage load,
`80041B94` stage, `80041E90` Game Over (event 188).

| Address | What |
|---|---|
| `800DA3C8` | stage, 0-24 |
| `80097A69` / `80097A6A` | turn state (0-3 before, 4 player, 5, 6, A, B enemy) / sub-state (0 cursor, 1 unit menu, 2 system menu, 3 status, 5 enemy range) |
| `800BC454`, `800BEF6C`, `800E01F4` | win flag, turn, gold (u16) |
| `80094AA4`, `800DA410` | a script runs; interpreter: script +0, pc +4 (u16 units), +6 = 0 while skipping |
| `80094944` | item bag: 20 fixed items of 4 bytes, id +0, count +2 |
| `800990E4 + 14*id` | items and weapons: name pointer +C, flags +1A (1 reach 1, 2 reach 2, 8 healing, 40 can charge, 1000 class change) |
| `800D9A18`, `800DD8F8`, `800980F0` | battle animation, an event is being skipped, text speed |
| `800D8DBC`, `800D8DC0`, `800979EE` | cursor x and y in pixels, state of a move (A choosing, B the menu after it) |
| `800BE0E4` | 32x32 occupancy: unit index + 1 |
| `800BCE70` | script variables, a bit array of 40 bytes: variable v = first bit * 10 + number of bits - 1 (hex), highest bit first |

**Unit**, 28 bytes at `800DD98C`, 0-15 party, 16-47 others: x +0, y +2, acted +4, id +5, charged +6 (at 0 HP: out cold,
can be revived), weapon slot +7, items +8..B, character +C, class +D, level +E, weapon +F, max HP +10, HP +12, exp +14,
attack, defence, int, magic defence, agility +16..1A, type +1B (0 party). `UNI_STAR.UNT` records are 20 bytes: x, y,
then the same fields from character on; a stage ends at a record with FF at +4.

## Menus
| Menu | State | Rows -> state |
|---|---|---|
| Unit (`8003BED0`) | `800979AC`, row `800979B0` | 移動 move 14, 買物 shop 1E, 攻／回 28, ためる 32, 武器 weapon 3C, 道具 item 46, 交換 trade 50, 待機 wait 5A, warp 64 (never seen offered; label unknown), 集合 gather 6E. The labels are graphics (graphics.md G2) |
| System (`8003CEC4`) | `800979D0`, row `800979D2` | end turn A, unit list 14, save 1E, load 28, settings 32, full map 3C |

- **攻／回** is attack or heal: the target list `80039548` takes enemies for fighters and hurt allies for healers.
- **ためる** charges: the unit spends its turn, and its next attack is the special one. Offered from level 20 with a weapon
  whose flag 40 is set.
- Shops: `80096980[stage]` = {count, rows of x, y, event, ?, 4 item ids}. Rows at 0,0 (stages 17, 18, 22-24) can't be
  entered, so their shopkeeper events only show through the event warp.
- Chests: condition 32 of the stage table, rows {state, x, y, gold, item}; opened by ending a move on the cell.

## Battle
`8003F01C` picks the target, `80037A54` works out the result (`800BE4E8` attacker, `800BE4EC` target), `8004F96C` runs the
scene (`80098148` = 2 meanwhile), `8004C290` shows it on the map instead when the animation is off. The two ways use
**different strings** (`80021758`.. with `/pN/` codes in the scene; `80021524`.. on the map). Critical roll: `800529A4`,
agility difference, 5-30 %.

Classes 3, 5, 10, 19, 32, 33, 44 and 45 belong to no unit in `UNI_STAR.UNT`; their `bat` scenes borrow another unit's name,
and class 33's picture is garbage in the original too.

A developer battle-test menu (strings `80021B78-80022000`, code `80052FA8`) can't be reached: it needs byte `80098149`,
which is 0 and never written (text.md).

## Saves
Card files `BISLPS-00797-1` and `-2`, one 8 KB block each, written by `800444BC`, read by `8004487C`. **No checksum**
inside the block. After the 200-byte header (its title holds stage and level as full-width digits):

| Offset | Bytes | What |
|---|---|---|
| 200, 201, 202 | 1, 1, 2 | stage, turn, gold |
| 204 | 540 | 48 units |
| 744 / B44 | 400 / 804 | occupancy / live map |
| 1348 | 28 | 20 item counts |
| 1370 | 100 | the stage table's conditions as they stand (spent ones) |
| 1470 | 40 | script variables (`800BCE70`) |
| 14B0, 1670 | 1C0, 2 | unknown |
| 1672, 1673, 1674 | 1 each | battle animation, text speed, fast mode |

The emulator writes the card file a while after the game says it is done: keep a run going 1500 frames.
