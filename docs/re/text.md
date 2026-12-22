# Text

All of it is in `script/` as JSON: `tools/script.py` extracts and re-inserts it (its head explains the files and
fields), `tools/textcodec.py` turns bytes into script text and back. (test: `test_script`)

## Encoding (verified: every string survives decode and encode, test)
Shift-JIS (cp932), NUL-terminated. Mixed freely with ASCII `21-7E` and one-byte half-width kana `A1-DF`.
Lead bytes: `81-9F`, `E0-EB`. `F0-FF`, `80`, `A0` and `01-1F` are single bytes without a glyph (cp932 would pair
`F0-FC`): they move the cursor and draw nothing. Two class names start with a `02`.

## Control codes (verified by reading the printer `80028704`, jump table `8001F8A4`)
A slash starts a code and a slash ends it, except after `/c`. `//` prints one slash. Any other letter after `/` is
skipped, so a stray slash eats text. In `script/` the codes are written `[c]`, `[k30]`, `[l12,3]`, and a plain `/` is a
slash on screen: the codec doubles it.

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
| `EVE/*.EVE` type 3 chunks, 133 of the 177 files | 1305 | 26,267 | position in the container; no pointers |
| EXE read-only data `8001FC94-80023924` | 498 | 4,559 | `lui`/`addiu` pairs and `u32` pointer tables: every string has one (test) |
| EXE data, six ranges in `80094994-800990F0` (names, items, item and weapon menus, settings) | 201 | 1,102 | the same (test) |
| EXE data `80099CC8-80099E20` | 32 | ~120 | nothing (test): an unused second copy of the names, not extracted |
| Battle overlays `BIN/L_*`, `R_*`, 23 fighters each | 122 (42 different) | 362 | absolute pointers in the overlay, or the overlay's own code (test) |
| Graphics | - | - | [graphics.md](graphics.md) |

Counts are per string and include blanks and glue such as `(000//000)`; characters leave out codes and spaces.
**Nothing else on the disc holds text** (test): no kana in any other file or compressed block (movies and music
aside), none in the EXE outside these ranges, and no character built from numbers in code. Which range holds what:
`GROUPS` in `tools/script.py`.

31 strings belong to a developer battle-test menu (`80021B78-80022000`). It is **unreachable** (verified from the code):
it opens only when byte `80098149` is set; that byte is 0 in the EXE and read three times, never written. They carry
`status: debug` and need no English.

**Speakers.** Each event line follows a portrait chunk. `script/faces.json` names all 140 portraits (from what the
characters call each other). It is who is *shown*: エレノア first appears disguised as a girl, ディヴァ as the black knight.

**Pointer formats**
- `u32` absolute addresses in tables (550 references) and `lui`/`addiu` pairs in code (206), sometimes several per
  string: field `refs`. Three strings are reached only through the address of their number, minus a constant (`+n`).
- A register keeps its `lui` value until something else is loaded into it. The phase-1 list ignored that and had 60
  false references, 4 of them to `8002000C`: patching those would have broken code.
- The event player opens an EVE by id and walks chunks, so lines may grow freely (below 256 bytes, see next).

**Fixed sizes to respect**
- Event line buffer: 256 bytes incl. NUL (context + 5A). The longest original is 217. English lines above 255 bytes
  need a larger buffer or a split.
- **Numbers written into strings.** `80040220(where, value, digits)` writes digits (negative count: blanks instead of
  leading zeros). 30 of its 68 calls write at a fixed byte offset inside 15 strings: field `numbers`, call addresses in
  `NUMBERS` in `tools/script.py` (test: all 68 calls accounted for). If the number moves in the English, patch the
  offset at those calls. Two list codes (`/l1,0/`) and the card title are poked by their own code. The other 38 calls
  append the number after a string.
- **Copies of a fixed length.** `800401C4(to, from, n)` always writes n bytes: longer text is cut (a two-byte character
  in half), shorter text is padded with spaces. Field `copy` holds the smallest n:

  | Text | n | Where |
  |---|---|---|
  | item names | 16 | item list, shop, chest; 20 in the "can't carry" message |
  | person names | 10 | trade, class change; 12, 14 or 20 elsewhere |
  | class names | 10 | class change |
  | item descriptions, effects | 60 each | item and weapon info |
  | item type | 7 | item list, whose rows are 28 bytes: `F9`, name 16, count 4, type 7 |
  | stage titles (padded copy) | 20 | stage card |
  | an item-use message with the name in front | 60 | buffer `800B3AF8`; HP goes to byte 30 or further |
  | classes that can use an item, joined with `･` | 30 | weapon info, then が使えます up to 60 |
  | the settings rows, `アーク達の行動`, chest messages | 6-32 | see `COPY` in `tools/script.py` |

- The unbounded pair is `8005AD38(to, from)`, which appends and returns the end, and `8005AD70`. Status screen,
  save slots and unit list use it. Their buffers' sizes are **not measured** yet: phase 5.
- Messages put a name first and the particle phrase after it (`は眠ってしまった`), as separate strings. English word
  order still works for most ("X fell asleep"); the "使った" forms need a look.
- L and R overlays hold the same strings, and some fighters share attacks: `script/battle.json` has each text once with
  all its `slots`.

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
