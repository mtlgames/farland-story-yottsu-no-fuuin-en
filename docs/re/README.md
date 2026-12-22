# Reverse-engineering notes

One file per subsystem. Every finding says how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely. Promote it to verified before code depends on it.

Addresses are RAM addresses for the dump in `rom.sha1`. The EXE (`SLPS_007.97`) loads at `80010000`, so
file offset = address - `8000F800`. `tests/test_recon.py` proves the facts marked (test).

| File | Covers | State |
|---|---|---|
| [files.md](files.md) | Disc, the EXE's file table, containers, LZSS, image and map formats, memory map, free space | verified; free space partly guessed |
| [text.md](text.md) | Encoding, control codes, where every string lives and what points at it, printer, fonts | verified |
| [engine.md](engine.md) | The English text engine: proportional fonts, string pools, tokens, rules for special strings, movie subtitles, spoken lines, time to read | verified on the marker disc and by tests |
| [scripts.md](scripts.md) | Scenario bytecode: which event shows which scene, how to start any event | decoding verified; some opcodes unnamed |
| [debug.md](debug.md) | The debug warp, string viewer, save editor; game state, units, menus, battles, save layout | verified by 445 scenes |
| [graphics.md](graphics.md) | Survey of all Japanese drawn as graphics, incl. movies and the staff roll | complete for every image on the disc |
| [names.md](names.md) | Cast, name sources, earlier versions and patches | sources listed; spellings are proposals |

Tools: `tools/disc.py` (extract, file table), `tools/build.py` (pack, move files), `tools/lzss.py` (compressor),
`tools/script.py` (all text to and from `script/`), `tools/textcodec.py` (bytes to script text), `tools/english.py`
(English to bytes and pixels), `tools/engine.py` (engine and strings into the EXE), `tools/font.py` (sample sheet),
`tools/markers.py` (marker texts), `tools/boxes_check.py` (width gate, `docs/boxes.tsv`),
`tools/exeasm.py` (disassembly, xrefs), `tools/exe_strings.py` (phase-1 string survey, reference finder),
`tools/formats.py` (containers, LZSS, images; `sweep DIR` renders everything), `tools/scripts_dis.py`,
`tools/credits_pages.py`, `tools/decomp.py` (a function as pseudo-C), `tools/scenes.py` and `tools/debug/warp.lua`
(any scene), `tools/debug/save.py` (memory cards), `tools/debug/canary.lua` (is this RAM free?).
