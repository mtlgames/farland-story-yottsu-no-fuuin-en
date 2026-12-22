# Graphics-text survey

Every image on the disc was decoded and looked at (`python -X utf8 tools/formats.py sweep work/sweep`: 2,136 different
images), plus all 11 movies at one frame per 6 seconds and all 32 maps. Every element with Japanese is below.

| # | Element | Source | Format | Japanese | English | Work | English version |
|---|---|---|---|---|---|---|---|
| G1 | Title logo | `TITLE.SP3` | 8bpp, 256x256, 3 CLUTs, cut in pieces | ファーランドストーリー (kana under the English FARLAND STORY), 四つの封印 | subtitle "The Four Seals" (working title); kana line removed or replaced | redraw | done: `gfx.title()` |
| G2 | Map command menu | `MAPCNS.SP3` (disc root) | 4bpp, 256x256, 4 CLUTs; labels 48x16 px | 移動 買物 攻／回 ためる 武器 道具 交換 待機 | Move, Shop, Attack/Heal, Charge, Weapon, Item, Trade, Wait | redraw | done: `gfx.menu_sheet()` |
| G3 | System menu | same sheet | label about 64x16, 全体マップ 64x16 | ターン終了 ユニット一覧 セーブ ロード ワープ 集合 全体マップ 環境設定 | End Turn, Unit List, Save, Load, Warp, Gather, Full Map, Settings | redraw | done: `gfx.menu_sheet()` |
| G4 | Attack range marks | same sheet | 16x16 each | 直 間 (直接 / 間接) with a slash | melee / ranged; the item text spells it out | redraw | done: `gfx.menu_sheet()`, a sword and a bow (D18) |
| G5 | Staff roll, 16 pages | `MAP/MAP8.IMG` + `.CEL` glyph cells placed by script 186 (op 33) | 8bpp 16x16 cells on a 32x32 map | all names and roles (`tools/credits_pages.py work/credits`) | translate (D3) | new glyph cells + new op 33 list | done: `gfx.staff_roll()`, text in `gfx/staff.txt` |
| G6 | Opening movie narration | `STR/SINE01.STR` | in the video, vertical | narration beginning 凶星 天に出で | subtitles, or cover and redraw the frames | video | text done: `SINE01_01`-`05` in `script/movies.json`; drawn at run time (D12), phase 7 |
| G7 | Opening movie title card | `STR/SINE01.STR` | in the video | the G1 logo | same art as G1 | video | art done (G1); phase 7 draws it over the card, 36.5-40.5 s |
| G8 | Spoken movies SINE02-SINE11, about 17 min | `STR/*.STR` | voice only, nothing drawn | - | English subtitles (skill default) | video | text done: `script/movies.json`; drawn at run time (D12), phase 7 |

Icons on the G2 sheet (arrows, hand, heart, sword, frame) hold no text. 攻／回 attacks, or heals when a healer
picks it; ためる spends the turn to charge the next, special attack (debug.md, Menus).

The redraws are made by `tools/gfx.py` when the disc is built; `python -X utf8 tools/gfx.py` writes each beside its original to
`work/gfx/`. Seen in the game after a cold boot (2026-12-23): title, unit menu, system menu, weapon list, staff roll.
What they rest on:
- `MAPCNS.SP3`: every label is a cell of the sheet (`LABELS` in `gfx.py`): 9 is the paper, F the letters, 3 their shadow. The marks
  are cells of 8 pixels, 直 接 間 and the slash, which the game puts together; 接 is blank now. A second set at the lower right has
  no shadow.
- `MAP8.IMG` / `.CEL` serve the staff roll alone. A cell is 4 tile numbers; only the upper half of the picture has numbers (2048).
  The roll has 721 cell commands: `gfx.py` deals them out anew over the 16 pages, the waits and fades between them stay.
- `TITLE.SP3`: one 256x256 sheet, three pictures put together from pieces (tables of 12-byte sprites, `title_picture()`); the logo
  is the first. Its pieces end at x 167 from line 128 on, so the subtitle has 84 pixels.

## Looked at, no Japanese
- 139 portraits, 22 battle backgrounds (`BG`), 509 effect frames (`EF`), 1,366 battle frames (`SP`), map tilesets 0-7
  (tileset 5 and 6 hold unused PC-FX logos), `MAP_CHAR.PAC`, `MAP_KAO.SPT`.
- `HIT.SP3`: "HP" and digits. Game Over (map 29) and The End (map 27): English already.
- Map 26 and 28 (NEC logo, PC-FX title "FARLAND STORY FX" with ファーランドストーリー): leftovers. Only script
  187 loads them, and nothing starts it: events start from the stage tables, the shop rows, the turn dispatcher (190) and
  Game Over (188), and none names 187 (verified: every caller of `8002A4B0` read, every table searched). Leave them.

## Drawn with the font, so script work, not graphics
Title menu (最初から / 続きから, `800211F4`), stage cards, turn banner, status, item, shop, save screens, dialogue.

## Movies
Lengths in seconds, SINE01-11: 94, 88, 24, 112, 58, 84, 133, 19, 128, 45, 323 (18.5 min). 256x240, 15 fps, XA voice.
Subtitles can be drawn at run time over the decoded frame or encoded into the video; choose in phase 5. The ending
movie is spoken too and is followed by the roll.
