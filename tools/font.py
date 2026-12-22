"""The two proportional fonts of the English text, and how wide text is in them.

    python -X utf8 tools/font.py OUT.png ["text" ...]     # sample sheet of both fonts, zoomed

BIG    game fonts 0 and 1 (menus, battle messages): the game's own 7x13 letters, ink only, read from its EXE
SMALL  game font 2 (dialogue, labels of the status screen): fonts/small.txt, drawn for this project

A glyph moves the cursor by its ink width + 1. In BIG the digits keep the game's 8-pixel cell, since the game writes
numbers with blanks in front of them. A blank the game writes (20) is 8 pixels in every font; the blank of an English
text is a byte of its own (SPACE, tools/textcodec.py) and narrower.
"""
import sys
from functools import cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from exeasm import DATA, DELTA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CHARS = [chr(c) for c in range(0x21, 0x7F)]
FONT1 = 0x80091CE8                      # 13 rows of one byte per character
ROWS = 13                               # rows stored per glyph in both fonts
SPACE = {"big": 4, "small": 3}          # pixels of an English blank
CELL = 8                                # pixels of a blank the game writes
# (row of the first stored line above the cursor's line, see asm/engine.asm)
TOP = {"big": 14, "small": 13}


def shifted(rows):
    """Rows (bytes, leftmost pixel = 80) moved so that the ink starts at the left edge; and the ink's width."""
    ink = 0
    for r in rows:
        ink |= r
    if not ink:
        return rows, 0
    while not ink & 0x80:
        ink = ink << 1 & 0xFF
        rows = [r << 1 & 0xFF for r in rows]
    return rows, 8 - next(b for b in range(8) if ink >> b & 1)


@cache
def big():
    """{character: (advance, first pixel column, rows)}"""
    out = {}
    for i, c in enumerate(CHARS):
        o = FONT1 - DELTA + i * ROWS
        rows, width = shifted(list(DATA[o:o + ROWS]))
        if c == "\\":                   # a yen sign in the game's font
            rows, width = [0x80, 0x80, 0x80, 0x40, 0x40, 0x40, 0x20, 0x20, 0x20, 0x10, 0x10, 0, 0], 4
        if c == '"':                    # a closing mark in the game's font; straight, it serves on both sides
            rows, width = [0xA0 if r else 0 for r in rows], 3
        out[c] = (CELL if c.isdigit() else width + 1, rows)
        if c.isdigit():                 # centred in its cell, as in the game
            out[c] = CELL, [r >> 1 for r in rows]
    return out


@cache
def small():
    out, block = {}, []
    lines = [ln for ln in (ROOT / "fonts/small.txt").read_text(encoding="utf-8").split("\n")]
    body = [ln for i, ln in enumerate(lines) if not (ln.startswith("# ") and i < 5)] + [""]
    for ln in body:
        if ln:
            block.append(ln.split(" "))
            continue
        if block:
            head, *rows = block
            if len(rows) != 12 or any(len(r) != len(head) for r in rows):
                sys.exit(f"fonts/small.txt: block {' '.join(head)}: want 12 rows of {len(head)} glyphs")
            for i, c in enumerate(head):
                widths = {len(r[i]) for r in rows}
                if len(widths) != 1 or c in out:
                    sys.exit(f"fonts/small.txt: {c}: uneven rows, or drawn twice")
                w = widths.pop()
                out[c] = w + 1, [int(r[i].replace("#", "1").replace(".", "0").ljust(8, "0"), 2) for r in rows] + [0]
        block = []
    missing = [c for c in CHARS if c not in out]
    if missing:
        sys.exit(f"fonts/small.txt: missing {''.join(missing)}")
    return out


FONTS = {"big": big, "small": small}


def table(name):
    """The font as the engine reads it: per character its advance, then ROWS bytes."""
    font = FONTS[name]()
    return b"".join(bytes([font[c][0], *font[c][1]]) for c in CHARS)


def char_width(c, name):
    return SPACE[name] if c == " " else FONTS[name]()[c][0]


def width(text, name):
    """Pixels one line of plain English takes."""
    return sum(char_width(c, name) for c in text)


def sample(path, texts):
    from PIL import Image
    im = Image.new("RGB", (240, 15 * (len(texts) * 2) + 4), (40, 48, 150))
    y = 2
    for name in FONTS:
        for t in texts:
            x = 4
            for c in t:
                if c != " ":
                    for r, bits in enumerate(FONTS[name]()[c][1]):
                        for b in range(8):
                            if bits & 0x80 >> b and x + b + 1 < im.width:
                                im.putpixel((x + b + 1, y + r + 1), (0, 0, 0))
                    for r, bits in enumerate(FONTS[name]()[c][1]):
                        for b in range(8):
                            if bits & 0x80 >> b and x + b < im.width:
                                im.putpixel((x + b, y + r), (255, 255, 255))
                x += char_width(c, name)
            y += 15
    im.resize((im.width * 4, im.height * 4), 0).save(path)


if __name__ == "__main__":
    sample(sys.argv[1], sys.argv[2:] or [
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz", "0123456789 !?.,:;'\"-+/()&%",
        "The quick brown fox jumps over", "the lazy dog. \"We'll go, Arc!\"", "Which way? That wall's sealed..."])
