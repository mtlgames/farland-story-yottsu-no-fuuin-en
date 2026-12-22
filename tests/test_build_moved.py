"""A disc with grown files is sound: files move, the game's file table follows, nothing else changes (skipped without
the disc)."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402


@unittest.skipUnless(disc.track1(), "no dump in rom/")
class RelocationTest(unittest.TestCase):
    def test_every_loaded_file_can_grow(self):
        """The same edits as `python tools/build.py --moved`."""
        import build
        changes = build.grown()
        image = build.build(changes, "moved_test")
        self.addCleanup(image.with_suffix(".cue").unlink)
        self.addCleanup(image.unlink)
        old, new = disc.iso_files(), disc.iso_files(image)
        self.assertEqual(set(old), set(new))
        end = max(lba + build.sectors(n, disc.stored_size(n)) for n, (lba, _) in old.items() if not n.startswith("DA/"))
        with open(image, "rb") as f:
            def read(name, size):
                f.seek(new[name][0] * disc.SECTOR)
                raw = f.read(build.sectors(name, size) * disc.SECTOR)
                return b"".join(raw[i + 24:i + 2072] for i in range(0, len(raw), disc.SECTOR))[:size]

            for name, (lba, size) in old.items():
                if name in changes:
                    self.assertGreaterEqual(new[name][0], end, name)
                    self.assertEqual(read(name, len(changes[name])), changes[name], name)
                    f.seek(lba * disc.SECTOR)       # the old place still holds valid sectors
                    self.assertEqual(f.read(12), b"\0" + b"\xff" * 10 + b"\0", name)
                elif not name.startswith("DA/"):
                    self.assertEqual(new[name], (lba, size), name)
                    if name != build.EXE and not name.endswith(build.XA):
                        self.assertEqual(read(name, size), (disc.TREE / name).read_bytes(), name)
            exe = read(build.EXE, disc.stored_size(build.EXE))
        orig = (disc.TREE / build.EXE).read_bytes()
        lo, hi = disc.TABLE - build.EXE_BASE, disc.TABLE_END - build.EXE_BASE
        self.assertEqual((exe[:lo], exe[hi:]), (orig[:lo], orig[hi:]))
        place = {lba: name for name, (lba, _) in old.items()}
        for o in range(lo, hi, 8):
            was, now = struct.unpack_from("<II", orig, o), struct.unpack_from("<II", exe, o)
            name = place.get(was[0])
            self.assertEqual(now, (new[name][0], len(changes[name])) if name in changes else was, hex(o))

    def test_a_smaller_file_stays_in_place(self):
        import build
        name = "UNI_STAR.UNT"
        data = (disc.TREE / name).read_bytes()
        self.assertEqual(build.plan({name: data[:100]}), {name: (disc.iso_files()[name][0], False)})


if __name__ == "__main__":
    unittest.main()
