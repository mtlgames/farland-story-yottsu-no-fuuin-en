# English text engine

`asm/engine.asm` (code), `tools/engine.py` (assembles it, places the strings, patches the references), `tools/english.py`
(script text to bytes, and its width in pixels), `tools/font.py` (fonts). Tests: `tests/test_engine.py` runs the routines
under Unicorn. All verified in the emulator with the marker disc (`tools/build.py --markers`).

## Memory
The EXE file is longer than the original: the console loads `800B3A80-800F1000` with it, so engine and strings stand in RAM
the game never uses (files.md, Free space). The variables in between load as zeros. The EXE moves to a new place on the
disc for that; `SYSTEM.CNF` finds it by name.

| From | What |
|---|---|
| `800E0420` | code, both fonts, the dialogue line buffer (768 bytes) |
| `800E2700` | strings with codes only the game's printer knows (`[c]`, `[k]`, `[w]`, `[n]`), and attack names too long for their overlay |
| `800E2C00-800E7000` | all other strings ("token pool", 17,408 bytes); subtitles that no longer fit theirs |
| `800E7000-800E7FFF` | debug tool only |
| `800E8000-800EE8FF` | zeros in the file: the battle overlays load here |
| `800EE900-800F1000` | the movies' subtitles and the title card's pixels |

`python -X utf8 tools/engine.py` prints how full the pools are. `tools/limits.py` holds the list of patched places in the
game's own code (`HOOKS`): a new hook has to be entered there. Old string slots are zeroed: a missed reference shows
as nothing, not as Japanese.

## Letters
`80028958` in the printer jumps to `print_char`. ASCII `21-7E` is drawn from proportional fonts with the shadow one pixel
right and down: BIG for the game's fonts 0 and 1, SMALL (line pitch 13, five lines) for dialogue. Digits are 8 pixels wide
in BIG, so numbers stay in their columns. Everything else, two-byte characters too, goes the game's own way.

The settings window never ends its second row: "Battle Animation / Off" in Japanese is exactly as wide as the window, so the
third row starts by itself. English isn't, so `copy_next_row` puts a line break and one blank before the third label. All other
callers of the game's copy routines were read: none relies on a full row.

New bytes, never typed by hand (the codes in brackets are what `script/` uses):

| Byte | Script | Meaning |
|---|---|---|
| `1C` | blank, `[sp]` | English blank: 4 pixels BIG, 3 SMALL |
| `20` | `[_]` | the game's own blank: goes to the next multiple of 8, then 8 pixels |
| `1F nn` | `[@N]` | cursor to pixel N of the line: columns, choices, centred text |
| `1D hh ll` | - | token: draw a pool string, then go on 24 pixels right of its start |
| `1E hh ll` | - | token: draw a pool string and go on behind it; next line first if it doesn't fit |
| `1B` | - | nothing: fills a token up to the number of 8-pixel cells its text covers |

`[sp]` is for the end of a text: editors and TSV tools drop a real blank there.

## Why tokens
The game copies names into columns of 10 or 16 bytes and builds windows from the byte length of a text. With a 3-byte token
in the buffer no name is cut, and every buffer keeps its size.
- `800401C4` copy(to, from, n): a pool string becomes `1D` and n - 3 blanks. The 18 calls that build item messages use the
  returned length, so they go to `copy_text`: `1E` filled up with `1B` to the cells the text covers.
