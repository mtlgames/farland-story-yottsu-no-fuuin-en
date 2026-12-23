# Translator brief - Farland Story: Yottsu no Fuuin (PlayStation, 1997)

You translate part of the Japanese script of Farland Story: Yottsu no Fuuin ("The Four Seals") into English for a fan
patch. A tactical role-playing game: the village boy Arc sets out to save his childhood friend Ferio from the Black Knight
and gathers a noisy band of friends; warm, funny, sincere.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut. Long command output is
cut too: send it to a file under `work/tmp/` and Read that.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match these voices.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (rulings and the full table: `glossary.md`).
3. `docs/synopsis.md` - plot, who is who, the late reveals. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`, in story order; use neighbours for context. The part of the id before the `_`
is the scene (stage, then a letter). In some scenes one line exists once per hero who may trigger it (same content,
different speaker): give each their own voice, not one sentence copied. A quotation that ends without 」 goes on in the
next line.
Ids with `_v` are lines the Japanese game only speaks: their Japanese is a machine transcript, so names and rare words can be
wrong; judge by context. They show in the same box as the others.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`; ★ is allowed where the Japanese
has it. Running text: never break lines yourself, the build does it.

## The box
112 pixels wide, 5 lines, about 23 letters a line, about 100 letters a page. `[c]` starts a new page.
- Codes `[k55]` (pause), `[c]`, `[w4]` (letter speed) time the text to the voice. Keep all, in order, each at the same point of
  the thought; no blank after `[c]`, normally one blank after a `[kN]` in mid-text (`Well. [k30]Let's go.`).
- A page that can't hold its English: split it at a sentence or clause with an extra `[k40][c]`. That is better than losing
  meaning, but first look for a shorter natural wording. The letters type at a fixed speed beside the voice: aim for at
  most about 2.5 English letters per Japanese character.

- Shopkeepers (ids `STxxSyy`, speaker 店の人) greet the party in short pieces, each shown alone while it is spoken: every piece
  must read well by itself and on from the one before.
- Box `movie`: a subtitle under an anime cutscene, 224 pixels, at most 2 lines (about 80 letters), on screen only while the line is
  spoken. Keep it short enough to read in that time (about 15 letters a second; the seconds are in `script/movies.json`), natural
  spoken English. The `SINE01` opening is a solemn verse.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line: `python -X utf8 tools/batches.py fit --id ID "text"`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible. Register markers carry voice and must turn into English devices, not vanish: old men's じゃ/のう/わし,
  rough ぜ/ねぇ, feminine かしら/わよ, Pamela's ですの, Mel's drawl, Oyuki-chan's ヨ/ネ. A line any speaker could have said is a
  mistake.
- Names and terms exactly as in the glossary; never abbreviate.
- Honorifics stay (`Ferio-sama`, `Arc-san`, `Lantia-dono`, `Kai-kun`) wherever the Japanese has one; kinship words are
  translated ("Brother", "Mother"). 殿下 is "Your Highness" when he is addressed.
- No outer quotation marks: the portrait shows the speaker. 『』 around names disappears; other quoted words get "...".
- ・・・ -> `...`, ！？ -> `!?`, ！！ -> `!!`, ～/ー drawls -> stretched letters. "..." as a whole line stays "...".
- Don't start line after line with "Well," / "Hmm," to fill in for やれやれ/ふむ; vary.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
