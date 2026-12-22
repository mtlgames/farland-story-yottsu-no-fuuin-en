"""The graphics that hold text, redrawn in English (docs/re/graphics.md: the survey, one row per group).

    python -X utf8 tools/gfx.py [OUTDIR]     # every redrawn picture beside its original, as PNG (default work/gfx)

menu_sheet()   MAPCNS.SP3: map command menu, system menu, melee / ranged marks (G2-G4)
staff_roll()   MAP/MAP8.IMG + .CEL and the cells script 186 writes (G5); its text: gfx/staff.txt
title()        TITLE.SP3: the kana and the subtitle under the logo (G1); its letters: gfx/title_text.png,
               made from fonts/stint by `tools/gfx.py --letters`

tools/build.py asks files() for them. The letters are the game's own (tools/font.py).
"""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import font  # noqa: E402
from formats import TREE, img_image, lz_dec, picture, sp3_images  # noqa: E402
from lzss import lz_enc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "gfx"


# ---- drawing ----
def ink(text, name, tight=0):
    """{(x, y)} of a line of text, and its width; tight pixels are taken off the gaps, from the left."""
    dots, x = set(), 0
    for c in text:
        if c != " ":
            for r, bits in enumerate(font.FONTS[name]()[c][1]):
                dots |= {(x + b, r) for b in range(8) if bits & 0x80 >> b}
        x += font.char_width(c, name)
        if tight:
            x, tight = x - 1, tight - 1
    return dots, max(x for x, _ in dots) + 1


