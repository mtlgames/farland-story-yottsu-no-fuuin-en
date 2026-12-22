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
