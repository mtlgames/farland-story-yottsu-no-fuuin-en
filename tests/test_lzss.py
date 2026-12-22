"""Every LZSS block on the disc unpacks and packs back to the same bytes (skipped without the disc)."""
import os
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
from formats import lz_blocks, lz_dec  # noqa: E402
from lzss import lz_enc  # noqa: E402


def packed_blocks(name):
    """[the packed bytes of each block in the file]"""
    return [bytes(b[o:lz_dec(b, o)[1]]) for b, o in lz_blocks(name, (disc.TREE / name).read_bytes())]


def repacks(packed):
    return lz_enc(lz_dec(packed)[0], packed[3]) == packed


class LzssTest(unittest.TestCase):
    def test_edge_sizes(self):
        for data in (b"a", b"ab" * 9, bytes(5000), bytes(range(256)) * 9, b"abcabcabd" * 200 + b"x"):
            self.assertEqual(lz_dec(lz_enc(data))[0], data)

    @unittest.skipUnless(disc.track1(), "no dump in rom/")
    def test_every_block_repacks_identical(self):
        disc.extract()
        names = [p.relative_to(disc.TREE).as_posix() for p in sorted(disc.TREE.rglob("*"))
                 if p.suffix in (".EVE", ".IMG", ".SP3", ".SPT", ".DAT")]
        with ProcessPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as pool:
            blocks = [b for found in pool.map(packed_blocks, names, chunksize=4) for b in found]
            self.assertEqual(len(blocks), 3827)
            distinct = sorted(set(blocks), key=len, reverse=True)
            self.assertEqual(sum(not ok for ok in pool.map(repacks, distinct, chunksize=4)), 0)


if __name__ == "__main__":
    unittest.main()