class Sheet:
    """A picture in the game's memory: w x h pixels, 4 or 8 bits each."""
    def __init__(self, data, w, bits):
        self.data, self.w, self.bits = bytearray(data), w, bits

    def get(self, x, y):
        if self.bits == 8:
            return self.data[y * self.w + x]
        v = self.data[(y * self.w + x) // 2]
        return v >> 4 if x & 1 else v & 15

    def put(self, x, y, c):
        if self.bits == 8:
            self.data[y * self.w + x] = c
            return
        i = (y * self.w + x) // 2
        self.data[i] = self.data[i] & 0x0F | c << 4 if x & 1 else self.data[i] & 0xF0 | c

    def clear(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.put(i, j, c)


def sp3_replace(raw, change):
    """An SP3 file with change(number, Sheet of 4-bit pixels) applied to its pictures."""
    o = struct.unpack_from("<I", raw, 4)[0]
    n4, n8 = struct.unpack_from("<HH", raw, o)
    o += 4 + n4 * 32 + n8 * 512
    n, o, out = struct.unpack_from("<H", raw, o)[0], o + 2, bytearray(raw[:o + 2])
    for i in range(n):
        data, end = lz_dec(raw, o + 6)
        new = change(i, data, raw[o + 4])
        out += raw[o:o + 6] + (lz_enc(new, raw[o + 9]) if new != data else raw[o + 6:end])
        o = end
    return bytes(out + raw[o:])


# ---- G2-G4: the menu sheet ----
PAPER, FACE, SHADE = 9, 15, 3
LABELS = [                                      # x, y, width of the cell; font; pixels taken off the gaps
    (0, 0, 48, "Move"), (0, 16, 48, "Shop"), (0, 32, 48, "Attack/Heal", "small", 4), (0, 48, 48, "Charge"),
    (0, 64, 48, "Weapon"), (0, 80, 48, "Item"), (0, 96, 48, "Trade"), (0, 112, 48, "Wait"),
    (48, 0, 64, "End Turn"), (48, 16, 64, "Unit List"), (48, 32, 64, "Save"), (48, 48, 64, "Load"),
    (48, 96, 48, "Warp"), (48, 112, 48, "Gather"), (56, 128, 64, "Full Map"), (0, 160, 66, "Settings"),
]
# Cells of 8x16: 直 接 間 and the slash. The game shows 直接 (melee), 間接 (ranged) or 直／間接: a sword and a bow with
# its arrow, and nothing for 接.
MARKS = [(24, 128), (224, 240)]                 # the first line of ink in the two sets
SWORD = """
......#
.....##
.....##
....##.
....##.
...##..
#..##..
##.#...
.###...
..##...
.#.##..
##..#..
#......
"""
BOW = """
.###...
.#.##..
.#..##.
.#...#.
.#...##
.#....#
#######
.#....#
.#...##
.#...#.
.#..##.
.#.##..
.###...
"""


def menu_sheet():
    def change(_, data, words):
        s = Sheet(data, words * 4, 4)
        for x, y, w, text, *how in LABELS:
            s.clear(x, y, w, 16, PAPER)
            dots, wide = ink(text, *how or ("big",))
            left, top = x + (w - wide) // 2, y + (2 if how else 1)
            for i, j in sorted(dots):
                for a, b in ((1, 0), (0, 1), (1, 1)):
                    if left + i + a < x + w and (i + a, j + b) not in dots:
                        s.put(left + i + a, top + j + b, SHADE)
            for i, j in dots:
                s.put(left + i, top + j, FACE)
        for ox, oy in MARKS:
            paper = s.get(ox - 1, oy)
            for n, art in enumerate((SWORD, "", BOW)):
                x = ox + 8 * n
                s.clear(x, oy, 8, 15, paper)
                on = {(i, j) for j, r in enumerate(art.split()) for i, c in enumerate(r) if c == "#"}
                for i, j in on:
                    for a, b in ((1, 0), (0, 1), (1, 1)) if paper == 0 else ():      # the second set has no shadow
                        if (i + a, j + b) not in on:
                            s.put(x + i + a, oy + j + b, SHADE)
                for i, j in on:
                    s.put(x + i, oy + j, FACE)
        return bytes(s.data)
    return sp3_replace((TREE / "MAPCNS.SP3").read_bytes(), change)


# ---- G5: the staff roll ----
CELLS, TILES = 640, 2048                        # of MAP8.CEL; of the upper half of MAP8.IMG, the only one with numbers


def staff_pages():
    """gfx/staff.txt: pages apart by a line ---; "Y X text", Y the row of 16 pixels, X pixels from the left or c for the
    middle of the 256 visible pixels."""
    out = [[]]
    for ln in (ART / "staff.txt").read_text(encoding="utf-8").splitlines():
        if ln.startswith("---"):
            out.append([])
        elif ln and ln[0] != "#":
            y, x, text = ln.split(" ", 2)
            out[-1].append((int(y), x, text))
    return out


def staff_roll():
    """(MAP8.IMG, MAP8.CEL, EXE address, the 16-bit words of script 186 from there on, [(x, y, cell) per page]).
    The commands between the pages stay; the cell commands are dealt out anew, their total is what the script has."""
    import credits_pages as roll
    from exeasm import DATA, DELTA, word
    base = word(roll.SCRIPTS + 4 * 186)
    rows, _ = roll.walk(roll.Vm(), base, word(roll.SCRIPTS + 4 * 187))
    where = [i for i, r in enumerate(rows) if r[1] == roll.SET]
    first, last = where[0], where[-1]
    pages, between, scroll = [], [], (0, 0)      # between: the words after each page's cells
    for pc, op, args, _ in rows[:first]:
        if op == roll.SCROLL:
            scroll = tuple(args)
    for i in range(first, last + 1):
        pc, op, args, _ = rows[i]
        if op == roll.SET:
            if not pages or between[-1]:
                pages.append(scroll)
                between.append([])
            continue
        if op == roll.SCROLL:
            scroll = tuple(args)
        size = 2 * (rows[i + 1][0] - pc)
        between[-1] += struct.unpack_from(f"<{size // 2}H", DATA, base + 2 * pc - DELTA)
    text = staff_pages()
    if len(text) != len(pages):
        sys.exit(f"gfx/staff.txt has {len(text)} pages, the roll {len(pages)}")
    cells, done = {bytes(256): 0}, []
    for n, (sx, sy) in enumerate(pages):
        page = Sheet(bytes(256 * 256), 256, 8)
        for y, x, line in text[n]:
            dots, wide = ink(line, "big")
            left = (256 - wide) // 2 if x == "c" else int(x)
            if left < 8 or left + wide > 248:
                sys.exit(f"gfx/staff.txt page {n + 1}: {line!r} runs from {left} to {left + wide}")
            for i, j in dots:
                page.put(left + i, y * 16 + 1 + j, 15)
        todo = []
        for cy in range(16):
            for cx in range(16):
                cell = b"".join(bytes(page.data[(cy * 16 + r) * 256 + cx * 16:][:16]) for r in range(16))
                if any(cell):
                    todo.append((sx + cx, sy + cy, cells.setdefault(cell, len(cells))))
        done.append(todo)
    if (used := sum(map(len, done))) > len(where):
        sys.exit(f"the staff roll sets {used} cells, the script has room for {len(where)}")
    if any(y == 0 for y, *_ in text[-1]):
        sys.exit("gfx/staff.txt: row 0 of the last page must stay empty")
    done[-1] += [(*pages[-1], 0)] * (len(where) - used)    # the commands left over: its first cell, blank
    words = []
    for todo, rest in zip(done, between):
        for put in todo:
            words += [roll.SET, *put]
        words += rest
    if len(words) != rows[last + 1][0] - rows[first][0]:
        sys.exit("the staff roll's script changed its length")
    if len(cells) > CELLS:
        sys.exit(f"the staff roll needs {len(cells)} different cells, the tileset holds {CELLS}")
    raw = (TREE / "MAP/MAP8.IMG").read_bytes()
    sheet, cel = Sheet(bytes(512 * 512), 512, 8), bytearray(4 + CELLS * 8)
    cel[:4] = (TREE / "MAP/MAP8.CEL").read_bytes()[:4]
    tiles = {}
    for cell, n in cells.items():
        for q in range(4):                       # tile t stands at x = t // 32 * 8, y = t % 32 * 8, as the game reads it
            at = q // 2 * 128 + q % 2 * 8
            tile = b"".join(cell[at + 16 * j:at + 16 * j + 8] for j in range(8))
            t = tiles.setdefault(tile, len(tiles))
            struct.pack_into("<H", cel, 4 + 2 * (n * 4 + q), t)
    if len(tiles) > TILES:
        sys.exit(f"the staff roll needs {len(tiles)} tiles of 8x8, the sheet holds {TILES}")
    for tile, t in tiles.items():
        for i, c in enumerate(tile):
            sheet.put(t // 32 * 8 + i % 8, t % 32 * 8 + i // 8, c)
    return raw[:0x208] + lz_enc(bytes(sheet.data), raw[0x20B]), bytes(cel), base + 2 * rows[first][0], words, done


# ---- G1: the title ----
SUBTITLE = "The Four Seals"
LEFT, TOP, WIDE, HIGH = 84, 117, 82, 18         # where its letters stand on the screen; their outline is 1 pixel more
MIDDLE = 127                                    # the shield's ridge
CLEAN = 115                                     # the row of the shield just above the old kana


def letters():
    """gfx/title_text.png from the font: the subtitle's coverage, 0-255. Run by hand (--letters), not by the build."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(ROOT / "fonts/stint/StintUltraCondensed-Regular.ttf"), 320)
    x0, y0, x1, y1 = f.getbbox(SUBTITLE, stroke_width=5)
    im = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(im).text((-x0, -y0), SUBTITLE, 255, font=f, stroke_width=5)
    im.resize((WIDE, HIGH), Image.LANCZOS).save(ART / "title_text.png")


def shield(x, y, old):
    """The shield's tip without the letters on it, None where it is over: the clean row, drawn together towards the tip."""
    left, right = 97 + (y - CLEAN) * 0.93, 158 - (y - CLEAN) * 0.93
    if not left <= x <= right:
        return None
    if x - left < 11 and x < MIDDLE:
        return old[min(97 + int(x - left), 107), CLEAN]
    if right - x < 9 and x > MIDDLE:
        return old[max(158 - int(right - x), 150), CLEAN]
    if abs(x - MIDDLE) <= 2:
        return old[x, CLEAN]
    return old[108 + (x * 7 + y * 5 + x * y) % 15, CLEAN]


def title():
    """TITLE.SP3 with the kana and 四つの封印 replaced by the letters of gfx/title_text.png, in the old subtitle's blue."""
    from PIL import Image
    raw = (TREE / "TITLE.SP3").read_bytes()
    table, o = struct.unpack_from("<II", raw)
    n4, _ = struct.unpack_from("<HH", raw, o)
    words = struct.unpack_from("<256H", raw, o + 4 + n4 * 32)       # the logo's colours; 0 is see-through
    pal = [tuple((w >> s & 31) * 8 for s in (0, 5, 10)) for w in words]
    solid = [i for i, w in enumerate(words) if w]
    nothing = words.index(0)
    count, _, _, at = struct.unpack_from("<HHII", raw, table + 12)
    spot = {}                                                       # pixel on the screen -> pixel in the sheet
    for i in range(count):
        _, _, x, y, u, v, w, h = struct.unpack_from("<4H4B", raw, table + at + 12 * i)
        spot.update({(x + a, y + b): (u + a, v + b) for a in range(w) for b in range(h)})
    im = Image.open(ART / "title_text.png")
    cover = {(LEFT + x, TOP + y): im.getpixel((x, y)) for x in range(WIDE) for y in range(HIGH)}

    def near(rgb):
        return min(solid, key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], rgb)))

    def change(_, data, words):
        s = Sheet(data, 256, 8)
        old = {p: s.get(*q) for p, q in spot.items()}
        for (x, y), q in spot.items():
            if y <= CLEAN or not 80 <= x < 176:
                continue
            base = shield(x, y, old)
            c = nothing if base is None else base
            a = cover.get((x, y), 0) / 255
            edge = max(cover.get((x + i, y + j), 0) for i in (-1, 0, 1) for j in (-1, 0, 1)) > 110
            if a > 0.2 or edge:
                down = (y - TOP) / HIGH                             # light above, deep blue below
                face = [int(p + (r - p) * down) for p, r in zip((216, 232, 255), (72, 120, 200))]
                c = near([int(v * min(1, a * 1.15)) for v in face])
            s.put(*q, c)
        return bytes(s.data)
    return sp3_replace(raw, change)


