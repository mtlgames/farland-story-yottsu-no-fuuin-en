"""The English text engine: what goes into the pools, and its routines run on their own (Unicorn, a MIPS emulator)."""
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402

try:
    import unicorn
    from unicorn import mips_const as reg
except ImportError:
    unicorn = None

HAVE_ROM = (disc.TREE / "SLPS_007.97").is_file()
STOP, STACK, BUF, OBJ, TEX = 0x801F0000, 0x801E0000, 0x80100000, 0x80110000, 0x80120000


def setUpModule():
    if not HAVE_ROM:
        raise unittest.SkipTest("the original disc is not unpacked (tools/build.py does it)")


class Console:
    """The English EXE in memory; call() runs one routine to its return."""
    def __init__(self, exe):
        self.uc = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 + unicorn.UC_MODE_LITTLE_ENDIAN)
        self.uc.mem_map(0, 0x200000)
        self.write(0x80010000, bytes(exe[0x800:]))

    def write(self, a, data):
        self.uc.mem_write(a & 0x1FFFFF, data)

    def read(self, a, n):
        return bytes(self.uc.mem_read(a & 0x1FFFFF, n))

    def text(self, a):
        data = self.read(a, 2048)
        return data[:data.index(b"\0")]

    def call(self, a, *args, s0=0):
        for r, v in zip((reg.UC_MIPS_REG_A0, reg.UC_MIPS_REG_A1, reg.UC_MIPS_REG_A2, reg.UC_MIPS_REG_A3), args):
            self.uc.reg_write(r, v)
        self.uc.reg_write(reg.UC_MIPS_REG_S0, s0)
        self.uc.reg_write(reg.UC_MIPS_REG_SP, STACK)
        self.uc.reg_write(reg.UC_MIPS_REG_RA, STOP)
        self.uc.emu_start(a, STOP, count=2_000_000)
        assert self.uc.reg_read(reg.UC_MIPS_REG_PC) & 0xFFFFFFFF == STOP, "did not return"
        assert self.uc.reg_read(reg.UC_MIPS_REG_SP) & 0xFFFFFFFF == STACK, "stack pointer changed"
        return self.uc.reg_read(reg.UC_MIPS_REG_V0) & 0xFFFFFFFF

    def expand(self, raw):
        """raw with every token replaced by its string and the fillers gone."""
        def pool(m):
            return self.text(0x800E0000 + 4 * ((m[1][0] & 0x7F) << 7 | m[1][1] & 0x7F))
        return re.sub(rb"[\x1d\x1e]([\x80-\xff]{2})", pool, raw).replace(b"\x1b", b"")


def marked():
    import markers
    import script
    rows = markers.fill_script(script.load())
    return rows, *script.place_all(rows)


class PlaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.exe, cls.overlays, _ = marked()

    def test_the_program_covers_the_pools(self):
        import engine
        size = struct.unpack_from("<I", self.exe, 0x1C)[0]
        self.assertEqual((0x80010000 + size, len(self.exe) % 2048), (engine.POOL_END, 0))

    def test_every_reference_leads_to_its_english(self):
        """Follow the pointer words the way the game does."""
        import english
        import engine
        n = 0
        for name, rows in self.rows.items():
            for e in rows if name.startswith("exe/") else ():
                old = int(e["id"], 16)
                if not e.get("en") or old in engine.FIXED_SHAPE or e.get("status") in ("debug", "keep"):
                    continue
                for ref in e["refs"]:
                    if ref[0] == "P" and "+" not in ref:
                        a = struct.unpack_from("<I", self.exe, int(ref[1:], 16) - engine.DELTA)[0]
                        end = self.exe.index(b"\0", a - engine.DELTA)
                        self.assertEqual(self.exe[a - engine.DELTA:end], english.encode(e["en"]), e["id"])
                        n += 1
        self.assertGreater(n, 400)

    def test_one_string_with_two_wordings(self):
        """Field en_at: the reference named there gets its own English, the others the entry's."""
        import engine
        import english
        rows = [e for r in self.rows.values() for e in r if e.get("en_at")]
        self.assertIn("800215c0", [e["id"] for e in rows])
        for e in rows:
            for ref in e["refs"]:
                a = int(ref[1:], 16)
                low, = struct.unpack_from("<h", self.exe, a - engine.DELTA)
                lui, = struct.unpack_from("<I", self.exe, a - 4 - engine.DELTA)
                o = ((lui & 0xFFFF) << 16) + low - engine.DELTA
                self.assertEqual(self.exe[o:self.exe.index(b"\0", o)], english.encode(e["en_at"].get(ref, e["en"])), ref)

    def test_numbers_must_be_in_the_english(self):
        import engine
        e = {"id": "80094a24", "numbers": [[0, 4]]}
        self.assertEqual(engine.number_offsets(e, b"Sells for 0000 Gold."), {0: 10})
        for bad in (b"Gold", b"000 Gold", b"00000 Gold"):
            with self.assertRaises(ValueError):
                engine.number_offsets(e, bad)


