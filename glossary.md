# Glossary - Farland Story: Yottsu no Fuuin

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Ferio-sama, Arc-san, Lantia-dono, Kai-kun). Kinship words are translated: お兄さま "Brother", お母さま "Mother", お姉さま "Sister", おじいさん "Grandpa". 殿下 is "Your Highness", 陛下 "His/Her/Your Majesty".
- Name order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons (D14 has the choices made for this game).
- Credits: English.
- Abbreviations: none; full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Dialogue (boxes `event_upper`, `event_lower`): **no outer quotation marks**; the portrait shows who speaks. 『』 around a name or a thing disappears when the English has capitals ('Sword of Felsaria' -> the Sword of Felsaria); a whole line in 『』 (Deva in Arc's dream, ST20A) gets "...".
- Punctuation: ・・・ -> ..., ！？ -> !?, ～ -> ~, ★ stays ★ (only the Succubus, Miria and the Dark Princess use it). At most two exclamation marks.
- Codes: `[kN]` (pause), `[c]` (new page) and `[wN]` (speed) time the text to the voice: keep all of them in order, each at the same point of the thought. A page the English overfills may be split with an extra `[k40][c]`.
- Codes in the English (all in the head of `tools/english.py`): `[_]` the game's 8-pixel blank, `[sp]` a blank at the end of a text, `[@N]` go to pixel N of the line.
- Box `attack`: the name follows "X casts a spell!" or "X's special attack!!", so every one begins with `\n[_][_]`.
- Menus and system messages (160 strings) are already in English: use their words (Gold, Users, Heal, Revive).
- 魔族 is "demons" (the people of the Demon World, any kind), デーモン is the class "Daemon", 魔物 is "monsters".

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| アーク | Arc | | hero, a boy of about 17; ボク, polite to elders | Ark |
| フェリオ | Ferio | | f; childhood friend of Arc, future bishop | Felio, Pherio |
| アリシア | Alicia | | f; Ferio's attendant, cleric | Arisia |
| ランティア | Lantia | | m; Arc's sword teacher, former captain | Rantia, Lanthia |
| ドカティ | Dokati | | m; old dwarf, former captain of the Royal Guard | Docati, Ducati |
| ゴダール | Godard | | m; dwarf warrior | Godar, Goddard |
| ディヴァ | Deva | | m; genius swordsman, Dino's elder brother, the Black Knight | Diva |
| ディーノ | Dino | | m; magician, Arc's friend | Deano |
| リーサ | Lisa | | f; elf archer | Risa |
| ルシーダ | Lucida | | f; chief of the elves | Rusida |
| イワン | Ivan | | m; fast-talking joker | Iwan |
| アリーナ | Alina | | f; scatterbrained chief of the Sirens | Arina, Arena |
| ミリア | Miria | | f; Alina's elder sister, hums, collects curiosities | Milia, Mylia |
| パミラ | Pamela | | f; Siren attendant, ends sentences with ですの | Pamila |
| ウィル | Will | | m; scholar of magic from the capital | |
| カイ | Kai | | m; village chief's grandson | |
| メル | Mel | | f; drawling young cleric | Mer, Meru |
| エレノア | Eleanor | | f; the Dark Princess, the Queen's daughter, Arc's half-sister | Elenoa, Erenoa |
| ライア | Raia | | f; magician looking for her fiance Walter | Lia, Liar |
| お雪ちゃん | Oyuki-chan | | f; snow spirit, child, odd endings ヨ / ネ | |
| ギル | Gil | | m; the wraith behind it all, servant of Imaira | Gill |
| イマイラ | Imaira | | f; the Great Demon King | Imyra |
| ウォルター | Walter | | m; Raia's fiance | |
| カイゼル | Kaiser | | m; vampire count | |
| ハイゼン | Heisen | | m; vampire duke | |
| ザヴェル | Zavel | | m; lord of the demons | |
| デミトス | Demitos | | m; ninja, speaks like a samurai film | |
| メガデス | Megades | | m; former knight turned demon | Megadeath |
| モハド | Mohad | | m; minister of the old king | |
| 女王 | Queen | | f; no name | |

## Titles and peoples
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 殿下 | Highness / Prince | | Your Highness; アーク殿下 "Prince Arc" when spoken about | |
| アーク王子 | Prince Arc | | | |
| 近衛騎士 | Royal Guard | | 近衛騎士団長 Captain of the Royal Guard | |
| 黒騎士 / 黒い騎士 | Black Knight / black knight | | | |
| ダークプリンセス | Dark Princess | | | |
| 魔王 | Demon King | | | Devil King |
| 大魔王 | Great Demon King | | | |
| 司教 | bishop | | the holiest office of the kingdom | |
| 大臣 | Minister | | | |
| 魔軍隊長 | Demon Captain | | | |
| 魔軍兵 | Demon Soldier | | | |
| 村人 | Villager | | | |
| ドワーフ | Dwarf / dwarf / Dwarves / dwarves / Dwarven / dwarven | | | Dwarfs |
| エルフ | Elf / elf / Elves / elves / Elven / elven | | | |
| ダークエルフ | Dark Elf | | | |
| セイレーン | Siren | | winged people | |
| サッキュバス | Succubus | | | |
| ゴーレム | Golem / golem | | | |
| メデューサ | Medusa | | | |
| ヴァンパイア / バンパイア | Vampire | | | |
| デーモン | Daemon | | | |
| ドラゴン | Dragon | | | |
| ドッペルゲンガー | Doppelganger | | | |
| アサシン | Assassin | | | |
| ゴースト | Ghost | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| フェルサリア | Felsaria | | the kingdom | Fersaria |
| フェルサリア・パレス | Felsaria Palace | | | |
| ルノリア湖 | Lake Lunoria | | | |
| ラメ・ニクト城 | Rame Nikt Castle | | | |
| ドラゴン・ロード / ドラゴンロード | Dragon Road | | | |
| 王都 | capital | | | |
| 魔界 | Demon World | | | demon realm |
| 現世 | mortal world | | | |
| 精霊界 | spirit world | | | |
| 精霊の森 | Forest of Spirits | | | |
| 封印の島 | Isle of the Seal | | | |
| 狭間の領域 | realm between | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 封印の鍵 | seal | | "keys to the seals" / "seal keys" | |
| 翠玉の指輪 | Emerald Ring | | | |
| 水上の鏡 | Mirror of the Waters | | | |
| 鳴動の器 | Resounding Vessel | | 『器』 alone: the Vessel | |
| フェルサリアの剣 | Sword of Felsaria | | | |
| 聖剣 | Holy Sword / holy sword | | the item is the "Holy Sword" | Sacred Sword |
| ライトセプター | Light Scepter | | item, too | Sceptre |
| 空蝉 | Cast-off Shell | | ninja decoy trick (empty cicada shell) | |
| 魔法 | magic / spell | | | |
| 精霊 | spirit | | | fairy |
| 魔族 | demon | | | devil |
| 魔物 | monster | | | |
| 魔軍 | demon army / Demons | | "Demons' move" on the turn banner | |
| 反乱軍 | rebels | | Arc's party, as the enemy calls it | |
| 儀式 | ritual / rite | | "rite" for the bishop's | ceremony |
| 戴冠式 | coronation | | | |
| 王家 | royal | | royal house, royal family | |
| 雪の精霊 | snow spirit | | | |
| 死神 | god of death | | Walter's word for Gil | |

## Decisions from earlier batches
