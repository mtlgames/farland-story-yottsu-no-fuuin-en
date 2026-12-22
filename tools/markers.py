"""Marker texts: every string without English gets its id and filler words, as wide as its box allows (docs/boxes.tsv).

    python -X utf8 tools/build.py --markers     # -> build/markers.cue

Tour that disc: every box shows ids, overflow shows at once, and whatever is still Japanese was never extracted.
The first event line is the glyph torture line: every character of the font.
"""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import boxes_check  # noqa: E402
import english  # noqa: E402
import font  # noqa: E402

FILLER = "the quick brown fox jumps over the lazy dog and packs my box with five dozen jugs of wine, ".split(" ")
TORTURE = "".join(c for c in font.CHARS if c not in "[]\\").replace("&", "&  ")
SHORT = ("item_description", "item_effect")     # only every third fills its box, or the string pool runs over


def fill(head, limit, rows, number):
    """head and filler words in at most rows lines of at most limit pixels, each line as full as it gets."""
    lines, line, i = [], head, 0
    while len(lines) < rows:
        word = FILLER[i % (len(FILLER) - 1)]
        if english.width(f"{line} {word}".strip(), number) <= limit:
            line = f"{line} {word}".strip()
            i += 1
            continue
        for c in "abcdefghilx":                 # up to the last pixel
            while english.width(line + c, number) <= limit:
                line += c
        lines.append(line)
        line = ""
    return "\n".join(lines)


def marker(e, box):
    """The marker of one entry; its codes that time or clear the text stay."""
    head = e["id"].replace("atk_", "").removeprefix("800")
    limit, rows, number = box["px"], box["rows"], box["font"]
    if e["id"] == "ST01A_01":
        text, line = [], ""
        for c in TORTURE:
            if english.width(line + c, number) > limit:
                text.append(line)
                line = ""
            line += c
        text.append(line)
        return "[k60][c]".join("\n".join(text[i:i + rows]) for i in range(0, len(text), rows))
    if english.width(head, number) > limit:
        head = head[-3:]
    if e["box"].startswith("event"):
        pages = e["jp"].count("[c]") + 1
        return "[k60][c]".join(fill(f"{head}{'' if pages == 1 else f'.{p + 1}'}", limit, rows, number)
                               for p in range(pages))
    if e["box"] in SHORT and (int(e["id"], 16) >> 2) % 3:
        return f"{head} {' '.join(FILLER[:4])}."
    lead = "\n[_][_]" if e["box"] == "attack" else ""
    if box["centre"]:
        text = fill(head, limit * 3 // 4, 1, number)
        return f"[@{(limit - english.width(text, number)) // 2}]{text}"
    return lead + fill(head, limit, rows, number)


def fill_script(script):
    """script (tools/script.py load()) with a marker in every entry that has none and shows Japanese."""
    table = boxes_check.boxes()
    for e in boxes_check.shown(script):
        if not e.get("en"):
            e["en"] = marker(e, table[e["box"]])
    return script
