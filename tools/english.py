"""English script text -> the bytes the text engine draws (asm/engine.asm), and the pixels it takes.

English is plain ASCII plus the codes of tools/textcodec.py, and three more:
    [sp]    a normal blank, for the end of a text, where editors and tables lose a real one
    [_]     a blank of the game's: 8 pixels, on the grid of 8
    [@N]    cursor to pixel N of the line, for columns and centred text
A normal blank is narrow. [wN] (frames per letter) is meant for Japanese letters: the build halves it, so a translator
copies it from the Japanese as it is.
"""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import font  # noqa: E402
import textcodec  # noqa: E402

NSP, XPOS = b"\x1c", 0x1F
TOKEN = re.compile(r"\[([^\]]*)\]")
FONT = {0: "big", 1: "big", 2: "small"}         # by the game's font number
WIDE = {0: 16, 1: 16, 2: 12}                    # pixels of a two-byte character
LINE = 8                                        # pixels per column of a [lX,Y] code


def pieces(text):
    """The text as ("code", body) and ("text", str) pieces."""
    at = 0
    for m in TOKEN.finditer(text):
        if m.start() > at:
            yield "text", text[at:m.start()]
        yield "code", m[1]
        at = m.end()
    if at < len(text):
        yield "text", text[at:]


def encode(text):
    out = bytearray()
    for kind, s in pieces(text):
        if kind == "text":
            if bad := [c for c in s if c == "\u3000" or "\uff61" <= c <= "\uff9f"]:
                raise ValueError(f"{bad[0]!r} in an English text")
            out += textcodec.encode(s).replace(b" ", NSP)
        elif s == "sp":
            out += NSP
        elif s == "_":
            out += b" "
        elif m := re.fullmatch(r"@(\d+)", s):
            if not 0 <= int(m[1]) <= 254:
                raise ValueError(f"[{s}]: the line has pixels 0-254")
            out += bytes([XPOS, int(m[1]) + 1])
        elif m := re.fullmatch(r"w(\d+)", s):
            out += b"/w%d/" % ((int(m[1]) + 1) // 2)
        else:
            out += textcodec.encode(f"[{s}]")
    return bytes(out)


def layout(text, number):
    """Where the text ends up in game font number: [page], a page = {row: right edge in pixels of its last ink}.
    [c] starts a page."""
    pages, row, x = [{}], 0, 0
    for kind, s in pieces(text):
        if kind == "code":
            if s == "c":
                pages.append({})
                row = x = 0
            elif s == "sp":
                x += font.SPACE[FONT[number]]
            elif s == "_":
                x = (x + 7) // 8 * 8 + 8
            elif s[0] == "@":
                x = int(s[1:])
            elif s[0] == "f":
                number = int(s[1:])
            elif s[0] == "l" and "," in s:
                col, row = map(int, s[1:].split(","))
                x = col * LINE
            continue
        for c in s:
            if c == "\n":
                row, x = row + 1, 0
                pages[-1].setdefault(row, 0)
                continue
            x += font.char_width(c, FONT[number]) if c < "\x7f" else WIDE[number]
            if c != " ":
                pages[-1][row] = max(pages[-1].get(row, 0), x - 1)
    return [p for p in pages if p]


def width(text, number):
    """Pixels of the widest line."""
    return max((w for p in layout(text, number) for w in p.values()), default=0)


def wrap(text, limit, number):
    """Plain words broken into lines of at most limit pixels; codes stay where they are, as part of their word."""
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            new = f"{line} {word}" if line else word
            if line and width(new, number) > limit:
                out.append(line)
                line = word
            else:
                line = new
        out.append(line)
    return "\n".join(out)
