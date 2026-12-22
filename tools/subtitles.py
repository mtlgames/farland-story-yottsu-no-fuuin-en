"""The movies' subtitles (script/movies.json) and the English title in the opening's title card, as asm/engine.asm draws
them over the movies while they play (docs/re/engine.md, Movies).

    python -X utf8 tools/subtitles.py            # sizes; subtitles that are on screen too briefly to be read
"""
import json
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import disc  # noqa: E402
import english  # noqa: E402
from lzss import lz_enc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FPS = 15
WIDTH, FONT = 224, 2                    # pixels of a line, game font (tools/batches.py checks the same)
SCREEN = 256
FASTEST = 21                            # letters per second a reader can follow

# The title card in SINE01: the part of the picture where the English title differs from the Japanese one, and the numbers
# of the frames (the first is 1). The card is the title screen's logo, LOGO_DOWN pixels lower.
CARD = {"X": 80, "Y": 123, "W": 96, "H": 38, "FIRST": 553, "CLEAN": 557, "FADE": 571, "LAST": 611}
LOGO_DOWN = 8
COLOURS = 64


def entries():
    """{movie: its subtitles}"""
    out = {}
    for e in json.loads((ROOT / "script/movies.json").read_text(encoding="utf-8")):
        out.setdefault(e["id"].split("_")[0], []).append(e)
    return out


def frame(seconds):
    """Number of the frame shown at that time."""
    return round(seconds * FPS) + 1


def text(en):
    """Bytes of one subtitle: lines centred with 1F nn; a single line stands in the lower row."""
    lines = english.wrap(en, WIDTH, FONT).split("\n")
    if len(lines) > 2:
        raise ValueError(f"three lines: {en}")
    if len(lines) == 2:                 # as even as it goes, not one word left for the second line
        whole = english.width(" ".join(lines), FONT)
        lines = next(two for w in range(whole // 2, WIDTH + 1) if len(two := english.wrap(en, w, FONT).split("\n")) == 2)
    out = b"\n" if len(lines) == 1 else b""
    for i, ln in enumerate(lines):
        if bad := [c for c in ln if not " " <= c <= "~"]:
            raise ValueError(f"{bad[0]!r} in a subtitle: {en}")
        x = (SCREEN - english.width(ln, FONT)) // 2
        out += (b"\n" if i else b"") + bytes([english.XPOS, x]) + ln.encode("ascii")
    return out


def packed(rows):
    """{u8 frames since the end of the one before, u8 frames it stays, text, 0} for each subtitle, then two zeros."""
    out, at = b"", 0
    for e in rows:
        start, end = frame(e["start"]), frame(e["end"])
        if not at <= start < end:
            raise ValueError(f"{e['id']}: begins before the last one ends, or ends before it begins")
        while start - at > 255:         # an empty one in between
            out += bytes([254, 1, 0])
            at += 255
        if end - start > 255:
            raise ValueError(f"{e['id']}: longer than {255 // FPS} seconds")
        out += bytes([start - at, end - start]) + text(e["en"]) + b"\0"
        at = end
    return out + b"\0\0"


def place(movie):
    """How the player gets a movie's place on the disc: minute, second and sector in BCD, as a word. Movies never move."""
    lba = disc.iso_files()[f"STR/{movie}.STR"][0] + 150
    bcd = [n // 10 * 16 + n % 10 for n in (lba // 4500, lba // 75 % 60, lba % 75)]
    return int.from_bytes(bytes(bcd), "little")


def card():
    """The English title's pixels, packed: 64 colours, then a byte per pixel: 0 keep the movie's, 1 the crystal ball without a
    title (the engine copies it from an earlier frame), else a colour + 2."""
    from PIL import Image
    import gfx
    old, new = (gfx.title_picture(raw) for raw in ((gfx.TREE / "TITLE.SP3").read_bytes(), gfx.title()))
    was, now = old.load(), new.load()
    at = [(CARD["X"] + x, CARD["Y"] - LOGO_DOWN + y) for y in range(CARD["H"]) for x in range(CARD["W"])]
    changed = {(x, y) for x in range(old.width) for y in range(old.height) if was[x, y] != now[x, y]}
    if changed - set(at):
        raise ValueError("the English title differs from the Japanese one outside of CARD")
    # The movie is a compressed picture: around the old letters it has blurred, so the pixels beside a change go as well.
    near = {(x + i, y + j) for x, y in changed for i in range(-2, 3) for j in range(-2, 3)}
    drawn = [p for p in at if p in near and any(now[p])]
    im = Image.new("RGB", (len(drawn), 1))
    im.putdata([now[p] for p in drawn])
    im = im.quantize(COLOURS, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    colour = dict(zip(drawn, im.tobytes()))
    pal = bytes(im.getpalette()[:3 * COLOURS]).ljust(3 * COLOURS, b"\0")
    return lz_enc(pal + bytes(colour[p] + 2 if p in colour else int(p in near) for p in at), 1)


def symbols():
    """Values asm/engine.asm needs."""
    return {"MOVIES": len(entries())} | {f"CARD_{k}": v for k, v in CARD.items()}


def install(exe, delta, labels, pools):
    """Put texts and title into the pools (tools/engine.py's Pool), the first with room, and point the engine at them."""
    def put(raw):
        for p in pools:
            if p.at + len(raw) < p.hi:
                return p.put(raw, own=True)
        sys.exit("no room for the subtitles")
    texts = {m: packed(rows) for m, rows in entries().items()}
    if next(iter(texts)) != "SINE01":
        sys.exit("SINE01 must come first: the engine takes the first movie for the one with the title card")
    where = {m: put(raw) for m, raw in sorted(texts.items(), key=lambda t: -len(t[1]))}
    for i, m in enumerate(texts):
        struct.pack_into("<II", exe, labels["movie_table"] - delta + 8 * i, place(m), where[m])
    struct.pack_into("<I", exe, labels["card_ptr"] - delta, put(card()))


def main():
    for m, rows in entries().items():
        print(f"{m} {len(rows):3d} subtitles, {len(packed(rows))} bytes")
        for e in rows:
            if (speed := len(e["en"]) / (e["end"] - e["start"])) > FASTEST:
                print(f"  {e['id']}: {speed:.0f} letters a second: {e['en']}")
    print(f"title card: {len(card())} bytes")


if __name__ == "__main__":
    main()
