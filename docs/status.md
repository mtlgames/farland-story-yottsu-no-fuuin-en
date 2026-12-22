# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator is next. `build/farland_en.bin` holds everything: the script, the redrawn graphics, the lines the Japanese game only speaks, the movie subtitles and the English title card. The text is final (`docs/polish.md` is ticked).
- **Done:**
  - Phase 0 (2026-12-22): repo wired, tools fetched, original disc boots to the title menu, guard hook active.
  - Phase 1 (2026-12-22): recon written up in `docs/re/` (start at its README). `tests/test_recon.py` proves the facts marked (test) on the original disc; it extracts the disc to `work/disc/tree` when that is missing.
  - Phase 2 (2026-12-22): `tools/debug/warp.lua` reaches 445 scenes by name from a cold boot (every stage, event, reachable shop, menu, battle class and battle outcome, chests, Game Over, staff roll), shows any string in the game's own window (`view`, `eve`) and logs every string a run prints. `tools/debug/save.py` edits memory cards. `tools/scenes.py` proves all of it. How and why: `docs/re/debug.md`.
  - Settled on the way: the staff roll shows on screen as decoded; the PC-FX title (event 187) can never appear; the free RAM in `docs/re/files.md` stays untouched in battles, shops and saves.
  - Phase 3 (2026-12-22): `tools/build.py` rebuilds the disc byte for byte and moves files that outgrow their place (rules: `docs/re/files.md`, "Rebuilding the disc"). A disc with every file but the movies and streamed music moved ran 68 sample scenes; 66 shots equal the original's, the other two are a movie frame and a random attack. `tools/lzss.py` packs every LZSS block on the disc byte-identical. Not tried: moving an STR or XA file.
  - Phase 4 (2026-12-22): all 2046 strings are in `script/` as JSON (`tools/script.py`), with speaker, box, references, number offsets and copy lengths. `test_script` rebuilds all 180 files with text byte for byte from the Japanese and shows that no kana is left elsewhere on the disc (movies and music aside). About 20 strings phase 1 had missed are in; the developer battle menu is proven unreachable.
  - Phase 5 (2026-12-22): the English text engine (`asm/engine.asm`, `tools/engine.py`; how it works: `docs/re/engine.md`): proportional fonts, strings of any length, tokens in place of cut names. `tools/build.py --markers` makes a disc where every untranslated string shows its id; its tours reached every box, and `docs/boxes.tsv` holds each box's size with a picture (`work/qa/shots/`, made by `tools/box_shots.py`, not in git). 18 new debug scenes force the rare messages (memory card errors, refusals, class change). The 160 menu and system strings are in English already.
  - Phase 6 (2026-12-23): all 2448 lines are in English: 1305 event lines, names, items, attacks, messages, and two new files made by listening: `script/voice.json` (169 lines the Japanese game speaks without showing them, D16) and `script/movies.json` (233 timed subtitles). Every batch and every chapter was read by an independent reviewer (`tools/review.py`); what they found is fixed. `tools/translated.py` checks it all; its story verdicts are in `work/qa/story/`, not in git (a fresh clone has to run `tools/review.py story` first).
  - The graphics text is redrawn by `tools/gfx.py` when the disc is built (`docs/re/graphics.md`).
  - Phase 7 (2026-12-23): spoken-only lines stand in the dialogue box with portrait or name (`tools/spoken.py`), subtitles and the English title card are drawn over the movies at run time (`tools/subtitles.py`), and a line stays until there was time to read it (`docs/re/engine.md`, last three sections; D19-D22). All 177 dialogue events play to their end untouched (`tools/runs.py OUT --events`), 3.3% longer than on the original. `tools/inserted.py` is the phase's check; its `tools/limits.py` compares every sector of the disc and every changed word of the EXE with the original.
- **Next:** phase 8:
  - Visual QA by sheets and `qa_gate.py` (skill, `references/emulator-qa.md`). `tools/runs.py OUT SCENE:FRAMES:EVERY ..` shoots several scenes at once.
  - Look with care at what is new since the last tour: events with spoken-only lines (`python -X utf8 tools/spoken.py` lists them), the shop greetings (events 132-176), subtitles over bright pictures.
  - Not looked at yet: the page breaks `[k40][c]` inside long spoken-only lines, against the voice. No picture shows them; listen, or compare the voice's length.
  - A changed line makes its chapter's story verdict void: run `tools/review.py story`, then `tools/translated.py`.
- **Known hard parts for later phases:**
  - Dialogue: 113 pixels, 5 lines a page, about 115 letters; lines are voiced and timed.
  - Attack names follow "X casts a spell!" directly: each starts with `\n[_][_]` (the lint checks it).
  - Battle sentences are built from pieces; where one piece serves two sentences, field `en_at` gives a place its own English.
  - The game relies on Japanese text filling its rows in two known places, the quantity list and the refused trade (both fixed). Compare every menu with the original side by side, not the English alone.
  - Battle messages exist twice with different wording: in the battle scene and on the map (battle animation off).
- **Open bugs:** none in the build. Left out: a prayer in SINE09 (about 75-81 s) whose words can't be made out has no subtitle.
- **Waiting on the user** (not blocking; defaults apply until answered):
  - Names are settled as in `glossary.md` (D14); no official English spellings were found.
  - The title logo: the game's logo was already English (FARLAND STORY). The kana under it and 四つの封印 were replaced by "The Four Seals" (D15). If the Japanese subtitle should stay, take `TITLE.SP3` out of `gfx.files()`.
  - Staff and voice actors' names in the staff roll (`gfx/staff.txt`) are the most likely readings of the kanji; no source for them was found. Corrections are welcome.
