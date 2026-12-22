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
- `emulator-qa.md` §Debug tool: quick warp before any debug tool exists: from a Lua frame hook, overwrite the New Game event's script pointer with another event's.
