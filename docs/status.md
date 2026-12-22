# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next. No build yet.
- **Done:**
  - Phase 0 (2026-12-22): repo wired, tools fetched, original disc boots to the title menu, guard hook active.
  - Phase 1 (2026-12-22): recon written up in `docs/re/` (start at its README). `tests/test_recon.py` proves the facts marked (test) on the original disc; it extracts the disc to `work/disc/tree` when that is missing.
  - Phase 2 (2026-12-22): `tools/debug/warp.lua` reaches 445 scenes by name from a cold boot (every stage, event, reachable shop, menu, battle class and battle outcome, chests, Game Over, staff roll), shows any string in the game's own window (`view`, `eve`) and logs every string a run prints. `tools/debug/save.py` edits memory cards. `tools/scenes.py` proves all of it. How and why: `docs/re/debug.md`.
  - Settled on the way: the staff roll shows on screen as decoded; the PC-FX title (event 187) can never appear; the free RAM in `docs/re/files.md` stays untouched in battles, shops and saves.
- **Next:** phase 3, identity build: unpack the disc and rebuild it byte for byte, as a test (`tools/mkpsxiso/`, `tools/disc.py`).
- **Known hard parts for later phases:**
  - Dialogue box is only 116x66 px (9 x 4 characters in the original); lines are voiced and timed; line buffer 256 bytes.
  - 44 shop greetings (events 132-176) are voice only, on the plain map: they need subtitles like the movies, or a line in the dialogue box.
  - 18.5 minutes of voiced movies have no subtitles; the opening movie has Japanese drawn in the picture.
  - Some messages have digits poked in at fixed byte offsets; list the offsets in phase 4.
  - Battle messages exist twice with different wording: in the battle scene and on the map (battle animation off).
  - An LZSS compressor is needed before any graphic can go back in.
- **Open bugs:** none.
- **Waiting on the user** (not blocking; defaults apply until answered):
  - Name spellings: `docs/re/names.md` has proposals. No official English names were found, and the PC-FX fan patch's spellings couldn't be read.
