"""The game's EXE with the English text engine (asm/engine.asm) and the English strings.

    python -X utf8 tools/engine.py        # assemble, place what script/ has, print how full the string pools are

The EXE is made longer, up to EXE_END: the console loads the free RAM behind the game's variables with it (files.md,
Free space). There stand the engine with its fonts, then the strings:

    DIRECT_LO  strings with codes that only the game's printer knows ([c], [k30], ...). Copied as they are.
    TOK_LO     all others. Where the game copies one of these into a buffer, the engine writes a 3-byte token instead,
               so no buffer cuts a long name (engine.md).
    MOVIE_LO   the movies' subtitles (tools/subtitles.py)

A string's old place is filled with zeros: a reference that was missed shows as nothing at all, not as Japanese.
"""
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import english  # noqa: E402
import font  # noqa: E402
import subtitles  # noqa: E402
from exeasm import DATA, DELTA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ENGINE, DIRECT_LO, TOK_LO, POOL_END = 0x800E0420, 0x800E2700, 0x800E2C00, 0x800E7000
MOVIE_LO, EXE_END = 0x800EE900, 0x800F1000      # the movies' subtitles, behind the battle overlays; there the heap begins
EVENT_LINE = 768                        # bytes of a dialogue line, with its NUL
IN_TOKEN = re.compile(r"[fp]\d|l\d+,\d+|@\d+|_|sp")        # codes draw_string knows
JAPANESE = re.compile(r"[\u3041-\u30ff\u4e00-\u9fff\uff66-\uff9f\uff01-\uff5e]")

# Where the code holds the place of a number inside a string: {string: {offset: [(address of the addiu, offset it
# counts from)]}}. Numbers that are missing here are reached through a reference of their own (refs, "+n").
OFFSETS = {
    0x8001FD10: {14: [(0x800335E0, 0)]}, 0x8001FD28: {8: [(0x8003355C, 0)]}, 0x8001FD3C: {10: [(0x800334D8, 0)]},
    0x8001FD50: {10: [(0x80033454, 0)]}, 0x8001FD64: {10: [(0x800333D0, 0)]}, 0x8001FD78: {14: [(0x8003334C, 0)]},
    0x8001FDB0: {8: [(0x800331FC, 0), (0x80033C8C, 0)]},
    0x800949A4: {25: [(0x800328A8, 22), (0x80032B1C, 22)], 42: [(0x800328B8, 22), (0x80032B2C, 22)]},
    0x80097BE4: {28: [(0x800474F8, 25), (0x80047690, 25)]},
}
# Copied piece by piece with offsets that count from elsewhere: the English must keep their bytes' shape
SENTENCE = {0x80021430, 0x80021434}     # class change: the engine appends them, whatever length the game's copy had
FIXED_SHAPE = {0x8001FE10: (-8, -3), 0x8001FE28: (3, 8), 0x8002137C: (1, 6)}


def u32(data, a, base=DELTA):
    return struct.unpack_from("<I", data, a - base)[0]


def assemble():
    """The longer EXE with the engine in it, and its labels."""
    # a folder for each call: the tests run side by side, and in a shared one they read each other's half-written files
    with tempfile.TemporaryDirectory(prefix="engine") as folder:
        return assemble_in(Path(folder))


