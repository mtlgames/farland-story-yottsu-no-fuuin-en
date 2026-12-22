# Story reviewer brief - Farland Story: Yottsu no Fuuin

You read one chapter of a JP->English fan translation straight through, in story order, the way a player
meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, in passes (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: one line, `id - JP gist - problem - suggested EN` (keep the bracket codes in the suggestion). A section without findings
holds the single word `None.`; what is good goes in the assessment (a script reads the report).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.

## This game
- Codes in brackets (`[k50]`, `[c]`, `[w4]`) time the text to the voice; ignore them. Ids with `_v` are lines the Japanese game only
  speaks, `SINE..` are cutscene subtitles; the English shows both.
- In some scenes the same line stands once per hero who may say it (ST11C, ST04): those are alternatives, not a conversation. Events that end
  in a lost battle (one hero down, "You're weak!") are alternatives to the scene of the won one.
- This is the third read. Settled, not to be raised again: "Arc's move" on the turn banner (`8002070c`), and a wording that is
  sound but could also be put another way. Report a Minor only for a slip: wrong sense, wrong speaker's voice, a contradiction, bad English.
- The chapter "Spoken only" is the shopkeepers' greetings, each file (`STxxSyy`) by itself; "Menus and tables" is
  menus, items, classes, attacks and stage titles: judge terms and tone, not a plot.
