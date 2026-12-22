# Skill gotchas

One line each: the skill reference file it belongs in, then the fact. A retro greps this across repos.

- `setup.md` (GUI keyboard check): the PCSX-Redux qa-2 window can be checked unattended: `humanqa.bring_to_front(pid)`, then `keybd_event` for the Left arrow only while the foreground window's PID is the emulator's (a stray Enter could submit something in another window), with a Lua `GPU::Vsync` listener that writes `pads[1].getButton(...)` to a file.
- `setup.md`: `setup_repo.py --rom` pins one file. For a multi-track disc add the audio tracks' lines to `rom.sha1` by hand.
- `emulator-qa.md` §PCSX-Redux: `emu.py --selfcheck` needs `--mash-key start --frames 2400` on a disc whose logos run past the default 900 frames.
- `platform-ps1.md`: `dumpsxiso -l` still extracts the whole disc into the current folder; it is not a listing-only mode.
