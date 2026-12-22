"""The movies' subtitles and title card: the engine's routines run on their own (Unicorn), frame by frame."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tests")]
from test_engine import Console, HAVE_ROM, STACK, STOP, reg, unicorn  # noqa: E402

PLAYER, STRIP, RECT, LOC = 0x80120000, 0x80190000, 0x801A0000, 0x801A0100       # memory for the test
RETURN = struct.pack("<II", 0x03E00008, 0)
V_LOAD, V_NOW, V_ON = 4, 8, 0x18
ROW = 48                                # bytes of a strip's row
BITMAPS = 0x65A70                       # MOVIE_BLOCK of asm/engine.asm


@unittest.skipUnless(HAVE_ROM and unicorn, "needs the original disc and pip install unicorn")
class Movies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import engine
        import script
        import subtitles
        cls.subs = subtitles
        exe, _, _ = script.place_all(script.load())
        cls.pc = Console(exe)
        cls.labels = engine.assemble()[1]
        cls.var = cls.labels["movie_vars"]
        cls.pc.uc.mem_map(0x1F800000, 0x1000)                   # the console's scratch memory, for the unpacker
        cls.pc.write(0x800B5120, struct.pack("<I", PLAYER))
        for library in (0x8007D9C0, 0x8007B1CC):                # DecDCTin and LoadImage: not here
            cls.pc.write(library, RETURN)

    def start(self, movie):
        self.pc.write(LOC, struct.pack("<I", self.subs.place(movie)))
        uc = self.pc.uc
        uc.reg_write(reg.UC_MIPS_REG_A0, LOC)
        uc.reg_write(reg.UC_MIPS_REG_SP, STACK)
        uc.reg_write(reg.UC_MIPS_REG_RA, STOP)
        uc.emu_start(0x80065848, 0x80065850, count=10_000)

    def frame(self, n):
        """Frame n was read and is shown; are there letters on it? (Long pauses hold an empty subtitle.)"""
        self.pc.write(self.var + V_LOAD, struct.pack("<I", n))
        self.pc.call(self.labels["movie_frame"], 0, 0)
        return any(self.pc.read(self.var + V_ON, 4)) and any(self.pc.read(PLAYER + BITMAPS, 2048))

    def strip(self, number, pixels):
        self.pc.write(STRIP, pixels)
        self.pc.write(RECT, struct.pack("<4H", number * 24, 0, 24, 240))
        self.pc.call(self.labels["movie_column"], RECT, STRIP)
        return self.pc.read(STRIP, len(pixels))

    def test_every_subtitle_stands_for_its_time(self):
        for movie, rows in self.subs.entries().items():
            self.start(movie)
            on = {f for e in rows for f in range(self.subs.frame(e["start"]), self.subs.frame(e["end"]))}
            for f in range(1, max(on) + 40):
                self.assertEqual(self.frame(f), f in on, f"{movie} frame {f}")

    def test_other_films_have_none(self):
        self.pc.write(LOC, struct.pack("<I", 0x123456))
        uc = self.pc.uc
        uc.reg_write(reg.UC_MIPS_REG_A0, LOC)
        uc.reg_write(reg.UC_MIPS_REG_SP, STACK)
        uc.emu_start(0x80065848, 0x80065850, count=10_000)
        self.assertEqual({self.frame(f) for f in range(1, 700)}, {False})

    def test_letters_go_into_the_lower_rows_only(self):
        grey = b"\x40" * (240 * ROW)
        self.start("SINE02")
        e = self.subs.entries()["SINE02"][0]
        first = self.subs.frame(e["start"])
        for f in range(1, first):
            self.frame(f)
        self.assertEqual({self.strip(n, grey) for n in range(16)}, {grey})
        self.frame(first)
        after = [self.strip(n, grey) for n in range(16)]
        rows = {o // ROW for s in after for o in range(len(s)) if s[o] != 0x40}
        self.assertGreaterEqual(min(rows), 196)
        self.assertLess(max(rows), 228)
        self.assertEqual({b for s in after for b in s}, {0x00, 0x40, 0xF0})             # outline, picture, letters

    def test_title_card(self):
        """Ball alone, kana fading in, English title: each pixel of the card is what tools/subtitles.py says."""
        from formats import lz_dec
        c = self.subs.CARD
        card = lz_dec(self.subs.card())
        card = card[0] if isinstance(card, tuple) else card
        colours, codes = card[:192], card[192:192 + c["W"] * c["H"]]
        self.assertEqual(len(codes), c["W"] * c["H"])
        ball, kana = bytes((10, 90, 30)) * (240 * 16), bytes((250, 250, 250)) * (240 * 16)
        self.start("SINE01")
        for f in range(1, c["FIRST"]):
            self.frame(f)
        for f in (c["FIRST"], c["CLEAN"]):
            self.frame(f)
            for n in range(16):
                self.assertEqual(self.strip(n, ball), ball, (f, n))                     # nothing to hide yet
        for f, title in ((c["FADE"] - 1, False), (c["LAST"], True)):
            self.frame(f)
            for n in range(16):
                got = self.strip(n, kana)
                for y in range(0, 240):
                    for x in range(16):
                        px, py = n * 16 + x - c["X"], y - c["Y"]
                        code = codes[py * c["W"] + px] if 0 <= px < c["W"] and 0 <= py < c["H"] else 0
                        o = y * ROW + 3 * x
                        want = kana[:3] if not code else colours[3 * (code - 2):][:3] if title and code > 1 else ball[:3]
                        near = all(abs(a - b) <= 1 for a, b in zip(got[o:o + 3], want))
                        self.assertTrue(near, (f, n, x, y, code, got[o:o + 3], want))
        self.frame(c["LAST"] + 1)
        self.assertEqual(self.strip(6, kana), kana)


@unittest.skipUnless(HAVE_ROM, "needs the original disc")
class LoadDelay(unittest.TestCase):
    def test_no_register_is_used_right_behind_its_load(self):
        """The console's CPU still has the old value there; emulators may not."""
        import engine
        from exeasm import DELTA
        exe, labels = engine.assemble()
        lo, hi = engine.ENGINE, labels["movie_vars"]

        def word(a):
            return struct.unpack_from("<I", exe, a - DELTA)[0]

        def jump(a):
            """(is it one, where to or None, does it also fall through)"""
            w, op = word(a), word(a) >> 26
            if op in (2, 3):
                return True, a & 0xF0000000 | (w & 0x3FFFFFF) << 2, False
            if op == 0 and w & 0x3F in (8, 9):
                return True, None, False
            if op in (1, 4, 5, 6, 7):
                off = (w & 0xFFFF) - 0x10000 if w & 0x8000 else w & 0xFFFF
                return True, a + 4 + off * 4, not (op == 4 and not w >> 16 & 0x3FF)
            return False, None, True

        def reads(a):
            w = word(a)
            op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
            if op in (2, 3, 15):
                return set()
            if op == 0:
                return {rt} if w & 0x3F in (0, 2, 3) else {rs, rt}
            return {rs, rt} if op in (4, 5) or op >= 40 else {rs}

        loads = 0
        for a in range(lo, hi, 4):
            op, rt = word(a) >> 26, word(a) >> 16 & 31
            if not 32 <= op <= 37 or not rt:
                continue
            loads += 1
            slot, target, falls = jump(a - 4)
            follow = [a + 4] if falls or not slot else []
            if slot and target and 0x80010000 <= target < 0x800F1000:
                follow.append(target)
            for b in follow:
                self.assertNotIn(rt, reads(b), f"load at {a:08X}, used at {b:08X}")
        self.assertGreater(loads, 150)


if __name__ == "__main__":
    unittest.main()
