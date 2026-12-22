# Bugs found by playtesters

One line per report, settled (`[x]`) when fixed and checked on a new build, or ruled not a bug, with the reason.
`tools/campaign.py check` (a release gate) fails while a line is open. Sessions: `work/playtest/` (not in git).

## 2026-12-23, release candidate 1 (track 1 as in build `30d90ff2`)

- [ ] p00 step 0016 (also p03, p06) - text - Settings with Battle Animation Off - the third row's label runs on behind the second row and is cut by the frame - "Battle Animation   Off   Me" / "Normal" (fix: `copy_next_row` in `asm/engine.asm`; the tour now has this window, `x_settings*`)
- [ ] p00 step 0076 - wording - stage 0, closing scene - the first line is given to the Black Knight but comes when the Demon Captain falls - "Black Knight: But it is already too late!" (fix: D28)
- [ ] p00 steps 0058, 0102 - text - a dialogue line as wide as the box loses the shadow of its last letter (fix: event boxes 112 pixels wide, `docs/boxes.tsv`)
- [ ] p06 step 0076 - wording - a revive item with no fallen hero in reach - "Whiskey can't be used on anyone." (fix: "Whiskey: there's no one to use it on.")
- [x] p03 step 0080 - blocker - Forest of Spirits: beat the Dark Elf boss while the Dark Elf at the east shop still lives, so Lisa hasn't joined, and the screen stays black for good (the game's own bug, D29: the original disc stops at the same command, event 24 pc 40; replay with `SKIP='unit26/3'`, `tools/debug/campaign.lua`)
- [x] p03 step 0040 - text - a shopkeeper's line has no portrait - "The spirits were always so gentle..." (not a bug: shopkeepers have neither portrait nor name, D20)