@unittest.skipIf(unicorn is None, "pip install unicorn")
class RoutineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import engine
        cls.rows, exe, _, pools = marked()
        _, cls.labels = engine.assemble()
        cls.pc = Console(exe)
        cls.item = struct.unpack_from("<I", exe, 0x800990F0 + 20 - engine.DELTA)[0]     # the name of item 1

    def test_copy_into_a_column(self):
        self.assertEqual(self.pc.call(0x800401C4, BUF, self.item, 16), 16)
        raw = self.pc.read(BUF, 16)
        self.assertEqual((raw[0], raw[3:]), (0x1D, b" " * 13))
        self.assertEqual(self.pc.expand(raw).rstrip(), self.pc.text(self.item))
        self.pc.write(BUF + 0x100, b"abc\0")                                          # a text outside the pool: as before
        self.pc.call(0x800401C4, BUF, BUF + 0x100, 6)
        self.assertEqual(self.pc.read(BUF, 6), b"abc   ")

    def test_length_covers_the_pixels(self):
        import english
        import textcodec
        for name in ("exe/items.json", "exe/names.json", "exe/item_menu.json"):
            for e in self.rows[name]:
                if not e.get("en") or "\n" in e["en"] or "[" in e["en"]:
                    continue
                raw = english.encode(e["en"])
                self.pc.write(0x800E6F00, raw + b"\0")
                got = self.pc.call(0x8005AE54, 0x800E6F00) if len(raw) < 0xFF else 0
                want = -(-sum(w for w in [self.advance(e["en"])]) // 8)
                self.assertEqual(got, want, textcodec.decode(raw))

    @staticmethod
    def advance(text):
        import font
        return sum(font.char_width(c, "big") for c in text)

    def test_append_returns_the_end(self):
        self.pc.write(BUF, bytes(64))
        end = self.pc.call(0x8005AD38, BUF, self.item)
        self.assertEqual(end, BUF + len(self.pc.text(BUF)))
        self.pc.call(0x8005AD70, BUF, self.item)
        name = self.pc.text(self.item)
        self.assertEqual(self.pc.expand(self.pc.text(BUF)), name + name)

    def test_shop_and_weapon_windows(self):
        """Every item: name, description, users and effect, in buffers no longer than the game's."""
        for item in range(1, 100):
            for a, args in ((0x80039958, (BUF, item)), (0x800494E8, (OBJ, BUF, item))):
                self.pc.write(BUF, bytes(1024))
                self.pc.write(OBJ, bytes(64))
                self.pc.call(a, *args)
                raw = self.pc.text(BUF)
                self.assertLess(len(raw), 240, item)
                text = self.pc.expand(raw)
                self.assertIn(b"/l0,3/" if a == 0x80039958 else b"/l0,4/", text)
                self.assertEqual(text.count(b"\n") + text.count(b"/l0,") >= 3, True, text)

    def test_quantity_list_of_the_shop(self):
        """One row for a weapon, three for bag items: each but the last ends its line, prices in one column."""
        sizes = set()
        for item in range(1, 100):
            price = struct.unpack("<h", self.pc.read(0x800990F4 + item * 0x14, 2))[0]
            if not 0 < price < 6000:
                continue
            self.pc.write(0x800E01F4, struct.pack("<I", 65000))
            self.pc.write(OBJ, bytes(64))
            self.pc.write(BUF, bytes(256))
            self.pc.call(0x80039B80, OBJ, BUF, item)
            lines = self.pc.expand(self.pc.text(BUF)).split(b"\n")
            sizes.add(len(lines))
            for line in lines:
                self.assertRegex(line, rb"^[ \d]\d\x1cfor\x1f\x29[ \d]{4}\d$")
                n, _, cost = line.partition(b"\x1cfor\x1f\x29")
                self.assertEqual(int(cost), int(n) * price)
        self.assertEqual(sizes, {1, 3})

    def test_drawing_stays_inside_the_box_and_moves_the_cursor(self):
        import english
        w, h = 100, 32
        for number in (0, 2):
            text = "Wide words & 12/3 that run out of the box"
            tex = bytes(w // 2 * (h + 40))
            self.pc.write(TEX, tex)
            obj = bytearray(0x34)
            struct.pack_into("<I", obj, 4, TEX)
            struct.pack_into("<4h", obj, 0x16, w, h, 0, 14)
            struct.pack_into("<2h", obj, 0x1E, 0, 14)
            obj[0x29], obj[0x2A], obj[0x2B] = number, 16, 1
            self.pc.write(OBJ, bytes(obj))
            self.pc.write(0x800E6E00, english.encode(text) + b"\0")
            self.pc.call(self.labels["draw_string"], 0x800E6E00, s0=OBJ)
            x, = struct.unpack("<h", self.pc.read(OBJ + 0x1A, 2))
            self.assertEqual(x - 1, english.width(text, number))
            out = self.pc.read(TEX, len(tex))
            self.assertTrue(any(out[:w // 2 * h]))
            self.assertFalse(any(out[w // 2 * h:]), "drew below the box")

    def test_the_printer_draws_every_character_itself(self):
        """One step of the game's printer per character: it must come back at "letter drawn", with ink and the advance."""
        import english
        import font
        exits = {0x80028968: "game", 0x80028AAC: "wait", 0x80028A00: "full", 0x80028A9C: "drawn", 0x80029508: "next"}
        end = []

        def stop(uc, address, size, _):
            if address & 0x1FFFFFFF | 0x80000000 in exits:
                end.append(exits[address & 0x1FFFFFFF | 0x80000000])
                uc.emu_stop()
        hook = self.pc.uc.hook_add(unicorn.UC_HOOK_CODE, stop, begin=0x80028900, end=0x80029600)
        self.addCleanup(self.pc.uc.hook_del, hook)
        for number in (0, 2):
            for c in (c for c in font.CHARS if c not in "[]\\"):
                self.pc.write(TEX, bytes(1024))
                obj = bytearray(0x34)
                raw = english.encode(c)
                struct.pack_into("<2I", obj, 4, TEX, BUF)
                struct.pack_into("<4h", obj, 0x16, 64, 32, 0, 14)
                struct.pack_into("<2h", obj, 0x1E, 0, 14)
                obj[0x29], obj[0x2A], obj[0x2B] = number, 16, 1
                self.pc.write(OBJ, bytes(obj))
                self.pc.write(BUF, raw + b"\0")
                for r, v in ((reg.UC_MIPS_REG_S0, OBJ), (reg.UC_MIPS_REG_A1, BUF), (reg.UC_MIPS_REG_SP, STACK)):
                    self.pc.uc.reg_write(r, v)
                end.clear()
                self.pc.uc.emu_start(self.labels["print_char"], STOP, count=100_000)
                self.assertEqual(end, ["drawn"], (c, number))
                after = self.pc.read(OBJ, 0x34)
                self.assertEqual(struct.unpack_from("<I", after, 8)[0], BUF + len(raw), (c, number))
                self.assertEqual(struct.unpack_from("<h", after, 0x1A)[0], english.width(c, number) + 1, (c, number))
                self.assertTrue(any(self.pc.read(TEX, 1024)), (c, number))


if __name__ == "__main__":
    unittest.main()
