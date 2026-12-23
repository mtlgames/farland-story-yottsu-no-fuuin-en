# Playtester brief - Farland Story: Yottsu no Fuuin (PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the repo, no
git, no subagents. The moment you find an issue, append its checklist line (format under Report) to `SESSION/report.md`
with your file-write tool, so it survives if your run stops early; then return the whole report as your final message. If
the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- A session dir of your own, a start state, a goal ("play stages 3 to 5"), a turn budget. Stop at the goal or the budget.
- `glossary.md` for names, `docs/synopsis.md` for the story. Read both in parts (offset and limit): long outputs are cut.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
Run from the repo root. `PLAY` is `python -X utf8 "$(python tools/skill.py)/scripts/play.py"`.
```
PLAY SESSION --rom build/farland_en.cue --state work/qa/campaign/st03.sstate --script tools/debug/cheat.lua   # once
PLAY SESSION circle                              # press, wait 60 frames
PLAY SESSION right right down --gap 12           # move the cursor three cells
PLAY SESSION circle circle circle --gap 240 --every 80     # dialogue: several pages, contact sheets
PLAY SESSION --wait 600 --every 100              # let the enemies' turn run
PLAY SESSION --back 2                            # undo 2 steps
```
Each call prints one PNG path (more with `--every`). Read the PNG, then decide the next press; never read a PNG in the same
batch of tool calls as the command that makes it. One to four presses a call unless you know the screen.

## The game
A strategy RPG on a map of cells. Circle confirms, cross cancels.
- Your turn: move the cursor onto a hero with the d-pad (one press, one cell), circle opens the action menu (Move, Attack,
  Item, Weapon, Trade, Wait ...; only what is possible is offered). After a move a shorter menu asks for Attack or Wait.
- Cross on an empty cell opens the system menu (end turn, unit list, save, load, settings, map). Cross on a unit shows its
  status.
- "End turn" hands over to the enemies. Their turn runs by itself; fights play in a separate scene with messages.
- A stage is won by beating its boss, now and then by reaching a place or beating everybody. Story scenes start when
  somebody dies or a place is reached. Then the next stage begins.
- Dialogue is voiced and goes on by itself; circle turns the page at once. Start skips the whole scene: don't use it.
- The cheat is on (`tools/debug/cheat.lua`): your party can't die, enemies on the map fall in one hit, and a hero walks very
  far in one move. So send one or two strong heroes straight at the boss, and spend your calls on text. Don't report what
  follows from the cheat.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page
  that ends mid-sentence with nothing after it, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the option does
  (check by choosing it), an answer that doesn't match its question, a line that doesn't fit who speaks or what just happened.
- Freezes, black screens that stay, a cursor that doesn't move, input that does nothing, numbers that can't be right.
- Several testers share one scratchpad: a wrapper script or note there carries your session's name (`play_p12.sh`, never `p.sh`).
- Not defects: voices in Japanese; blanks before a number in messages on the map ("reached level   9!"); shopkeepers' lines without a portrait or a name (D20: they have none on the disc); two-letter marks and icons listed in `docs/visual-qa-brief.md`; blur or a half-drawn box
  in a frame shot during a fade.

## What to look at
- Every page of dialogue in your stages: read it in some shot. If one fell between shots, `--back 1` and use a smaller
  `--every`.
- Once: status screens of two heroes, unit list, settings, item menu, weapon menu, trade between two neighbours, a shop
  (a hero standing on a shop's cell gets Shop in the action menu): buy, sell, and refuse. Save and load once.
- One fight with each kind of attack your heroes have: melee, bow, spell, healing.

## Report
### Route
Stages reached, steps used, last step number.
### Issues
Most severe first, one line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it.
Severity: blocker (freeze, can't go on), text (Japanese, overflow, garbage, wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
