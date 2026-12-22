# Text

## Encoding (verified: 1305 of 1305 event lines and 682 EXE strings decode to sensible Japanese)
Shift-JIS (cp932), NUL-terminated. Mixed freely with ASCII `21-7E` and one-byte half-width kana `A1-DF`.
Lead bytes: `81-9F`, `E0-EB`.

## Control codes (verified by reading the printer `80028704`, jump table `8001F8A4`)
A slash starts a code and a slash ends it, except after `/c`. `//` prints one slash. Any other letter after `/` is
skipped, so a stray slash eats text: English "and/or" must be written `and//or`.

| Code | Effect | Uses in EVE text |
|---|---|---|
| `0A`, or backslash + `n` | new line | |
| `0D` | cursor to line start | |
| `/c` | clear the box, cursor home | 144 |
| `/kN/` | wait N frames | 984 (times lines to the voice) |
| `/wN/` | speed, frames per character | 50 |
| `/fN/` | font 0-2 | EXE only |
| `/pN/` | palette | EXE only |
| `/lX,Y/` | cursor to a cell | EXE only |
| `/hN/`, `/vN/` | double width, double height | EXE only |
| `/nN/` | show half-width kana as hiragana | EXE only |

A line that doesn't fit wraps by itself; a full box waits 60 frames, clears and goes on (no button).

## Where the text is
| Where | Strings | Characters | Reached through |
|---|---|---|---|
| `EVE/*.EVE` type 3 chunks | 1305 | 26,298 (793 different) | position in the container; no pointers |
| EXE read-only data `8001FC9C-80023922` | 463 | 5,666 | 100% found: `lui`/`addiu` pairs and `u32` pointer tables (test) |
| EXE data `80094A14-80099CC0` (names, items, some shop and option lines) | 189 | ~900 | the same, all found |
| EXE data `80099CC8-80099E20` | 30 | ~120 | nothing: a second copy of the names (**guess:** unused) |
| Battle overlays `BIN/L_*`, `R_*` | 108 (38 different) | 1,130 | absolute pointers in the overlay, or the overlay's own code |
| Graphics | - | - | [graphics.md](graphics.md) |

`tools/exe_strings.py list` prints address, length, every reference and text. In rough order: item-use messages,
stage titles padded to 20 cells, shop, chests, memory card messages, stage titles again without padding, status
labels in half-width kana with position codes, level-up and battle messages, developer battle-test menu
(`80021BF0`..), then class names, terrain, item descriptions (from `80022434`), who-can-use classes (`80023850`..).

**Pointer formats**
- `u32` absolute addresses in tables (366 of the 610 strings, ASCII ones included, in the read-only data).
- `lui`/`addiu` pairs in code (the other 244), sometimes several copies: `tools/exe_strings.py` lists each.
- The event player opens an EVE by id and walks chunks, so lines may grow freely (below 256 bytes, see next).

**Fixed sizes to respect**
- Event line buffer: 256 bytes incl. NUL (context + 5A). The longest original is 217. English lines above 255 bytes
  need a larger buffer or a split.
- Some messages are built into fixed buffers with digits poked in place (the strings with `00` or `000`, for
  example `の知力が00増えた`, `ｺﾞｰﾙﾄﾞ` prices `0000`). The code writes at a byte offset inside the string: find and
  patch that offset whenever such a string changes. Offsets **not yet listed**; do it in phase 4.
- Messages put a name first and the particle phrase after it (`は眠ってしまった`), as separate strings. English word
  order still works for most ("X fell asleep"); the "使った" forms need a look.
- The status screen's class list is joined by code at `80049590` with limits of 30 and 60 bytes.
- L and R overlays hold the same strings: change both.

## Memory card
The save's title (`80020A94`, `80020AD8`: "ＦＡＲＬＡＮＤ　ＳＴＯＲＹ　ＤＡＴＡ１　ＳＴＡＧＥ００　ＬＶ００") is full-width English already and is
read by the console's own card screen: keep it Shift-JIS full-width.

## Printer and fonts (verified by reading the code; screens agree)
- `800275B4(obj, rect, ...)` sets a text object up, `800297C0(obj, str, speed, palette, clear)` starts a string (89
  callers), `80028704` runs once a frame and prints (32 callers). `8002828C` draws a two-byte glyph, `80027B8C` a
  one-byte glyph, `800277D0` turns 1 bpp into 4 bpp with a shadow, `80028500` draws the result as sprites.
- Object: +4 texture, +8 string, +12..18 rect x, y, w, h (pixels), +1A/+1C cursor, +29 font, +2A line height (16),
  +2B palette, +2E flags, +2F speed, +30 delay.
- Font table `80093B38`, 24 bytes per font: one-byte glyphs, non-kanji, kanji, ..., +14 half advance, +15 full
  advance.

  | Font | One-byte glyphs | Two-byte glyphs | Advance |
  |---|---|---|---|
  | 0 | `80092AFC`, 8x15 | console BIOS | 8 / 16 |
  | 1 | `80091CE8`, 7 wide | console BIOS | 7 / 16 |
  | 2 | none | EXE: `8007F110` non-kanji, `80081E18` kanji, 11 rows | 8 / 12 |

- ASCII `21-7E` already prints in fonts 0 and 1, so English shows with no engine work, 8 pixels per letter.
  A proportional font means changing the advance in `80028704` / `80027B8C` and giving font 2 (dialogue) one-byte
  glyphs. That is the phase-5 spike.

## Boxes
| Group | Rect | Cells | State |
|---|---|---|---|
| Event dialogue | x 70, y 32 or 144, 116 x 66 px, font 2 | 9 x 4 | verified, `work/qa/can_a/f009000.png`. The screen is 256 px wide with a portrait on each side |
| Stage card, status, item, shop, card and battle messages | | | not measured: phase 5 (`boxes.py`) |

116 px is about 19 letters of a 6-pixel proportional font, ~77 letters a page. The average line is 20 Japanese
characters (about 45 English letters), so most fit one page, the longest need `/c` pages. Lines are voiced and timed
with `/kN/`: English pages must keep each line's total time.
