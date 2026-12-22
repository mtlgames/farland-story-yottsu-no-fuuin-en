# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build is next. `build/farland_en.bin` is built from `script/`, which has no English yet, so it equals the original.
- **Done:**
  - Phase 0 (2026-12-22): repo wired, tools fetched, original disc boots to the title menu, guard hook active.
  - Phase 1 (2026-12-22): recon written up in `docs/re/` (start at its README). `tests/test_recon.py` proves the facts marked (test) on the original disc; it extracts the disc to `work/disc/tree` when that is missing.
  - Phase 2 (2026-12-22): `tools/debug/warp.lua` reaches 445 scenes by name from a cold boot (every stage, event, reachable shop, menu, battle class and battle outcome, chests, Game Over, staff roll), shows any string in the game's own window (`view`, `eve`) and logs every string a run prints. `tools/debug/save.py` edits memory cards. `tools/scenes.py` proves all of it. How and why: `docs/re/debug.md`.
  - Settled on the way: the staff roll shows on screen as decoded; the PC-FX title (event 187) can never appear; the free RAM in `docs/re/files.md` stays untouched in battles, shops and saves.
  - Phase 3 (2026-12-22): `tools/build.py` rebuilds the disc byte for byte and moves files that outgrow their place (rules: `docs/re/files.md`, "Rebuilding the disc"). A disc with every file but the movies and streamed music moved ran 68 sample scenes; 66 shots equal the original's, the other two are a movie frame and a random attack. `tools/lzss.py` packs every LZSS block on the disc byte-identical. Not tried: moving an STR or XA file.
  - Phase 4 (2026-12-22): all 2046 strings are in `script/` as JSON (`tools/script.py`), with speaker, box, references, number offsets and copy lengths. `test_script` rebuilds all 180 files with text byte for byte from the Japanese and shows that no kana is left elsewhere on the disc (movies and music aside). About 20 strings phase 1 had missed are in; the developer battle menu is proven unreachable.
- **Next:** phase 5:
  - Font: proportional letters for font 2 (dialogue) and the menus (`docs/re/text.md`, "Printer and fonts").
  - Inserter: `game_files()` in `tools/script.py` lets event lines grow, but EXE and overlay strings only fit in place. Longer ones must move (free RAM and references: `docs/re/files.md`, field `refs`).
  - Fixed-length copies (field `copy`: person names 10 bytes, item names 16) and the number offsets (field `numbers`) need code patches when the English is longer or ordered differently.
  - Then the marker build and `boxes.py`: field `box` is the group.
- **Known hard parts for later phases:**
  - Dialogue box is only 116x66 px (9 x 4 characters in the original); lines are voiced and timed; line buffer 256 bytes.
  - 44 shop greetings (events 132-176) are voice only, on the plain map: they need subtitles like the movies, or a line in the dialogue box.
  - 18.5 minutes of voiced movies have no subtitles; the opening movie has Japanese drawn in the picture.
  - Battle messages exist twice with different wording: in the battle scene and on the map (battle animation off).
  - The staff roll (16 pages) and the movies' speech are not in `script/`: they are graphics and video work (`docs/re/graphics.md`, G5-G8).
- **Open bugs:** none.
- **Waiting on the user** (not blocking; defaults apply until answered):
  - Name spellings: `docs/re/names.md` has proposals. No official English names were found, and the PC-FX fan patch's spellings couldn't be read.
