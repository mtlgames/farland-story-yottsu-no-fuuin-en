"""tools/limits.py finds what the build must not do (that the real disc passes is tools/inserted.py's part)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402


@unittest.skipUnless((disc.TREE / "SLPS_007.97").is_file(), "the original disc is not unpacked")
class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build
        import gfx
        import script
        cls.rows = script.load()
        files = script.game_files(cls.rows)
        cls.exe = gfx.files(files[build.EXE])[build.EXE]
        cls.overlay = next((Path(n).stem, d) for n, d in files.items() if n.startswith("BIN/"))

    def exe_with(self, a, value):
        import limits
        exe = bytearray(self.exe)
        exe[a - limits.DELTA] ^= value
        return limits.exe_problems(bytes(exe), set(), self.rows)

    def test_program(self):
        self.assertEqual(self.exe_with(0x80030000, 0), [])
        for a in (0x80030000, 0x8002EA18, 0x80093C58, 0x800B3A78):          # code, behind a hook, a table, the last word
            self.assertEqual(len(self.exe_with(a, 1)), 1, hex(a))
        self.assertEqual(len(self.exe_with(0x800C0000, 1)), 1)              # the game's variables
        self.assertEqual(len(self.exe_with(0x800E9000, 1)), 1)              # where the battle overlays load

    def test_overlay(self):
        import limits
        name, data = self.overlay
        self.assertEqual(limits.overlay_problems(name, data, self.rows), [])
        self.assertEqual(len(limits.overlay_problems(name, bytes([data[0] ^ 1]) + data[1:], self.rows)), 1)
        self.assertEqual(len(limits.overlay_problems(name, data + b"\0", self.rows)), 1)

    def test_event_file(self):
        import limits
        from formats import eve_build, eve_parse
        chunks = eve_parse(limits.original("EVE/ST01A.EVE"))
        voice = next(i for i, c in enumerate(chunks) if c[0] == 0)
        text = next(i for i, c in enumerate(chunks) if c[0] == 3)
        kind, sub, data, pad = chunks[voice]
        other = {"same": chunks, "new text": [*chunks[:text], (3, chunks[text][1], b"x\0", b""), *chunks[text + 1:]]}
        for what, new in other.items():
            self.assertEqual(limits.event_problems("ST01A", eve_build(new)), [], what)
        bad = {"lost": chunks[:-1], "voice changed": [*chunks[:voice], (kind, sub, data[:-1] + b"\1", pad), *chunks[voice + 1:]],
               "text added": [*chunks[:voice], (3, 0, b"x\0", b""), *chunks[voice:]],
               "flag without a text": [*chunks[:voice], (kind, sub | 0x4000, data, pad), *chunks[voice + 1:]]}
        for what, new in bad.items():
            self.assertTrue(limits.event_problems("ST01A", eve_build(new)), what)

    def test_sectors(self):
        import io
        import limits
        old = bytes(limits.SECTOR * 1100)
        new = bytearray(old)
        new[limits.SECTOR * 700 + 5] = 1
        self.assertEqual(limits.sectors_differ(io.BytesIO(old), io.BytesIO(bytes(new)), 1100), [700])


if __name__ == "__main__":
    unittest.main()
