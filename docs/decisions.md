# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D7 come from the owner's standing answers, given with the run's prompt on 2026-12-22.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Not asked; the skill's default holds: full names and terms, engine work first, abbreviate only as a flagged last resort. |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | None: translate all of it (titles, menus, banners, cards). Leave the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. The run ends at a built and verified release zip; never run `gh release create`, never change the repo's visibility. |
| D7 | 2026-12-22 | Review agent for independent reviews | any `agent[:model[:effort]]` | `claude:claude-opus-5-6:high`, run through the skill's `review_agent.py` / `vqa.py`. |
| D8 | 2026-12-22 | Existing saves, memory cards or savestates | - | None provided; build the debug tool as usual. |

Taken by the agent as defaults under D6; the owner can overrule them.

| # | Date | Question | Options | Decision and reason |
|---|---|---|---|---|
| D9 | 2026-12-22 | Letters | the game's fixed 8-pixel ASCII; proportional fonts | Proportional. In the dialogue box a page holds about 115 letters in place of about 50, so D4 (no abbreviations) holds. |
| D10 | 2026-12-22 | Dialogue speed | the game's 4 frames per character; 2 | 2 frames per letter: English needs about twice as many letters for the same voiced line. `[wN]` is halved too. |
| D11 | 2026-12-22 | Who can use an item | names in front of "can use this"; "Users: A, B, C" | "Users: ..." with full class names (short ones where the list runs over). |
| D12 | 2026-12-22 | Movie subtitles | burnt into the video; drawn at run time | Run time. Burnt-in text would put 18 minutes of the game's own footage into the patch. How: `docs/re/engine.md`. |
| D13 | 2026-12-22 | The 44 voice-only shop greetings | leave without text; a line in the dialogue box | A line in the dialogue box, as in every other voiced event. |
| D14 | 2026-12-23 | Name spellings | plain Hepburn; the Western name behind the katakana; the PC-FX fan patch | No official English names were found, and the pages with the fan patch's spellings refuse automated reading. So: the Western name where there is one (Arc, Alicia, Eleanor, Ivan), else Hepburn (Lantia, Dokati). Three exceptions: ディヴァ is Deva ("Diva" reads as a singer), メガデス is Megades (Megadeth is a band), アリーナ is Alina ("Arena" reads as a place). Table: `glossary.md`. |
| D15 | 2026-12-23 | Title logo | leave the Japanese; redraw the subtitle | The logo's lettering, FARLAND STORY, is English in the original and stays as it is. The kana reading under it goes, 四つの封印 becomes "The Four Seals" (D5 puts titles in scope). To go back: take `TITLE.SP3` out of `files()` in `tools/gfx.py`. |
| D16 | 2026-12-23 | Lines the Japanese game speaks but never shows | leave them voice only; show them in the dialogue box | Show them. Gil, Imaira and a few others have 169 voiced pieces without text, the shop greetings among them, and the plot can't be followed without them (who killed Arc's father, ST23D). Text: `script/voice.json`, from a speech recogniser and corrected by hand (`tools/voices.py`). The engine work belongs to phase 7. |
| D17 | 2026-12-23 | Quotation marks | keep the Japanese 「」 as "..."; none | None in dialogue: the portrait says who speaks, and each pair would cost width on every line. |
| D18 | 2026-12-23 | Range marks 直 / 間 | letters; words; icons | A sword (melee) and a bow (ranged): a cell is 8 pixels wide, too narrow for a word, and the weapon's text says "Melee Damage" beside it. |
| D19 | 2026-12-23 | The poem in the opening movie, burnt in as vertical Japanese | cover it; subtitles only | English subtitles below it, the Japanese stays: it runs over moving pictures, and new frames would put the game's footage into the patch. |
| D20 | 2026-12-23 | How the spoken-only lines look | text alone; portrait; name | The speaker's portrait from elsewhere on the disc. Without one, the name in front ("Knight: "); shopkeepers have neither. Imaira is "???" in ST24E until she gives her name in the last line. Short pieces of one speaker that follow each other share a box. |
| D21 | 2026-12-23 | Lines shorter in speech than in reading | follow the voice exactly; hold the line | Hold the line until there was time to read it (1.5 frames a letter + 20). Circle goes on at once. Events run 3.3% longer in all. |
| D22 | 2026-12-23 | Turn banner アーク達の行動 | "Arc's move"; "Allies' move" | "Arc's move": the game names Arc there, and it is short and clear beside "Demons' move". |
| D23 | 2026-12-23 | Page breaks inside long spoken lines | fixed wait; at the voice's own pauses | At the voice's pauses, measured in the sound file: each page stands while its words are spoken. |
| D24 | 2026-12-23 | Yes / No | left edge as in the original; middle of the highlight | In the middle of the half that lights up (`tools/centred.py` measures it, 3 pixels allowed). |
| D25 | 2026-12-23 | Scripts that start the next line while the last still types (`ST06C_01`, `ST13B_01`) | shorter English only; the engine holds the next line | The engine holds it until the line is typed and there was time to read it, as in D21. At most 10 seconds. |
| D26 | 2026-12-23 | Portrait of a speaker the original only lets us hear | leave it; put the original's back | An added speaker's portrait goes when the next line comes: the original's own portrait returns to that side (`tools/spoken.py`). Where the original shows nobody there, the last speaker stays. |
| D27 | 2026-12-23 | Short lines the original centres with blanks | left edge; centred | Centred: the turn banner, "Buy it?", "Choose a weapon to trade.", "Checking memory card...". "Sell it?" starts under the price. |
| D28 | 2026-12-23 | Who says だが、もう遅い！ at the end of the first stage (`ST01D`, voice only) | the Black Knight; the Demon Captain | The Demon Captain: "But you're already too late!" It follows his death cry and sounds like his other lines, and in every other boss scene the spoken-only line there is the beaten boss's last words. |
| D29 | 2026-12-23 | The original hangs after the Forest of Spirits if its boss falls before Lisa joins | change the game's script; warn the player | Warn (both READMEs, "Known issues"): the patch translates and doesn't change how the game plays. Agent's default, the user may rule otherwise. |
| D30 | 2026-12-24 | Publishing 1.0 | - | The user played the build, reported nothing and said to publish it, then clean up. Lifts the part of D6 that forbade a release and a public repo. |
