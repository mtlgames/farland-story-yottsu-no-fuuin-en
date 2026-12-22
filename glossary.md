# Glossary - Farland Story: Yottsu no Fuuin

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (X-san). Name order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Abbreviations: none; full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?
- Codes in the English (all in the head of `tools/english.py`): `[_]` the game's 8-pixel blank, `[sp]` a blank at the end of a text, `[@N]` go to pixel N of the line. `[k]`, `[c]` and `[w]` stay as in the Japanese.
- Box `attack`: the name follows "X casts a spell!" or "X's special attack!!", so every one begins with `\n[_][_]`.
- Menus and system messages (160 strings) are already in English: use their words (Gold, Users, Heal, Revive).

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|

## Decisions from earlier batches
