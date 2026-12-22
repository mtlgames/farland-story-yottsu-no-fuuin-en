"""tools/build.py without edits gives the original disc, byte for byte (skipped without the disc)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402


@unittest.skipUnless(disc.track1(), "no dump in rom/")
class IdentityTest(unittest.TestCase):
    def test_no_edits_gives_the_original_disc(self):
        import build
        image = build.build({}, "identity_test")
        self.addCleanup(image.with_suffix(".cue").unlink)
        self.addCleanup(image.unlink)
        self.assertEqual(build.differs_from_original(image), [])
        with open(image, "r+b") as f:       # and the comparison does see one wrong byte
            f.seek(disc.SECTOR * 200000 + 1000)
            b = f.read(1)[0]
            f.seek(-1, 1)
            f.write(bytes([b ^ 1]))
        self.assertEqual(len(build.differs_from_original(image)), 1)


if __name__ == "__main__":
    unittest.main()
