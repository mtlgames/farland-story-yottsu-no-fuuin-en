# Farland Story: Yottsu no Fuuin (The Four Seals) - English translation v{VERSION}

Unofficial English fan translation of ファーランドストーリー 四つの封印 (PlayStation, SLPS-00797, TGL, 1997), a strategy
RPG. This zip holds the patch and this file, no game data. You need your own dump of the Japanese disc. No pre-patched
discs are offered; please don't share any.

## What is translated

| Part | Status |
|---|---|
| Dialogue / story | English, all of it |
| Lines the Japanese game speaks without showing them (169, shop greetings among them) | English, shown in the dialogue box |
| Menus, items, weapons, classes, battle and memory card messages | English |
| Title screen, action menu, turn banners, other pictures with text | English. The logo FARLAND STORY was English already |
| Movies | English subtitles. The poem in the opening movie stays on screen in Japanese, with subtitles below it |
| Staff roll | English |
| Voices | Japanese |

## Applying the patch

You need the disc as .cue + five .bin files, one per track (the Redump layout). Only track 1 is patched.

1. Copy the whole folder of your dump, so that the original stays as it is.
2. Apply `Farland_Story_Yottsu_no_Fuuin_EN_v{VERSION}.xdelta` to
   `Farland Story - Yottsu no Fuuin (Japan) (Track 1).bin`, with Delta Patcher or xdelta3:

       xdelta3 -d -B 1073741824 -s "original track 1.bin" "the patch.xdelta" "new track 1.bin"

3. In the copy, put the new file in place of track 1, under the same name. Tracks 2-5 and the .cue stay as they are.
4. Open the .cue in your emulator.

| | Track 1 |
|---|---|
| Before | {BASE} |
| After | {PATCHED} |

If the patcher reports a checksum error, your dump differs from the one above. A dump in one single .bin has to be split
into tracks first.

## Playing

- Circle confirms, cross cancels. Start skips a scene.
- Start the patched disc from a cold boot. Memory card saves of the Japanese game work; savestates made on the Japanese
  disc don't, since they bring the old program back.
- Tested in PCSX-Redux with a Japanese BIOS (SCPH-5500). Not tested on a real console.

## Known issues

- Forest of Spirits: before you beat the boss, beat the Dark Elf standing on the shop in the east, so that Lisa joins you.
  If the boss falls first, the screen stays black for good. The Japanese game has the same bug.
- A prayer in one late movie, about six seconds long, has no subtitle: its words can't be made out.
- The names in the staff roll are the most likely readings of the kanji; no source for them was found.

Found something else? https://github.com/mtlgames/farland-story-yottsu-no-fuuin-en/issues - a savestate helps most.

## Credits and licence

Translation, tools and patch: minhnhattonthat. Made with extensive AI assistance (Claude by Anthropic): the text was
translated and reviewed by AI agents, and the build was tested by them in an emulator. Corrections are very welcome.

The lettering of "The Four Seals" on the title screen uses Stint Ultra Condensed (SIL Open Font License 1.1).

Farland Story: Yottsu no Fuuin is (c) 1997 NEC Home Electronics and TGL. This project is not affiliated with them. The
English text and the tools are under the MIT licence: https://github.com/mtlgames/farland-story-yottsu-no-fuuin-en
