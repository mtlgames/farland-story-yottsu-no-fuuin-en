# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/small.txt` | drawn for this project | same as the repo | yes | dialogue, status labels (SMALL) | - |
| BIG, no file | the game's own 7x13 letters (`80091CE8`), read from the user's EXE when building (`tools/font.py`) | the game's | the 94 glyphs, repacked, are in the patch as part of the changed EXE | menus, battle messages | ink widths instead of fixed cells; digits stay 8 pixels |
| `gfx/title_text.png` | Stint Ultra Condensed (`fonts/stint/`, https://github.com/google/fonts/tree/main/ofl/stintultracondensed, fetched 2026-12-23) | SIL OFL 1.1 (`fonts/stint/OFL.txt`) | yes: pictures made with an OFL font are free of its terms; the font file itself isn't in the patch | "The Four Seals" on the title screen | widened strokes, scaled to 82x18 (`tools/gfx.py --letters`) |
| `tools/gfx.py` (sword, bow) | drawn for this project | same as the repo | yes | range marks | - |