def assemble_in(folder):
    exe = bytearray(DATA) + bytes(EXE_END - DELTA - len(DATA))
    struct.pack_into("<I", exe, 0x1C, EXE_END - 0x80010000)
    (folder / "exe.bin").write_bytes(exe)
    (folder / "fonts.bin").write_bytes(font.table("big") + font.table("small"))
    values = {"ENGINE": ENGINE, "ENGINE_END": DIRECT_LO, "TOK_LO": TOK_LO, "TOK_HI": POOL_END, "EVENT_BYTES": EVENT_LINE,
              "SPACE_BIG": font.SPACE["big"], "SPACE_SMALL": font.SPACE["small"], **subtitles.symbols()}
    args = [x for k, v in values.items() for x in ("-equ", k, f"0x{v:X}")]
    args += ["-strequ", "EXE_FILE", "exe.bin", "-strequ", "FONT_FILE", "fonts.bin"]
    r = subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "asm/engine.asm", "-root", folder, "-sym", "engine.sym",
                        "-erroronwarning", *args], cwd=folder, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"armips failed:\n{r.stdout}{r.stderr}")
    labels = {}
    for ln in (folder / "engine.sym").read_text(encoding="utf-8", errors="replace").splitlines():
        a, _, name = ln.partition(" ")
        if re.fullmatch(r"[0-9A-Fa-f]{8}", a) and name and name[0] not in ".@":
            labels[name.split(",")[0].lower()] = int(a, 16)
    return bytearray((folder / "exe.bin").read_bytes()), labels


def set_low(data, base, a, value, was=None):
    """Write the immediate of the addiu at a."""
    w = u32(data, a, base)
    if w >> 26 != 9 or was is not None and (w & 0xFFFF) != was & 0xFFFF:
        raise ValueError(f"{a:08x}: {w:08x} is not the addiu it should be")
    struct.pack_into("<I", data, a - base, w & 0xFFFF0000 | value & 0xFFFF)


def set_ref(data, base, ref, value):
    """Point a reference (tools/script.py, field refs) at value."""
    a = int(ref[1:], 16)
    if ref[0] == "P":
        struct.pack_into("<I", data, a - base, value)
        return
    reg = u32(data, a, base) >> 21 & 31
    lui = next((b for b in range(a - 4, a - 200, -4)
                if u32(data, b, base) >> 26 == 15 and (u32(data, b, base) >> 16 & 31) == reg), None)
    if lui is None:
        raise ValueError(f"{ref}: no lui")
    set_low(data, base, a, value)
    struct.pack_into("<I", data, lui - base, u32(data, lui, base) & 0xFFFF0000 | (value + 0x8000) >> 16)


def set_start(exe, a, was, now):
    """The code points register r at a number inside a string (addiu at a) and gets the string's start further down by
    subtracting the number's offset from r: make that `now` instead of `was`."""
    reg = u32(exe, a) >> 16 & 31
    sites = [b for b in range(a + 4, a + 0x80, 4)
             if u32(exe, b) >> 26 == 9 and u32(exe, b) >> 21 & 31 == reg and u32(exe, b) & 0xFFFF == -was & 0xFFFF]
    if len(sites) != 1:
        raise ValueError(f"{a:08x}: {len(sites)} places that subtract {was}")
    set_low(exe, DELTA, sites[0], -now, was=-was)


def number_offsets(e, new):
    """{old offset: offset in the English bytes} for the numbers the game writes into string e, in their order."""
    out, at = {}, 0
    for o, n in e.get("numbers", []):
        m = re.compile(rb"(?<!0)0{%d}(?!0)" % n).search(new, at)
        if not m:
            raise ValueError(f"{e['id']}: the English needs the zeros of every number, in the same order "
                             f"({', '.join('0' * d for _, d in e['numbers'])})")
        out[o] = m.start()
        at = m.end()
    return out


class Pool:
    def __init__(self, exe, lo, hi, what):
        self.exe, self.at, self.lo, self.hi, self.what, self.have = exe, lo, lo, hi, what, {}

    def put(self, raw, own=False):
        """Address of a copy of raw. own: a string the game writes into is not shared."""
        if raw in self.have and not own:
            return self.have[raw]
        a, end = self.at, self.at + len(raw) + 1
        if end > self.hi:
            sys.exit(f"the {self.what} pool is full ({self.hi - self.lo} bytes)")
        self.exe[a - DELTA:a - DELTA + len(raw)] = raw
        self.at = end + 3 & ~3
        if not own:
            self.have[raw] = a
        return a


def simple(text):
    """Can the engine draw it from a token?"""
    return all(kind == "text" or IN_TOKEN.fullmatch(s) for kind, s in english.pieces(text))


