# Farland Story: Yottsu no Fuuin (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`; the skill directory is what `python tools/skill.py` prints). Read it before ROM, text or QA work. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/farland_en.bin + .cue (checks the dump against `rom.sha1` first; `--identity` packs without edits and compares; `--markers` makes build/markers.cue, where every untranslated string shows its id)
- Check:    `python -X utf8 tools/check.py`  (every `tests/test_*.py` + text lint, run side by side; the pre-commit hook runs this; add test names to run only those)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/farland_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title menu)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/farland_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='name'" --frames 4000 --sheet` (scenes: `tools/debug/scenes.tsv`; string viewer, save editor and how it works: `docs/re/debug.md`; never ask the user to play to a scene)
- Scenes:   `python -X utf8 tools/scenes.py` (proves every warp and edited save; states and shots in `work/states/`; about 15 min when `warp.lua` changed, else under a minute; `--only REGEX` for a few)
- Boxes:    `python -X utf8 tools/box_shots.py` (after `build.py --markers`: one picture per text box in `work/qa/shots/`; about 10 min; compare with the original's in `work/states/`), then `python -X utf8 tools/boxes_check.py --shots`
- Events:   `python -X utf8 tools/runs.py work/qa/ends --events` (every dialogue event untouched to its end; about 2 min), or `tools/runs.py OUT SCENE:FRAMES:EVERY ..` (shots of several scenes at once)
- Inserted: `python -X utf8 tools/inserted.py` (build, smoke, every test, and `tools/limits.py`: nothing on the disc differs from the original but what may; about 1 min)
- Tour:     `python -X utf8 tools/tour.py run` (`--jp` for the original), then `sheets` and `cover`: every page of text beside the original's in `work/qa/tour/`; plays only what a change touched (all: 15 min). `docs/re/debug.md`, "The tour"
- QA:       `python -X utf8 tools/qa.py` (tour complete, sheets reviewed, every string shown, choices centred; after a new tour `--init` first, then `qa_gate.py todo` and `vqa.py` with `docs/visual-qa-brief.md`)
- Script:   `python -X utf8 tools/translated.py` (all English, reviewed, graphics redrawn; after a text change run `python -X utf8 tools/review.py story` first: it reviews the changed chapters)
- Graphics: `python -X utf8 tools/gfx.py` (redrawn pictures beside the originals in `work/gfx/`; the build makes them itself). Speech: `tools/voices.py` (every voice as .wav, transcripts)
- Release:  `python -X utf8 tools/release.py --version X.Y` (every gate, then the xdelta patch for track 1 and the zip in `release/`; `--force` to make a version again; never publish without the user)
- Campaign: `python -X utf8 tools/campaign.py run` (a bot plays New Game to the staff roll and leaves a state per stage for `docs/playtester-brief.md`; `check` is a release gate; needed again after every new build)
- Human QA: `python -X utf8 "$(python tools/skill.py)/scripts/humanqa.py" serve --orca --rom build/farland_en.cue --strings build/strings.tsv --play-arg=--strings=build/strings.tsv --play-arg=--hook=tools/debug/humantext.lua --play-arg=--text-convert=tools/human_text.py:convert` in the background, and `humanqa.py watch` under Monitor (the user plays and reports with Page Down; skill: `references/human-qa.md`)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Setup:    `python -X utf8 tools/doctor_check.py` (phase-0 check)

## Paths
- Original disc: `rom/Farland Story - Yottsu no Fuuin (Japan).cue` + 5 `(Track N).bin` files (gitignored; SHA-1s in `rom.sha1`, checked by `tools/check_rom.py`). Track 1 is the data track (MODE2/2352, boots `SLPS_007.97`); tracks 2-5 are CD audio.
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-2`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-2/pcsx-redux-qa-70bd9f85-win64.zip; gitignored), BIOS `tools/bios/scph5500.bin`; its default settings work. Disc tools: `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Refetch any with the skill's `fetch_emu.py`; versions in `tools/*/SOURCE.txt`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/*.json`, one entry per string; fields and commands (dump, enter a TSV) in the head of `tools/script.py`; `voice.json` and `movies.json` hold speech the game never shows (D16). Codes of the English: head of `tools/english.py`. Limits per box: `docs/boxes.tsv`, checked by `tools/boxes_check.py`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- Independent reviews: `review_agent.py` / `vqa.py` with `claude:claude-opus-5-6:high` (D7).
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Slow commands: split independent parts and run them side by side in one call (`tools/check.py`, the skill's `pool.py`; `emu.py` caps itself at half the cores); never drop a check to save time.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
