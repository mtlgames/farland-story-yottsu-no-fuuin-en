# Bugs found by playtesters

One line per report, settled (`[x]`) when fixed and checked on a new build, or ruled not a bug, with the reason.
`tools/campaign.py check` (a release gate) fails while a line is open. Sessions: `work/playtest/` (not in git).

## 2026-12-23, release candidate 2 (build `286851a5`)

- [x] tour, reviewer of the sheets - text - the dialogue font's "m" had a gap before its last stem and read as "n1" (fix: `fonts/small.txt`, same width, so no line moved)
- [x] q02/b step 0002 - wording - shopkeeper on leaving (`ST03S01_v02`), "they" after "the rebels" - "Are you folks the rebels? I hear they've put together a force to hunt you down." (fix: "I hear a force has been put together to hunt you down.")
- [x] q02 step 0065 - wording - Dokati to Megades (`ST03C_06`), a full stop where a question seems to be meant - "...How could you. What became of your pride as a knight?" (fix: "...How could you...")

## 2026-12-23, release candidate 1 (track 1 as in build `30d90ff2`)

The fixes were seen on release candidate 2 (build `286851a5`) in the tour's shots, `work/qa/runs/en/`.

- [x] p00 step 0016 (also p03, p06) - text - Settings with Battle Animation Off - the third row's label runs on behind the second row and is cut by the frame - "Battle Animation   Off   Me" / "Normal" (fix: `copy_next_row` in `asm/engine.asm`; the tour now has this window, `x_settings*`)
- [x] p00 step 0076 - wording - stage 0, closing scene - the first line is given to the Black Knight but comes when the Demon Captain falls - "Black Knight: But it is already too late!" (fix: D28)
- [x] p00 steps 0058, 0102 - text - a dialogue line as wide as the box loses the shadow of its last letter (fix: event boxes 112 pixels wide, `docs/boxes.tsv`)
- [x] p06 step 0076 - wording - a revive item with no fallen hero in reach - "Whiskey can't be used on anyone." (fix: "Whiskey: there's no one to use it on.")
- [x] p03 step 0102 - wording - Ivan's first line (`ST05D_01`) - "Psst, you there, guv'-nooor!" (fix: "guv'nooor!")
- [x] p15 step 0073 - wording - Dokati at the castle gate (`ST16B_01`), a question that ends in "!" - "What in blazes is this castle!" (fix: "!?")
- [x] p05 step 0036 - wording - Alina at the strait (`ST06E_03`) seems to call two people - "Huh? Sister! Miria!" (fix: "Miria, dear sister!")
- [x] p05 step 0019 - wording - a shopkeeper calls the Sirens' village a city - "This is the city where the Siren people live." (fix: "village")
- [x] p18b step 0008 - wording - Arc's dream (`ST20A_v01`, `v02`), two quotations by one speaker in one box - "\"Arc.\" \"Wake up.\"" (fix: one pair of quotes)
- [x] p12y step 0038 - wording - Dino's shout (`ST16A_01`) reads as a hiss - "Your Highnesssss!" (fix: "Your Highness~!", the glossary's sign for ～)
- [x] p12y step 0038 - wording - Dino to Eleanor (`ST16A_11`), a pause inside "Eleanor-sama" - "Eleanor...-sama, you could" (fix: "Eleanor... Eleanor-sama,")
- [x] p18b step 0009 - wording - Arc's dream (`ST20A`), question and tag don't fit - "What was it you always said? ... wasn't it?" (fix: "You always used to say it: ... Didn't you?")
- [x] p21c step 0013 - wording - unit list and status, a hero who is held and can't act (不能) - "Unable" (fix: "Bound"; "Paralyzed" is too wide)
- [x] p08 step 0011 - wording - the girl at the locked door (`ST09F_02`), "for that" hangs after "the door won't open!!" - "Oh, for that, there's a key here in this hollow..." (fix: "Oh, if that's all, there's a key ...")
- [x] p21c step 0011 - wording - Dokati sees Gil (`ST24B_05`, ギルか！) - "Gil, is it!" (fix: "So it's you, Gil!")
- [x] p21c step 0027 - wording - title of the last stage - "The Demon King's Demon World" (not a bug: 魔王の魔界 says it twice too, 魔界 is Demon World in the glossary, and the stage before is "The Fleeting Demon World")
- [x] p08 step 0015 - text - the star stands right behind the name - "So do your best, Arc★" (not a bug: アーク★ has no blank either)
- [x] p17 steps 0009, 0016, 0039 - text - "700 Gold." / "Sell it?" and "3000 Gold" / "obtained!" start at different places (not a bug: the game pads the number; D27)
- [x] p18b step 0047 - wording - the boss is "Snow Woman" in battle, "snow spirit" in the scenes (not a bug: 雪女 and 雪の精霊 in Japanese too)
- [x] p12 step 0047 (also p03) - wording - a gap before the number in messages on the map - "Miria reached level   9!" (not a bug: the game pads these numbers, in Japanese too; `docs/visual-qa-brief.md`)
- [x] p03 step 0080 - blocker - Forest of Spirits: beat the Dark Elf boss while the Dark Elf at the east shop still lives, so Lisa hasn't joined, and the screen stays black for good (the game's own bug, D29: the original disc stops at the same command, event 24 pc 40; replay with `SKIP='unit26/3'`, `tools/debug/campaign.lua`)
- [x] p03 step 0040 - text - a shopkeeper's line has no portrait - "The spirits were always so gentle..." (not a bug: shopkeepers have neither portrait nor name, D20)
