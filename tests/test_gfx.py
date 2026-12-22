"""The redrawn graphics (tools/gfx.py): each file still reads as the game reads it, and only the text areas changed."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402


@unittest.skipUnless(disc.track1(), "no dump in rom/")
class Gfx(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disc.extract()
        import gfx
        cls.g = gfx

    def pixels(self, raw, bits):
        images = self.g.sp3_images(raw)[2]
        self.assertEqual(len(images), 1)
        return self.g.Sheet(images[0][5], 256, bits)

    def changed(self, name, new, bits):
        a, b = self.pixels((self.g.TREE / name).read_bytes(), bits), self.pixels(new, bits)
        return {(x, y) for y in range(256) for x in range(256) if a.get(x, y) != b.get(x, y)}

    def test_menu_labels(self):
        cells = [(x, y, w, 16) for x, y, w, *_ in self.g.LABELS] + [(x, y, 24, 15) for x, y in self.g.MARKS]
        out = {p for p in self.changed("MAPCNS.SP3", self.g.menu_sheet(), 4)
               if not any(x <= p[0] < x + w and y <= p[1] < y + h for x, y, w, h in cells)}
        self.assertEqual(out, set())

    def test_menu_labels_fit(self):
        for x, y, w, text, *how in self.g.LABELS:
            self.assertLessEqual(self.g.ink(text, *how or ("big",))[1], w, text)

    def test_title_keeps_the_rest(self):
        raw = (self.g.TREE / "TITLE.SP3").read_bytes()
        table = struct.unpack_from("<I", raw)[0]
        count, _, _, at = struct.unpack_from("<HHII", raw, table + 12)
        allowed = set()
        for i in range(count):
            _, _, x, y, u, v, w, h = struct.unpack_from("<4H4B", raw, table + at + 12 * i)
            allowed |= {(u + a, v + b) for a in range(w) for b in range(h) if y + b > self.g.CLEAN and 80 <= x + a < 176}
        self.assertLessEqual(self.changed("TITLE.SP3", self.g.title(), 8), allowed)

    def test_staff_roll_script(self):
        """The roll's script keeps its length and every command but the cells, in their order."""
        import credits_pages as roll
        from exeasm import DATA, DELTA, word
        base, end = word(roll.SCRIPTS + 4 * 186), word(roll.SCRIPTS + 4 * 187)
        exe = bytearray(self.g.files(DATA)["SLPS_007.97"])
        diff = [i for i, (a, b) in enumerate(zip(DATA, exe)) if a != b]
        self.assertEqual(len(DATA), len(exe))
        self.assertGreaterEqual(diff[0], base - DELTA)
        self.assertLess(diff[-1], end - DELTA)
        _, _, at, words, done = self.g.staff_roll()
        old = struct.unpack_from(f"<{len(words)}H", DATA, at - DELTA)

        def rest(w):
            out, i, cells = [], 0, 0
            while i < len(w):
                if w[i] == roll.SET:
                    i, cells = i + 4, cells + 1
                else:
                    out.append(w[i])
                    i += 1
            return out, cells
        self.assertEqual(rest(list(old)), rest(words))
        self.assertEqual(len(done), 16)

    def test_staff_roll_has_no_japanese(self):
        self.assertTrue((ROOT / "gfx/staff.txt").read_text(encoding="utf-8").isascii())


if __name__ == "__main__":
    unittest.main()
