"""The game's text bytes <-> script text (docs/re/text.md). encode(decode(raw)) == raw for every string (test_script).

Shift-JIS, ASCII and half-width kana stay as they are; 0A is a real line break. In brackets:
    [c] [k30] [w5] [f2] [p1] [n1] [h1] [v1] [l12,3]   the printer's slash codes: /c, /k30/ ... /l12,3/
    [/]     a single slash byte: the start or end of a code that the game puts together itself
    [x02]   any other byte or byte pair, in hex
A plain "/" in the text stands for a slash on screen and is stored doubled, as the printer needs it.
"""
import re

# The printer's own idea of a two-byte character (80028958). cp932 would also pair up F0-FC, which are single here.
LEAD = {*range(0x81, 0xA0), *range(0xE0, 0xEC)}
CODE = re.compile(rb"/(?:c|[kwfpnhv]\d+/|l\d+,\d+/)")
TOKEN = re.compile(r"\[([^\]]*)\]")


def decode(raw):
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if b == 0x2F:
            if raw[i + 1:i + 2] == b"/":
                out.append("/")
                i += 2
            elif m := CODE.match(raw, i):
                out.append(f"[{m[0].strip(b'/').decode()}]")
                i = m.end()
            else:
                out.append("[/]")
                i += 1
        elif b in LEAD:
            pair = raw[i:i + 2]
            char = pair.decode("cp932", "replace")
            ok = len(pair) == 2 and len(char) == 1 and char != "\ufffd" and char.encode("cp932") == pair
            out.append(char if ok else f"[x{pair.hex().upper()}]")
            i += len(pair)
        else:
            if b == 0x0A or 0x20 <= b <= 0x7E and b not in b"[]\\":
                out.append(chr(b))
            elif 0xA1 <= b <= 0xDF:
                out.append(bytes([b]).decode("cp932"))
            else:
                out.append(f"[x{b:02X}]")
            i += 1
    return "".join(out)


def _token(body):
    if body == "/":
        return b"/"
    if re.fullmatch(r"x(?:[0-9A-F]{2})+", body):
        return bytes.fromhex(body[1:])
    code = b"/c" if body == "c" else f"/{body}/".encode("ascii", "replace")
    if not CODE.fullmatch(code):
        raise ValueError(f"unknown code [{body}]")
    return code


def _plain(text):
    if bad := [c for c in text if c in "[]\\" or c < " " and c != "\n"]:
        raise ValueError(f"write {bad[0]!r} as [x{ord(bad[0]):02X}]")
    return text.replace("/", "//").encode("cp932")        # UnicodeEncodeError names a character the font can't have


def encode(text):
    out, at = bytearray(), 0
    for m in TOKEN.finditer(text):
        out += _plain(text[at:m.start()]) + _token(m[1])
        at = m.end()
    return bytes(out + _plain(text[at:]))
