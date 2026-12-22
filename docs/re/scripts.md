# Scenario scripts

199 events of `u16` bytecode at `80010054-8001F860`, pointer table `80093C58[event]`. `tools/scripts_dis.py` lists
them all (test: every script decodes to its end). Interpreter `8002A078`, start an event `8002A4B0(id)`, opcode
handlers `80094AA8` (107). Scripts hold **no text**; they open EVE files, which do.

After an event's `FFFF` can come subroutines, called with `07 pc` and left with `08`.

## Opcodes that matter here
| Op | Meaning | State |
|---|---|---|
| 01 v,x / 04 v,.. / 05 / 0C / 0D | set variable / if / switch / begin / end | verified |
| 06 n | do the next op, or the next 0C..0D block, n times | verified: with it the stops of the scripts equal the stops of the EVE files in 171 of 184; the other 13 branch. It counts an op as done when the op returns with state 0 (half-word +8 of the task); one that waits must hold another value there |
| 04's test | `04 v op n`: op 10 v <= n, 11 v >= n, 12 not equal, 13 v > n, 14 v < n, 15 equal (`80031F04`) | verified from the code |
| 2A | like 25, but the line is skipped, not played (branches: a line for another hero) | verified from the code (player state 6) |
| 2F v | v = the unit that set the event off, 0-based | verified in the emulator |
| 07 pc, 08 | call, return | verified |
| 0A n | wait n frames | verified |
| 24 n, 25, 26 | open EVE file n (0 = ST01A), play its next line, close | verified in the emulator |
| 33 x,y,cell | write one map cell (treasure, doors, and the whole staff roll) | verified by rendering the roll |
| 3C n | play movie n (0 = SINE01) | verified in the emulator |
| 48 n, 49 n | load map n, its tileset | verified |
| 53 n | set the stage number | verified |
| 65 cell | fill the map | verified from the roll |
| 2D x,y | scroll | verified from the roll |
| 36 n | music (guess) | guess |
| 1B unit,pose / 20 unit,x,y / 22 unit,x,y | show a unit's sprite / walk it / place it | verified from the handlers |
| 1E | stop the music; the stage loader waits for it | verified |
| 2B | wait until the voice is over, or circle; the English engine adds time to read (engine.md) | verified in the emulator |
| 46, 47 | hide the map (black behind the dialogue), show it | verified in the emulator (event 53) |
| 38 | the stage is won | verified in the emulator |
| 0F, 1D, 37, 3D, 3E, 4D, 4F, 50, 55, 69 | fades, palette... | unnamed |

## Events
| Event | What |
|---|---|
| 0 | New Game: movie SINE02, then ST01A |
| 1-176 | the EVE scenes, in file order for most (24 n is the authority); 176 = last battle |
| 35, 39 | in no stage table (guess: unused); 34 opens 35's file itself. 90-93 are the same script as 94 | 
| 177-186 | the other movies; **186 = ending movie SINE11, then the staff roll** |
| 187 | the PC-FX version's logos, SINE01, title loop and an 18-page staff roll: never started (graphics.md) |
| 188, 189 | Game Over (map 29), The End (map 27) |
| 190 | per-stage dispatcher |
| 191-198 | treasure chests and doors |

Which event a stage starts, and when: table `8009594C[stage]` (25 stages), rows `{u16 condition, u16 event, u32 ptr}`
ending in `FFFF`; conditions are tested at `8002BD58`.

## Reaching a scene
Any event, stage, menu, shop or battle by name: [debug.md](debug.md).

A line in a script is `06 2, 25, 2B`: play the EVE file's next two stops (portrait and text; voice), wait for the voice. The
first 25 after `24 n` only gets the file ready. (verified: the `eve` scene builds its script this way)
