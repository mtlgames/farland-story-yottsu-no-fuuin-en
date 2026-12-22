# Farland Story: Yottsu no Fuuin English translation

Unofficial English fan translation of **Farland Story: Yottsu no Fuuin** (ファーランドストーリー 四つの封印, PlayStation,
SLPS-00797, TGL, 1997): the source text and tools that build the patch.

**Status: the translation is complete.** The game can be played in English from the title screen to the staff roll. What
was tested and how: `docs/status.md`.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README ([the same
text](docs/zip/README.md) is in this repository). You need your own dump of the Japanese game; this repository holds no
game data you can play.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | English |
| Lines the Japanese game speaks but never shows | English, shown in the dialogue box |
| Menus, items, weapons, classes, battle and memory card messages | English |
| Title screen, action menu, banners, other graphics with text | English (the logo FARLAND STORY was already) |
| Movies | English subtitles; the poem in the opening movie stays on screen in Japanese above them |
| Staff roll | English |
| Voices | Japanese |

Known issues:
- Forest of Spirits: beat the Dark Elf on the eastern shop (Lisa then joins) before the boss, or the screen stays black for good. The Japanese game has the same bug.
- A prayer of about six seconds in one late movie has no subtitle: its words can't be made out.
- The names in the staff roll are the most likely readings of the kanji.
- Tested in PCSX-Redux only, not on a real console.

More: [Issues](../../issues).

## The disc

| | Farland Story: Yottsu no Fuuin (Japan), track 1 |
|---|---|
| Size | 536,648,784 bytes |
| CRC32 | 9674EA56 |
| MD5 | ac63ac0968f6c925ee4c1b6963a4b3e5 |
| SHA-1 | 0da0028dfc68043ab508e4ecc1515c44979c9e45 |

The four audio tracks stay as they are; their SHA-1s are in `rom.sha1`.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | unittest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Windows, Python 3.12+ with Pillow, capstone and unicorn (`pip install pillow capstone unicorn`),
[mkpsxiso 2.30](https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30) unpacked in `tools/mkpsxiso/`,
[armips 0.11.0](https://github.com/Kingcom/armips/releases/tag/v0.11.0) in `tools/armips/`, and your own dump of the
Japanese game.

```sh
git clone https://github.com/mtlgames/farland-story-yottsu-no-fuuin-en
cd farland-story-yottsu-no-fuuin-en
# copy your dump (.cue and all five track .bin files) to rom/, named as listed in rom.sha1
#   (the build refuses any other dump)
python -X utf8 tools/build.py                          # -> build/farland_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is TGL's and is included only so
the translation can be checked against it. Farland Story: Yottsu no Fuuin is
(c) 1997 NEC Home Electronics and TGL; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
