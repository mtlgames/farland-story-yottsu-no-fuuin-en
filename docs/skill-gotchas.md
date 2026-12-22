# Skill gotchas

One line each: the skill reference file it belongs in, then the fact. A retro greps this across repos.

- `setup.md` (GUI keyboard check): the PCSX-Redux qa-2 window can be checked unattended: `humanqa.bring_to_front(pid)`, then `keybd_event` for the Left arrow only while the foreground window's PID is the emulator's (a stray Enter could submit something in another window), with a Lua `GPU::Vsync` listener that writes `pads[1].getButton(...)` to a file.
- `setup.md`: `setup_repo.py --rom` pins one file. For a multi-track disc add the audio tracks' lines to `rom.sha1` by hand.
- `emulator-qa.md` §PCSX-Redux: `emu.py --selfcheck` needs `--mash-key start --frames 2400` on a disc whose logos run past the default 900 frames.
- `platform-ps1.md`: `dumpsxiso -l` still extracts the whole disc into the current folder; it is not a listing-only mode.
- `platform-ps1.md`: `fetch_emu.py mkpsxiso` leaves `dumpsxiso.exe` in a versioned subfolder; find it with `rglob`, don't hard-code the path.
- `platform-ps1.md`: to decode an unknown script bytecode, run the game's own opcode handlers in unicorn and read how far the script pointer moved. Map PS1 RAM at physical 0 (unicorn's MIPS strips the 8000_0000 segment itself), and patch out handlers' calls.
- `platform-ps1.md`: STR and XA sizes in a game's own file table can count 2336 bytes per sector where ISO 9660 says 2048.
- `graphics.md` §Survey: a staff roll can be map cells written by the scenario script. A tileset full of kanji with an empty map is the sign: decode the cell-write opcode and render its pages.
- `platform-ps1.md`: `m2c` (github.com/matt-kempster/m2c) turns a whole PS1 EXE into readable pseudo-C in about a minute, given a small disassembly wrapper (`tools/decomp.py`); far faster than reading MIPS for menus, saves and game state.
- `emulator-qa.md` §Debug tool: look in the unit/party data files for the developers' own test party before building one; here every stage had one and a single branch patch placed it.
- `emulator-qa.md` §Debug tool: a Lua patch made while the EXE is still loading is overwritten by the next sectors. Wait for the EXE's last non-zero word, not just for the word being patched.
- `emulator-qa.md` §Debug tool: logging every string from the game's print function (ring buffer in free RAM, read once a frame) needs no `--debugger` and gives each scene a check on what it says. Look for a second printer: battles had their own.
- `emulator-qa.md` §Debug tool: `scene_states.py` always runs a scene to `--frames`. Calling `L.stop()` in the warp once the proof has held for 40 frames, or once the scene has failed, cuts a 9000-frame budget to what the scene needs.
- `emulator-qa.md` §Debug tool: "some string was printed" is a weak proof for an event: a turn banner printed after the event had skipped itself passed for it. Demand a string from the event's own file, and list the events without text from the data. Look at the shots as well: the byte flag alone called a black Game Over screen reached.
- `emulator-qa.md` §Debug tool: a script started by a warp lacks what its trigger would have left (story flags tested on its first line, the acting unit's number); read the first condition from the script and set it.
- `emulator-qa.md` §Debug tool: a Lua `while` loop over game tables on frame 1 reads zeros and never ends; the run looks like an emulator that failed to start (empty log, no shots).
- `emulator-qa.md` §PCSX-Redux: `memcard1.mcd` is written well after the game says the save is done; 400 more frames gave an all-zero card, 1500 a good one.
- `emulator-qa.md`: with several projects on one machine, stop emulators only by the PID your own `emu.py` run printed; a process list doesn't show reliably whose they are.
- `platform-ps1.md` §Disc rebuild: a grown file can go behind the last file of the data track (repeat its `<dir name>` with the `<file>` in it, in front of the closing empty sectors) with a `<dummy type="0">` at its old place; every other LBA stays, so the patch is small and savestates stay valid. mkpsxiso merges the repeated `<dir>`.
- `platform-ps1.md` §Archives: an LZSS with a zero-filled ring starting at N - 18 is Okumura's `LZSS.C`; port it with its binary tree and blocks repack byte-identical (3827 of 3827 here, N = 1024). A longest-match search alone can pick another of several equal matches.
- `pipeline.md` §Extract: a filter on "clean text" (all full-width, or enough kana) missed about 20 strings mixed with ASCII or half-width kana, or standing right behind a pointer. Parse the whole text range instead, skip only jump tables and listed data, and let a test scan the rest of the file for kana.
- `platform-ps1.md`: a `lui` + `addiu` reference finder must forget a register once something else is loaded into it (keep it through `addu at, at, index`). Ours didn't and gave 60 false references near `80020000`, from struct offsets.
- `platform-ps1.md`: a jump table entry can start with a 00 byte (`80036B00`); test for a pointer before skipping zeros, or the rest of the table reads as a string.
- `pipeline.md` §Extract: find the game's number writer and fixed-length copy routine and list all their calls: that gives every digit offset and every silent length limit at once, and a test can demand that no call is left unexplained.
- `translation.md`: event files that store a portrait before each line give the speaker for free: hash the portraits, look at one contact sheet beside sample lines, and name them once.
- `platform-ps1.md`: free RAM behind the BSS can be loaded with the program: lengthen the PS-X EXE (t_size) up to it. The start code clears the BSS anyway, `SYSTEM.CNF` finds the file by name, and no loader hook is needed.
- `platform-ps1.md`: games that copy names into fixed columns and size windows by strlen: put a 3-byte token in the buffer that the printer expands, padded to the cells the text covers. No name is cut and no buffer or window code changes. A token padded inside a list row can still overrun the row's buffer: log each text's length in memory, not only its pixels.
- `platform-ps1.md`: armips `equ` names and labels share one namespace without regard to case: `ITEM_TEXT equ` and `item_text:` collide with a misleading parse error.
- `platform-ps1.md`: run new engine routines under Unicorn in a unit test. It raises on unaligned loads, which PCSX-Redux's recompiler lets pass.
- `emulator-qa.md` §Debug tool: scene checks that look for Japanese bytes, string addresses or fixed boot frames break on the English build. Key them on the window's position and wait for the title menu's own text.
- `translation.md`: the Write tool strips blanks at line ends too, so TSV texts such as "Stage " lose theirs. Give the script a visible code for an edge blank.
- `emulator-qa.md` §Debug tool: quick warp before any debug tool exists: from a Lua frame hook, overwrite the New Game event's script pointer with another event's.
- `pipeline.md` §Marker: put a glyph torture line in the marker build, and test the hooked printer with every character. A MIPS delay slot (`beq a, b, x` / `li b, ..`) sent "/" to the game's code, which looked right in the menu font and was blank only in the dialogue font.
- `pipeline.md` §Marker: a print call that doesn't clear its window can depend on the Japanese filling the row (the overflow turned the page). A shorter English prompt leaves the cursor in the middle, and the next text starts there.
- `emulator-qa.md` §Hooks: `emu.py --var` refuses the names of driver globals (`SHOTS`); the run ends at once without a picture, so read its last line.
