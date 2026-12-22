# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/small.txt` | drawn for this project | same as the repo | yes | dialogue, status labels (SMALL) | - |
| BIG, no file | the game's own 7x13 letters (`80091CE8`), read from the user's EXE when building (`tools/font.py`) | the game's | the 94 glyphs, repacked, are in the patch as part of the changed EXE | menus, battle messages | ink widths instead of fixed cells; digits stay 8 pixels |
