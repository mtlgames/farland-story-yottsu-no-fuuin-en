# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next. No build yet.
- **Done:**
  - Phase 0 (2026-12-22): repo wired, tools fetched, original disc boots to the title menu, guard hook active.
  - Phase 1 (2026-12-22): recon written up in `docs/re/` (start at its README). `tests/test_recon.py` proves the facts marked (test) on the original disc; it extracts the disc to `work/disc/tree` when that is missing.
- **Next:** phase 2, warps to every scene, menu and ending.
  - `tools/debug/event.lua` already starts any scenario event from a cold boot (`EVENT=n`, optional `MAP=stage`) with `tools/routes/newgame.txt`. Missing: a stage start with a sensible party, and shop, battle, level-up, save/load, Game Over and staff roll without play. `docs/re/scripts.md` lists the memory to set.
  - Check there: the staff roll on screen (so far only decoded from script 186), whether script 187 ever shows the PC-FX title map, what the menu labels 攻／回 and ためる do.
  - Run `tools/debug/canary.lua` in a battle, a shop and a save before trusting the free RAM in `docs/re/files.md`.
- **Known hard parts for later phases:**
  - Dialogue box is only 116x66 px (9 x 4 characters in the original); lines are voiced and timed; line buffer 256 bytes.
  - 18.5 minutes of voiced movies have no subtitles; the opening movie has Japanese drawn in the picture.
  - Some messages have digits poked in at fixed byte offsets; list the offsets in phase 4.
  - An LZSS compressor is needed before any graphic can go back in.
- **Open bugs:** none.
- **Waiting on the user** (not blocking; defaults apply until answered):
  - Name spellings: `docs/re/names.md` has proposals. No official English names were found, and the PC-FX fan patch's spellings couldn't be read.