def place(exe_rows, battle_rows, overlays, field="en"):
    """(new EXE, {overlay path: new bytes}, pools). exe_rows, battle_rows: entries of script/ with the English in field;
    overlays: {name: (bytes, load address, {offset: refs})}."""
    exe, labels = assemble()
    direct = Pool(exe, DIRECT_LO, TOK_LO, "direct string")
    token = Pool(exe, TOK_LO, POOL_END, "token string")
    rows = [e for e in exe_rows if e.get(field) and e.get("status") not in ("debug", "keep")]
    for e in rows:                      # all old places first: a short string may stand inside another's bytes
        o = int(e["id"], 16) - DELTA
        exe[o:exe.index(b"\0", o)] = bytes(exe.index(b"\0", o) - o)
    for e in rows:
        old = int(e["id"], 16)
        new = english.encode(e[field])
        if old in FIXED_SHAPE:
            room = DATA.index(b"\0", old - DELTA) - (old - DELTA)
            if len(new) > room:
                raise ValueError(f"{e['id']}: {len(new)} bytes, {room} fit in place")
            for o in FIXED_SHAPE[old]:
                if new[o:][:3] != b"000":
                    raise ValueError(f"{e['id']}: no 000 at byte {o}")
            exe[old - DELTA:old - DELTA + len(new)] = new
            continue
        n = 60 if old in SENTENCE else e.get("copy", 60)
        if n < 3 and len(new) > n:
            raise ValueError(f"{e['id']}: the game copies {n} bytes, too few for a token")
        if n < 3 or not re.search(r"\w", re.sub(r"\[[^\]]*\]", "", e[field])):      # layout only: line breaks, blanks
            room = DATA.index(b"\0", old - DELTA) - (old - DELTA)
            if len(new) > room:
                raise ValueError(f"{e['id']}: {len(new)} bytes, {room} fit in place")
            exe[old - DELTA:old - DELTA + len(new)] = new
            continue
        where = number_offsets(e, new)
        a = (token if simple(e[field]) else direct).put(new, own=bool(where))
        other = e.get("en_at", {})
        if set(other) - set(e["refs"]) or (other and where):
            raise ValueError(f"{e['id']}: en_at must name places in refs, and the string must hold no numbers")
        for ref in e["refs"]:
            if ref in other:
                text = other[ref]
                set_ref(exe, DELTA, ref, (token if simple(text) else direct).put(english.encode(text)))
                continue
            ref, _, inside = ref.partition("+")
            set_ref(exe, DELTA, ref, a + (where[int(inside)] if inside else 0))
            if int(inside or 0):
                set_start(exe, int(ref[1:], 16), int(inside), where[int(inside)])
        for o, sites in OFFSETS.get(old, {}).items():
            for site, start in sites:
                set_low(exe, DELTA, site, where[o] - (where[start] if start else 0), was=o - start)
        if old == 0x80098018:
            struct.pack_into("<I", exe, labels["choose_ptr"] - DELTA, a)
    out = {}
    for e in battle_rows:
        if not e.get(field):
            continue
        new = english.encode(e[field])
        for slot in e["slots"]:
            name, o = slot.split(":")
            o = int(o, 16)
            data, base, refs = overlays[name]
            data = out.setdefault(name, bytearray(data))
            room = data.index(b"\0", o) - o
            data[o:o + room] = bytes(room)
            if len(new) <= room:
                data[o:o + len(new)] = new
                continue
            for ref in refs[o]:
                set_ref(data, base, ref, direct.put(new))
    movie = Pool(exe, MOVIE_LO, EXE_END, "subtitle")
    subtitles.install(exe, DELTA, labels, (movie, token))
    return bytes(exe), {n: bytes(d) for n, d in out.items()}, (direct, token, movie)


def main():
    import script
    rows = script.load()
    _, _, pools = script.place_all(rows)
    for p in pools:
        print(f"{p.what:14s} {p.at - p.lo:6d} of {p.hi - p.lo} bytes")


if __name__ == "__main__":
    main()