def files(exe):
    """{path on disc: bytes} of the redrawn files; the EXE gets the cells of the staff roll."""
    from exeasm import DELTA
    img, cel, at, words, _ = staff_roll()
    exe = bytearray(exe)
    struct.pack_into(f"<{len(words)}H", exe, at - DELTA, *words)
    return {"MAPCNS.SP3": menu_sheet(), "MAP/MAP8.IMG": img, "MAP/MAP8.CEL": cel, "TITLE.SP3": title(),
            "SLPS_007.97": bytes(exe)}


def title_picture(raw):
    """The logo as the title screen puts it together (without the crystal ball behind it)."""
    from PIL import Image
    table = struct.unpack_from("<I", raw)[0]
    _, c8, images = sp3_images(raw)
    count, _, _, at = struct.unpack_from("<HHII", raw, table + 12)
    out = Image.new("RGB", (256, 160))
    sheet = picture(256, 256, 8, c8[0], images[0][5])
    for i in range(count):
        _, _, x, y, u, v, w, h = struct.unpack_from("<4H4B", raw, table + at + 12 * i)
        out.paste(sheet.crop((u, v, u + w, v + h)), (x, y))
    return out


def main(outdir):
    from PIL import Image
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    pair = []
    for raw in ((TREE / "MAPCNS.SP3").read_bytes(), menu_sheet()):
        c4, _, im = sp3_images(raw)
        _, _, _, w, h, d = im[0]
        flat = bytes(v for b in d for v in (b & 15, b >> 4))
        pair.append(picture(w * 4, h, 8, c4[2] + [(0, 0, 0)] * 240, flat).crop((0, 0, 256, 256)))
    both = Image.new("RGB", (520, 256))
    both.paste(pair[0], (0, 0))
    both.paste(pair[1], (264, 0))
    both.save(out / "menu.png")
    both = Image.new("RGB", (520, 160))
    for i, raw in enumerate(((TREE / "TITLE.SP3").read_bytes(), title())):
        both.paste(title_picture(raw), (264 * i, 0))
    both.save(out / "title.png")
    img, cel, _, _, done = staff_roll()
    sheet = picture(*img_image(img))
    ids = struct.unpack(f"<{CELLS * 4}H", cel[4:])
    used = [c for todo in done for *_, c in todo if c]
    print(f"menu.png; staff.png: {len(done)} pages, {len(used)} cells set, {len(set(used))} different (at most {CELLS})")
    im = Image.new("RGB", (4 * 260, 4 * 244), (64, 0, 64))
    for p, todo in enumerate(done):
        grid = {(x % 16, y % 16): c for x, y, c in todo if c}
        page = Image.new("RGB", (256, 240))
        for (x, y), c in grid.items():
            for q in range(4):
                t = ids[c * 4 + q]
                page.paste(sheet.crop((t // 32 * 8, t % 32 * 8, t // 32 * 8 + 8, t % 32 * 8 + 8)),
                           (x * 16 + q % 2 * 8, y * 16 + q // 2 * 8))
        im.paste(page, (p % 4 * 260, p // 4 * 244))
    im.save(out / "staff.png")


if __name__ == "__main__":
    if sys.argv[1:] == ["--letters"]:
        letters()
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "work/gfx")
