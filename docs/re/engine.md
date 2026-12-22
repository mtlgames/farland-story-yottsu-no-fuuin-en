# English text engine

`asm/engine.asm` (code), `tools/engine.py` (assembles it, places the strings, patches the references), `tools/english.py`
(script text to bytes, and its width in pixels), `tools/font.py` (fonts). Tests: `tests/test_engine.py` runs the routines
under Unicorn. All verified in the emulator with the marker disc (`tools/build.py --markers`).

## Memory
The EXE file is longer than the original: the console loads `800B3A80-800E7000` with it, so engine and strings stand in RAM
the game never uses (files.md, Free space). The variables in between load as zeros. The EXE moves to a new place on the
disc for that; `SYSTEM.CNF` finds it by name.

| From | What |
|---|---|
| `800E0420` | code, both fonts, the dialogue line buffer (768 bytes) |
| `800E2000` | strings with codes only the game's printer knows (`[c]`, `[k]`, `[w]`, `[n]`), and attack names too long for their overlay |
| `800E2C00-800E7000` | all other strings ("token pool", 17,408 bytes) |
| `800E7000-800E7FFF` | debug tool only |

`python -X utf8 tools/engine.py` prints how full the two pools are. Old string slots are zeroed: a missed reference shows
as nothing, not as Japanese.

## Letters
`80028958` in the printer jumps to `print_char`. ASCII `21-7E` is drawn from proportional fonts with the shadow one pixel
right and down: BIG for the game's fonts 0 and 1, SMALL (line pitch 13, five lines) for dialogue. Digits are 8 pixels wide
in BIG, so numbers stay in their columns. Everything else, two-byte characters too, goes the game's own way.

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
- `80049250`: the class change message is one sentence now instead of four columns.

## Rules for the English of special strings (the build checks them)
- A string the game writes numbers into (field `numbers`) needs the same runs of zeros in the same order; they may move.
  `place` patches every offset, also where the code gets the string's start by subtracting one.
- `8001FE10`, `8001FE28`, `8002137C` stay in place and keep their byte positions (`FIXED_SHAPE`).
- Choices (Yes / No) stand under a highlight bar with fixed cells: place them with `[@N]` as in the strings that are done.
- The window printer clears the window only when its fifth argument isn't 0. At `8004A9DC` (trade refused) it was 0, and the
  Japanese worked because the prompt before it filled the line, which turned the page. The engine sets it.
- `[w4]` is a speed for Japanese letters; the build halves it. Dialogue runs at 2 frames per letter (was 4).
- Dialogue: 113 pixels, 5 lines, 767 bytes. The window can't grow: both portraits can stand beside it in 666 of the 1305
  lines.

## Movies: the plan for subtitles (not built yet)
Drawn at run time. Movies re-encoded with burnt-in text would put the game's own footage into the patch.
- `8002F6F4` is the script command: movie number, then `80065848` starts it, `800658FC` tells when it is over.
- `800655DC` takes the next frame from the stream; its header (at `[sp+14]`) has the frame number at +8: the clock.
- Pictures are 24 bits per pixel, decoded in columns 16 pixels wide. `800655C0` uploads each one with `LoadImage`
  (`8007B1CC`): hook there and draw the letters into the column before it goes.
- The text is in `script/movies.json`: movie, start and end in seconds, speaker, at most two lines (`batches.width_problems`).
- The title card inside SINE01 (whole at about 39 s; when it fades in is still to be measured) is the same picture as the title
  screen: paint the English one (`gfx.title()`) over those frames.

## Lines the game only speaks: the plan (not built yet)
`script/voice.json` (D16): 169 spoken pieces of the event files that the Japanese game shows nowhere: most of Gil and Imaira, last
words, and the 44 shop greetings (events 132-176, D13). `after` says how many texts of the file come before the voice.
- In events the file already has a dialogue window: put a text chunk in front of the voice chunk when the EVE file is packed, and
  the event's script needs the commands that show a text (`24 n`, `25`, `26`) at that place, as the debug tool's `eve` scene does.
- The shop greetings are voice on the plain map; they need the window opened and closed as well.