- `8005AD38`, `8005AD70` append: `1E`, filled up the same way, except for a text that begins with `[@N]`.
  (The unit list's buffer `800B3C28` has 328 bytes; filling its state column ran over it and spoiled the picture.)
- `8005AE54` strlen: a pool string counts the cells it covers.
- `80039958`, `800494E8`: the lower windows of shop and weapon menu are written anew: description on two lines, then
  `Users: A, B, C`, then the effect. The label stands in front, unlike が使えます.
- `price_row` (shop quantities, `80039D00`), `partner_row` (whom to trade a weapon with, `8004A27C`): the game relies on rows
  that fill their window exactly; the English ones end with a line break.
- `80049250`: the class change message is one sentence now instead of four columns.

## Rules for the English of special strings (the build checks them)
- A string the game writes numbers into (field `numbers`) needs the same runs of zeros in the same order; they may move.
  `place` patches every offset, also where the code gets the string's start by subtracting one.
- `8001FE10`, `8001FE28`, `8002137C` stay in place and keep their byte positions (`FIXED_SHAPE`).
- Choices (Yes / No) stand under a highlight bar with fixed cells: place them with `[@N]` as in the strings that are done.
- The window printer clears the window only when its fifth argument isn't 0. At `8004A9DC` (trade refused) it was 0, and the
  Japanese worked because the prompt before it filled the line, which turned the page. The engine sets it.
- `[w4]` is a speed for Japanese letters; the build halves it. Dialogue runs at 2 frames per letter (was 4).
- Dialogue: 112 pixels (113 fit, but cut the shadow of the last letter), 5 lines, 767 bytes. The window can't grow: both portraits can stand beside it in 666 of the 1305
  lines.

## Movies: subtitles and the title card
Drawn at run time (`tools/subtitles.py`, tests: `tests/test_movies.py`). Movies re-encoded with burnt-in text would put the
game's own footage into the patch.
- `80065848` (`movie_start`) starts a movie; its place on the disc finds the row in `movie_table`. `80065618`
  (`movie_number`) reads the number of the frame just taken from the stream, 1 = the first: the clock. 15 frames a second.
- `80065C00` (`movie_frame`): a new frame begins to be shown. A subtitle that starts now is drawn once into two bitmaps
  (letters; letters with outline) behind the player's own block of memory, which is allocated larger for it.
- Pictures are 24 bits per pixel, decoded in columns 16 pixels wide. `800655C0` (`movie_column`) puts letters and outline into
  each column before `LoadImage` sends it. Row 196 on, SMALL font, at most two lines of 224 pixels, one line in the lower row.
- The title card in SINE01 is the title screen's logo 8 pixels lower. Frame 558-571: the kana fade in; 572-576 shield and
  四つの封印; cut after 611. The engine copies the bare crystal ball at frame 553-557, puts the copy over the kana, and blends
  the English title in over 5 frames.
- Texts: `script/movies.json`, start and end in seconds. `tools/subtitles.py` lists those above 21 letters a second.

## Lines the game only speaks
`script/voice.json` (D16): 169 spoken pieces of the event files that the Japanese game shows nowhere: most of Gil and Imaira, last
words, and the 44 shop greetings (events 132-176, D13). `tools/spoken.py` puts a portrait and a text in front of each when the
EVE file is packed (tests: `tests/test_spoken.py`; the list with sides: run it).
- The scripts need no change. The event player (state `80097A0E`) stops after every chunk and waits for op 25, except behind a
  portrait. The voice, a stop of its own before, gets the flag `4000` in its second half-word: `chain_state` (`8004EC14`)
  plays such a chunk right behind the one before, and skips it with it.
- Portraits come from the disc: the speaker's usual side, the height the other portrait leaves free. Speakers without one have
  their name in front of the line. When an added portrait took the place of one the original still shows, the original's comes
  back in front of the next line of its own (D26); two portraits in a row chain like one.

## Time to read
English takes longer to read than the voice takes to speak. `line_busy` (op 2B, `8002EA14`) keeps a line after its voice,
`page_read` a page before `[c]`, until 1.5 frames a letter and 20 more have passed since the last letter. Circle ends the
wait at once. Two scripts start the next line without an op 2B for the one that stands there (`ST06C_01`, `ST13B_01`): `next_stop`
(op 25, `8002E530`) holds until that line is typed and there was time to read it. A line and its voice are two stops, asked for by two ops 25 in
one frame (`06 2`, `25`): the second must go at once. While it holds, the op keeps state 2 (`stop_state`); with 0 op 06 took
it for done, and the voices of the scene came one line late. `tools/tour.py sheets` compares each voice's start with the
original's (`voices`). All 177 dialogue events run to their end untouched, 3.3% longer than in Japanese, 12 seconds in the worst one
(`tools/runs.py OUT --events`, on both discs).
