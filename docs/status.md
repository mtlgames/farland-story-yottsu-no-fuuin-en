# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate is next. `build/farland_en.bin` has the English engine, menus and system messages; story, names, items and graphics are still Japanese.
- **Done:**
  - Phase 0 (2026-12-22): repo wired, tools fetched, original disc boots to the title menu, guard hook active.
  - Phase 1 (2026-12-22): recon written up in `docs/re/` (start at its README). `tests/test_recon.py` proves the facts marked (test) on the original disc; it extracts the disc to `work/disc/tree` when that is missing.
  - Phase 2 (2026-12-22): `tools/debug/warp.lua` reaches 445 scenes by name from a cold boot (every stage, event, reachable shop, menu, battle class and battle outcome, chests, Game Over, staff roll), shows any string in the game's own window (`view`, `eve`) and logs every string a run prints. `tools/debug/save.py` edits memory cards. `tools/scenes.py` proves all of it. How and why: `docs/re/debug.md`.
  - Settled on the way: the staff roll shows on screen as decoded; the PC-FX title (event 187) can never appear; the free RAM in `docs/re/files.md` stays untouched in battles, shops and saves.
  - Phase 3 (2026-12-22): `tools/build.py` rebuilds the disc byte for byte and moves files that outgrow their place (rules: `docs/re/files.md`, "Rebuilding the disc"). A disc with every file but the movies and streamed music moved ran 68 sample scenes; 66 shots equal the original's, the other two are a movie frame and a random attack. `tools/lzss.py` packs every LZSS block on the disc byte-identical. Not tried: moving an STR or XA file.
  - Phase 4 (2026-12-22): all 2046 strings are in `script/` as JSON (`tools/script.py`), with speaker, box, references, number offsets and copy lengths. `test_script` rebuilds all 180 files with text byte for byte from the Japanese and shows that no kana is left elsewhere on the disc (movies and music aside). About 20 strings phase 1 had missed are in; the developer battle menu is proven unreachable.
  - Phase 5 (2026-12-22): the English text engine (`asm/engine.asm`, `tools/engine.py`; how it works: `docs/re/engine.md`): proportional fonts, strings of any length, tokens in place of cut names. `tools/build.py --markers` makes a disc where every untranslated string shows its id; its tours reached every box, and `docs/boxes.tsv` holds each box's size with a picture (`work/qa/shots/`, made by `tools/box_shots.py`, not in git). 18 new debug scenes force the rare messages (memory card errors, refusals, class change). The 160 menu and system strings are in English already.
- **Next:** phase 6:
  - Settle the names in `glossary.md` from `docs/re/names.md` first, then the script in batches: 1305 event lines, items and their descriptions, attack names. Enter with `tools/script.py enter FILE.tsv`; `tools/boxes_check.py` is the width gate.
  - Graphics text beside it (`docs/re/graphics.md`): the command menus, the 直接 / 間接 range marks (G4), title, chapter and staff roll pictures.
- **Known hard parts for later phases:**
  - Dialogue: 113 pixels, 5 lines a page, about 115 letters; lines are voiced and timed.
  - Attack names follow "X casts a spell!" directly: each starts with `\n[_][_]` (the lint checks it).
  - Battle sentences are built from pieces; where one piece serves two sentences, field `en_at` gives a place its own English.
  - The game relies on Japanese text filling its rows in two known places, the quantity list and the refused trade (both fixed). Compare every menu with the original side by side, not the English alone.
  - 44 shop greetings (events 132-176) are voice only: they get a line in the dialogue box (D13), not built yet.
  - 18.5 minutes of voiced movies need subtitles drawn at run time (D12; plan in `docs/re/engine.md`, not built yet); the opening movie has Japanese drawn in the picture.
  - Battle messages exist twice with different wording: in the battle scene and on the map (battle animation off).
  - The staff roll (16 pages) and the movies' speech are not in `script/`: they are graphics and video work (`docs/re/graphics.md`, G5-G8).
- **Open bugs:** none.
- **Waiting on the user** (not blocking; defaults apply until answered):
  - Name spellings: `docs/re/names.md` has proposals. No official English names were found, and the PC-FX fan patch's spellings couldn't be read.
