"""limits.py: does the built disc differ from the original only where it may? (the skill's romdiff.py, for a disc)

    python -X utf8 tools/limits.py [build/farland_en.bin]      # exit 0 only when every difference is allowed

Reads the finished image, not the build's own data:
- disc: a sector may differ only in the directory, and in the old and new places of the files in FILES. The movies, the
  music and the four audio tracks are the original's, byte for byte.
- EXE: the code patches of asm/engine.asm (HOOKS, a fixed list: a new hook has to be entered here), the old places of
  translated strings, the pointers to them, the rows of moved files in the file table, the staff roll's cells. Behind
  the original's end: engine and strings, and zeros between the string pool and the subtitles.
- battle overlays: translated strings and the pointers to them.
- event files: texts, and in front of a voice of script/voice.json a portrait and a text; the voice gets the CHAIN flag.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import build  # noqa: E402
import disc  # noqa: E402
import engine  # noqa: E402
import script  # noqa: E402
import spoken  # noqa: E402
from exeasm import DATA, DELTA  # noqa: E402
from formats import eve_parse  # noqa: E402

FILES = re.compile(r"SLPS_007\.97|EVE/\w+\.EVE|BIN/[LR]_\w+\.BIN|MAPCNS\.SP3|TITLE\.SP3|MAP/MAP8\.(IMG|CEL)")
SECTOR = disc.SECTOR
ADDIU, LUI = 9, 15
HOOKS = [tuple(int(x, 16) for x in r.split("-")) for r in """
8000F81C-8000F820 80028958-80028960 8002E570-8002E578 8002E59C-8002E5A0 8002EA14-8002EA18 800326D8-800326DC
80033220-80033224
80033238-8003323C
8003326C-80033270 800332C8-800332CC 800332E4-800332E8 80033370-80033374 800333F4-800333F8 80033478-8003347C
800334FC-80033500 80033580-80033584 80033604-80033608 80033674-80033678 800336C8-800336CC 800336E4-800336E8
800338CC-800338D0 800338E8-800338EC 80033EA4-80033EA8 80033EF8-80033EFC 80039958-80039960 80039D00-80039D0C
80039D1C-80039D20 800401C4-800401CC 80049250-80049254 80049264-80049268 80049284-80049288 80049298-8004929C
800494E8-800494F0 8004A27C-8004A280 8004A2C0-8004A2C4 8004A9DC-8004A9E0 8004BAFC-8004BB1C 8004C314-8004C318 8004C3D0-8004C3D4 8004E66C-8004E670 8004E6CC-8004E704
8004EB04-8004EB08 8004EC14-8004EC1C 8005AD38-8005AD3C 8005AD70-8005AD74 8005AE54-8005AE5C 800653B0-800653B4
800655C0-800655C4 80065618-80065624 80065848-80065850 80065C00-80065C04""".split()]


def original(name):
    return (disc.TREE / name).read_bytes()


def runs(old, new, base):
    """[(first, end)] of the 4-byte words that differ."""
    out = []
    for o in range(0, len(old), 4):
        if old[o:o + 4] != new[o:o + 4]:
            if out and out[-1][1] == base + o:
                out[-1][1] += 4
            else:
                out.append([base + o, base + o + 4])
    return out


class Allowed:
    """Which bytes of a program file may differ."""
    def __init__(self, old, base):
        self.old, self.base, self.free, self.immediate = old, base, bytearray(len(old)), set()

    def area(self, lo, hi):
        self.free[lo - self.base:hi - self.base] = b"\1" * (hi - lo)

    def string(self, a):
        self.area(a, self.base + self.old.index(b"\0", a - self.base))

    def ref(self, ref):
        """The pointer word, or the addiu, its lui up to 200 bytes before it and the code that counts from it."""
        a = int(ref[1:].partition("+")[0], 16)
        if ref[0] == "P":
            self.area(a, a + 4)
        else:
            self.immediate |= set(range(a - 200, a + 0x80, 4))

    def problems(self, new, what):
        out = []
        for lo, hi in runs(self.old, new[:len(self.old)], self.base):
            for a in range(lo, hi, 4):
                o = a - self.base
                was, now = self.old[o:o + 4], new[o:o + 4]
                if all(x == y or f for x, y, f in zip(was, now, self.free[o:o + 4])):
                    continue
                if a in self.immediate and was[2:] == now[2:] and was[3] >> 2 in (ADDIU, LUI):
                    continue
                out.append(f"{what} {a:08X}: {was.hex()} -> {now.hex()}")
        return out


def exe_problems(new, moved, rows):
    """moved: LBAs of the files that have a new row in the file table."""
    ok = Allowed(DATA, DELTA)
    for lo, hi in HOOKS:
        ok.area(lo, hi)
    for name, entries in rows.items():
        if name.startswith("exe/"):
            for e in entries:
                if e.get("en") and e.get("status") not in ("debug", "keep"):
                    ok.string(int(e["id"], 16))
                    for ref in e["refs"]:
                        ok.ref(ref)
    for places in engine.OFFSETS.values():
        for a, _ in (x for sites in places.values() for x in sites):
            ok.immediate.add(a)
    for a in range(disc.TABLE, disc.TABLE_END, 8):
        if struct.unpack_from("<I", DATA, a - DELTA)[0] in moved:
            ok.area(a, a + 8)
    import gfx
    _, _, at, words, _ = gfx.staff_roll()
    ok.area(at, at + 2 * len(words))
    out = ok.problems(new, "EXE")
    if len(new) != engine.EXE_END - DELTA:
        out.append(f"EXE: {len(new)} bytes long")
    if any(new[len(DATA):engine.ENGINE - DELTA]):
        out.append("EXE: something stands in the game's variables")
    if any(new[engine.POOL_END - DELTA:engine.MOVIE_LO - DELTA]):
        out.append("EXE: something stands where the battle overlays load")
    return out


def overlay_problems(name, new, rows):
    old, base = original(f"BIN/{name}.BIN"), script.OVERLAY[name[0]]
    ok = Allowed(old, base)
    where = {o: refs for o, _, refs in script.overlay_strings(name)}
    for e in rows["battle.json"]:
        for slot in e["slots"]:
            n, o = slot.split(":")
            if n == name and e.get("en"):
                ok.string(base + int(o, 16))
                for ref in where[int(o, 16)]:
                    ok.ref(ref)
    return ok.problems(new, name) + ([] if len(new) == len(old) else [f"{name}: {len(new)} bytes, was {len(old)}"])


def event_problems(name, new):
    """The original's chunks in their order, with only the texts exchanged, the added ones before flagged voices, and
    portraits of the file put back."""
    old, known, out, i, voice, added = eve_parse(original(f"EVE/{name}.EVE")), spoken.lines().get(name, {}), [], 0, 0, []
    back = True                          # all that was added so far is portraits from further up
    for kind, sub, data, pad in eve_parse(new):
        if i == len(old):
            return [*out, f"{name}: chunks behind the last one"]
        k, s, d, p = old[i]
        flagged = kind == spoken.VOICE and sub & spoken.CHAIN
        if (kind, sub & ~spoken.CHAIN if flagged else sub) == (k, s) and (kind == spoken.TEXT or (data, pad) == (d, p)):
            i, voice = i + 1, voice + (kind == spoken.VOICE)
            if flagged and (voice not in known or [x for x in added if x != spoken.FACE] != [spoken.TEXT]):
                out.append(f"{name}: voice {voice} is flagged, before it stand {added}")
            if added and not flagged and not back:
                out.append(f"{name}: chunk {i} has something new before it")
            added, back = [], True
        elif kind in (spoken.FACE, spoken.TEXT):
            added.append(kind)
            back &= kind == spoken.FACE and any((sub, data) == c[1:3] for c in old[:i] if c[0] == kind)
        else:
            return [*out, f"{name}: chunk {i} was {k}/{s}, is {kind}/{sub}"]
    return out + ([] if i == len(old) and not added else [f"{name}: {len(old) - i} chunks lost, {len(added)} at the end"])


def directory(image):
    """The sectors of the disc's directory: the descriptors, path tables and root from 16 on, and each folder's records.
    What they say is compared through disc.iso_files()."""
    def sector(lba):
        image.seek(lba * SECTOR + disc.DATA_AT)
        return image.read(2048)

    root, = struct.unpack_from("<I", sector(16), 156 + 2)
    out, d, o = set(range(16, root + 1)), sector(root), 0
    while o < len(d) and d[o]:
        lba, size = (struct.unpack_from("<I", d, o + x)[0] for x in (2, 10))
        if d[o + 25] & 2:
            out |= set(range(lba, lba + (size + 2047) // 2048))
        o += d[o]
    return out


def sectors_differ(old, new, count):
    """Numbers of the sectors that are not the same, in the first count of both files."""
    out, step = [], 512
    for lba in range(0, count, step):
        a, b = old.read(step * SECTOR), new.read(step * SECTOR)
        if a != b:
            out += [lba + i for i in range(step) if a[i * SECTOR:(i + 1) * SECTOR] != b[i * SECTOR:(i + 1) * SECTOR]]
    return [lba for lba in out if lba < count]


def main():
    image = Path(sys.argv[1]) if len(sys.argv) > 1 else disc.ROOT / "build/farland_en.bin"
    disc.extract()
    rows, was, now = script.load(), disc.iso_files(), disc.iso_files(image)
    out = [] if set(was) == set(now) else [f"files added or lost: {sorted(set(was) ^ set(now))}"]
    data, moved = {}, set()
    count = disc.track1().stat().st_size // SECTOR
    with open(disc.track1(), "rb") as old, open(image, "rb") as new:
        may = directory(old)
        if directory(new) != may:
            out.append("the directory itself has moved")
        for name, (lba, size) in now.items():
            if name.startswith("DA/"):
                continue
            if now[name] == was[name] and not FILES.fullmatch(name):
                continue
            if not FILES.fullmatch(name):
                out.append(f"{name}: moved or resized, but it holds no text")
                continue
            new.seek(lba * SECTOR)
            n = build.sectors(name, size)
            raw = new.read(n * SECTOR)
            data[name] = b"".join(raw[i + 24:i + 2072] for i in range(0, len(raw), SECTOR))[:size]
            for place, length in (was[name], now[name]):
                may |= set(range(place, place + build.sectors(name, length)))
            if lba != was[name][0] or size != was[name][1]:
                moved.add(was[name][0])
        old.seek(0)
        new.seek(0)
        # moved files lie behind the last movie, where the original has 150 empty sectors and then the audio
        end = max(lba + build.sectors(n, disc.stored_size(n)) for n, (lba, _) in was.items() if not n.startswith("DA/"))
        out += [f"sector {lba} differs, it belongs to no file with text" for lba in sectors_differ(old, new, end)
                if lba not in may][:20]
        tracks = image.stat().st_size // SECTOR - sum(p.stat().st_size // SECTOR for p in audio())
        new.seek(tracks * SECTOR)
        for p in audio():
            if p.read_bytes() != new.read(p.stat().st_size):
                out.append(f"{p.name}: not the original's audio")
        new.seek(end * SECTOR)
        for lba in range(end, tracks):
            sector = new.read(SECTOR)
            if lba not in may and any(sector[24:2072]):
                out.append(f"sector {lba} behind the movies holds something of no file")
    changed = {n: d for n, d in data.items() if d != original(n)[:len(d)] or len(d) != len(original(n))}
    for name, d in changed.items():
        if name == build.EXE:
            out += exe_problems(d, moved, rows)
        elif name.startswith("BIN/"):
            out += overlay_problems(Path(name).stem, d, rows)
        elif name.startswith("EVE/"):
            out += event_problems(Path(name).stem, d)
    print("\n".join(out[:60]) or f"every difference is allowed: {len(changed)} files changed, {len(moved)} of them moved; "
          f"{count} sectors compared")
    return 1 if out else 0


def audio():
    return sorted(p for p in disc.track1().parent.glob("*.bin") if p != disc.track1())


if __name__ == "__main__":
    sys.exit(main())
