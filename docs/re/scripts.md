# Scenario scripts

199 events of `u16` bytecode at `80010054-8001F860`, pointer table `80093C58[event]`. `tools/scripts_dis.py` lists
them all (test: every script decodes to its end). Interpreter `8002A078`, start an event `8002A4B0(id)`, opcode
handlers `80094AA8` (107). Scripts hold **no text**; they open EVE files, which do.

After an event's `FFFF` can come subroutines, called with `07 pc` and left with `08`.

## Opcodes that matter here
| Op | Meaning | State |
|---|---|---|
| 01 v,x / 04 v,.. / 05 / 06 n / 0C / 0D | set variable / if / switch / loop / begin / end | verified |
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
| 0F, 1D, 1E, 2B, 37, 3D, 3E, 4D, 4F, 50, 55, 69 | fades, units, palette... | unnamed |

## Events
| Event | What |
|---|---|
| 0 | New Game: movie SINE02, then ST01A |
| 1-176 | the EVE scenes, in file order for most (24 n is the authority); 176 = last battle |
| 177-186 | the other movies; **186 = ending movie SINE11, then the staff roll** |
| 187 | logos, SINE01 and title loop; it also holds a second, 18-page copy of the staff roll (guess: unused) |
| 188, 189 | Game Over (map 29), The End (map 27) |
| 190 | per-stage dispatcher |
| 191-198 | treasure chests and doors |

Which event a stage starts, and when: table `8009594C[stage]` (25 stages), rows `{u16 condition, u16 event, u32 ptr}`
ending in `FFFF`; conditions are tested at `8002BD58`.

## Reaching a scene (for phase 2)
- `tools/debug/event.lua --var EVENT=n [--var MAP=stage]` with `tools/routes/newgame.txt`: any event from a cold boot,
  about 27 s of game time after power-on. Used for events 177, 178, 184, 186-189, 191.
- Stage number `800DA3C8`; units `800DD98C`, 48 records of 28 bytes; live map `800D90D0`; script variables `800BE0E4`.
- Save writer `800444BC`, reader `8004487C`: stage, units (540), variables (400), map (804).
- Still to find: a way to start a stage with a sensible party, and shop, battle and level-up screens without play.
