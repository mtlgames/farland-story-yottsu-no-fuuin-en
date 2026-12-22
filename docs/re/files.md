# Files, formats and memory

## Disc
Track 1 is MODE2/2352 (user data at +24); tracks 2-5 are CD audio (`DA/*.DA`). 512 files. `tools/disc.py extract`
writes them to `work/disc/tree` plus mkpsxiso's `layout.xml`.

## File table (test)
The game never opens a file by name. `80099E40`..`8009AEF0` holds 532 entries `{u32 LBA, u32 size in bytes}`; a file
id is the index. `tools/disc.py table` prints it with names. STR and XA sizes count 2336 bytes per sector.

| id | Files |
|---|---|
| 000 | `TITLE.SP3` |
| 001-0B1 | `EVE/*.EVE` (177; event script n mostly opens file n + 1) |
| 0B2-0BD | `STR/SINE01..11.STR`, then `SINE01` again |
| 0BE-0C0 | `BGM/BGM00..02.XA` |
| 0C1-0C4 | `MAP/MAP_CHAR.PAC`, `MAP_KAO.SPT`, `MAPCNS.SP3`, `MAP.DAT` |
| 0C5-0CD, 0CE-0D6 | `MAP/MAP0..8.IMG`, `MAP0..8.CEL` |
| 0D7 | `UNI_STAR.UNT` (starting units) |
| 0D8 and up | `SP/HIT.SP3`, then `EF`, `BG`, `SP/*.DAT`, `BIN` and `SP/*.VAY` (battle voices), in the order the battle code wants |

**Consequence:** a file may grow or move if the build rewrites its table row(s). One file can have several rows
(`HEAL.SPT`, `SINE01.STR`): patch all rows with the old LBA. Not in the table: `SYSTEM.CNF`, the EXE, `DA/*.DA`,
and the unused `EF/YUKIN.SPT` and `SP/MEDUS2.DAT`. `800691FC` would rebuild the table from names; nothing calls it.

Loader: `800690F0(id, buf)` load, `80069150(id)` size, `80069194` busy, `800685E4(n, lba)` open a stream.
Whether some caller loads a file into a fixed-size buffer is **not checked** for every type; EVE files are streamed.

## Rebuilding the disc (test: `test_build`, `test_build_moved`)
`tools/build.py` packs `work/disc/tree` with mkpsxiso; without edits the image equals tracks 1-5 joined. `english()`
there returns the changed files. A file that still fits its sectors stays at its LBA; a larger one moves behind the last
movie, its old sectors are zeroed (valid sectors, not blank ones) and its table rows are rewritten. Nothing else
moves. The disc has about 80,000 free sectors (160 MB) up to 74 minutes.
`build.py --moved` grows and moves every file in the table except STR and XA; the warp scenes run on it.

## Containers and compression (verified: all files decode, images rendered and looked at)
- **EVE** (test: 177 files rebuild byte-identical): `u32 count`, then `{u16 type, u16 sub, u32 size, data, pad to 4}`.

  | type | sub | count | content |
  |---|---|---|---|
  | 0 | 0 | 1874 | voice / sound, SPU ADPCM |
  | 1 | 0-3 | 1305 | portrait, 256 colours (IMG format), before each text |
  | 2 | 0 | 191 | audio (guess: music or effects of the scene) |
  | 3 | 0, 1 | 604, 701 | text line, NUL-terminated; 0 = upper box, 1 = lower box |

  A line is portrait, text, voice. The 45 `STxxSyy.EVE` files are audio only, except one that holds one line.
- **LZSS** (`8005A61C(dst, src)`): `u24 size, u8 0 or 1`, then flag bytes LSB first: 1 = literal, 0 = `u16` with a
  10-bit ring position and 4-bit length - 3. 1 KB ring, zero-filled, starts at 3EE. This is Okumura's `LZSS.C` with
  N = 1024: `tools/lzss.py` repacks all 3827 blocks on the disc byte-identical (test: `test_lzss`). The `u8` is 1 in
  every one of them.
- **SP3** (`8005B4D4`): `u32 sprite table, u32 image offset`; there `s16` number of 16-colour CLUTs, `u16` number of
  256-colour CLUTs, the CLUTs, `u16 count`, images `{u16 tpage, u8 x, y, w (words), h (0 = 256), LZSS}`.
- **IMG** and EVE portraits: `u32, u16 w (words), u16 h`, 256-colour CLUT, LZSS at +208, 8bpp.
- **SPT / DAT**: `u8 h`, LZSS of h * 248 bytes, 4bpp.
- **MAP.DAT**: 32 `u32` offsets (the last is the end of the file), each an LZSS block of 804 bytes: `u16 w, h`, 32x32 `u16` cell numbers.
- **CEL**: 4-byte header, then 4 `u16` tiles per 16x16 cell. Tile t is at x = t // 32 * 8, y = t % 32 * 8 in the IMG
  (column by column). Tileset of each map: table `80097FE4`.
- **BIN**: battle overlays, raw MIPS code with strings and tables in front (`text.md`).
- **STR**: 256x240, 15 fps, with XA voice. ffmpeg decodes them.

## Memory map
| Range | Use | State |
|---|---|---|
| `80010000-8001F860` | scenario scripts | verified |
| `8001F860-800247C4` | read-only data: strings, jump tables | verified |
| `800247C4-8007EE58` | code (last `jr ra` at `8007EE50`) | verified |
| `8007EE58-800B3A88` | data: font 2 (`8007F110`), tables, names, file table, library data | verified |
| `800B3A88-800E03C8` | BSS, cleared by the start code (`80058C78`) | verified |
| `800E03C8-800E8000` | nothing found | see below |
| `800E8000`, `800EB800` | battle overlays, left and right fighter; slots of 3800 bytes, largest file 3088 | verified from pointers |
| `800EE86C-800F1000` | nothing found | see below |
| `800F1000-801FD000` | the game's heap (`80058D34`, called at `800257EC` with fixed bounds, 512 handles) | verified |
| `801FD000-801FFFF0` | stack | verified |

## Free space
| Where | Size | State |
|---|---|---|
| RAM `800E0420-800E8000` | 7BE0 (31 KB) | filled with A5 for 8000 frames of opening + stage 1 and 6000 of the ending: untouched, no static reference. libc's `InitHeap` (`8007ED4C`) gets this area but no `malloc` use was seen. Phase 2 repeated the test (`canary.lua`) in a battle with special attacks, a shop, a save and an event: untouched, verified. **Used:** the text engine and all English strings fill `800E0420-800E7000` ([engine.md](engine.md)), the debug tool `800E7000-800E7FFF` |
| RAM `800EE900-800F1000` | 2700 (9.9 KB) | same tests, untouched: verified. **Used:** the movies' subtitles |
| Heap start | any | raising the constant at `800257E0` gives a resident block; the heap is 1.07 MB, its peak use is unmeasured |
| EXE `80021B78-80021F96` | 41E | strings of the developer battle-test menu (先攻撃側...), which can't be reached (text.md): free. A jump table follows at `80021F98` |
| EXE `80099CC8-80099E20` | 158 | second copy of the person names; no reference in the EXE (test) or any overlay |
| EXE file | - | the original ends at `800B4000`. Ours is longer (923,648 bytes, to `800F1000`): it loads zeros over the BSS, which the start code clears anyway, and the engine behind it (verified) |
| Zero runs in the EXE (`8009AFA8`, `8009B9F8`) | - | **not free**: the CD and memory-card libraries write there |
| EVE and other files | unlimited | relocate and patch the file table; the disc has room |
