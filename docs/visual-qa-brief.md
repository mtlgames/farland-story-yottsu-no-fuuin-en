# Visual-QA reviewer brief - Farland Story: Yottsu no Fuuin (PS1)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only: no edits, no git, no
subagents. The sheets are made by `tools/tour.py`.

## Judge
Every sheet is a grid of cells. A cell starts with a yellow label (scene, line id, page). Below it:
- **left, large: the English build.** This is what you judge.
- right, small: the same page in the Japanese original, or "(not shown in the original)".
- dialogue and movies also print the text that should stand on the page, in small white letters (dialogue: under the original;
  movies: under the label). Compare it with the picture letter by letter. Line breaks there are the intended ones.

An `issue` is any of:
- Japanese still visible in the English picture (kana, kanji, full-width letters);
- a letter, word or line missing, doubled, cut off, or different from the printed text;
- text running over the edge of its box, over a frame, a portrait or another text, or off the screen;
- garbage tiles, wrong glyphs, stray pixels across letters, letters without the usual shadow or outline;
- text off-centre where the original centres it, or a column or number out of line with its heading;
- a cursor, highlight bar or icon covering letters, or not standing at the choice it belongs to;
- two choices joined on one line, a list row or credits line cut, text left over from the screen before;
- a broken line break: a word split without a hyphen, a single short word alone on the last line of a long text when the
  row above has room for it;
- an empty box where the original has text;
- a portrait missing, broken, or another person than in the original;
- unreadable subtitles (no contrast with the picture, or cut);
- a name that differs from the glossary; an English mistake.

A defect that repeats across cells or sheets is an `issue` on every sheet it shows on. "Minor" or "systematic" is never a
reason for `ok`. Name the cell's label and quote the text in every note.

These are `ok`:
- a box in mid-fade, a dimmed screen behind a menu, a black or dark picture while the scene changes, a map still loading;
- sprites, backgrounds or random numbers (damage, hits, who is hit) that differ between the two discs;
- a small picture on the right that shows another moment than the left one, as long as the English one is complete;
- a page of dialogue that is only punctuation ("?", "...!"): the original has those too;
- a page that ends in the middle of a sentence and goes on on the next page ("page 1 of 2");
- `ST09A_04`, "page 1 of 2" without a page 2: the script ends the line by clearing the box, so page 2 has no text, in the original
  either (`tools/tour.py sheets` fails by itself when a page with text was never shown);
- the ghostly map behind the half-transparent blue dialogue box, in both versions;
- lines "(not shown in the original)": the Japanese game speaks them without text, the English one shows them on purpose. A
  name in front ("Knight: ") and no portrait is right there;
- the opening movie's vertical Japanese poem: it is part of the video and stays, with English subtitles below it. Its columns are of different length; the last letter of
  the longest may touch a subtitle of one line;
- the title logo FARLAND STORY and the copyright line: English in the original;
- in the staff roll: how names are spread over the pages may differ from the original;
- in cells whose label starts with x_ (stress test): absurd numbers (999, 99), one weapon list for everybody, weapons the hero
  can't use, enemies' weapons;
- in cells whose label starts with x_view: a loose piece of text in a large window (an attack's name one line down, "Agility
  rose by" without its number, a state at the right edge), and in the first cell the options ("Fast Mode Off Battle Anim") cut
  at the frame, which is the viewer starting up. Judge only the letters there;
- class pictures in `bat33`: garbage in the original too;
- texts that start at the left edge of their box with room behind them: English is shorter. Only these are centred: stage
  titles, the turn banner's second line, "Saving...", "Loading...", "Formatting...", "Checking memory card...", "Buy it?",
  "Choose a weapon to trade.", Yes / No under their highlight. "Sell it?" starts under the price, whose digits end in a
  fixed place ("30 Gold." starts there exactly, "400 Gold." 8 pixels further left);
- lists and menus with their words lined up at the left ("Sell", "Equip", "New Game");
- the class change message in a box of two rows, with the dimmed screen behind it;
- a small bow or sword behind a weapon's name (ranged, melee), and × in front of a weapon the hero can't use;
- the highlight bar of a menu bright, dim or gone: it pulses. Single light pixels beside letters: the map shines through;
- "Attack/Heal" in the unit menu in smaller letters than the other rows: the menu can't be wider;
- a gap of two or three blanks before a number in messages on the map ("reached level   2!", "rose by   1."): the game pads
  its numbers, in the original too;
- on the status screen: the state ("Ready", "Waiting") ending up to 10 pixels right of the number above, as long as it stays
  inside the frame (the unit list uses the same text at the same place); the closing bracket behind an attack value
  up to 4 pixels away from the one two rows below;
- portraits: the one opposite the speaker is whoever spoke before, so behind an added line it may stand where the original has
  none. A portrait that is missing, or somebody else than in the original in its place, is an issue;
- in cells whose label starts with eve_: any portrait opposite the speaker (the lines are played without their scene);
- anything the original's picture shows in the same way.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which cell, which text, what is wrong).
