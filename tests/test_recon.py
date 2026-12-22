"""The facts in docs/re/ hold on the original disc (skipped on a clone without the disc; extracts it when needed)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402

EVE_TEXT, EVE_IMAGE = 3, 1


@unittest.skipUnless(disc.track1(), "no dump in rom/")
class ReconTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disc.extract()

    def test_eve_files_parse_and_rebuild(self):
        from formats import eve_build, eve_parse
        files = sorted((disc.TREE / "EVE").glob("*.EVE"))
        self.assertEqual(len(files), 177)
        texts, longest = 0, 0
        for p in files:
            b = p.read_bytes()
            chunks = eve_parse(b)
            self.assertEqual(eve_build(chunks), b, p.name)
            for kind, _, data, _ in chunks:
                if kind == EVE_TEXT:
                    body, _, rest = data.partition(b"\0")
                    self.assertFalse(rest.strip(b"\0"), p.name)
                    body.decode("cp932")
                    texts, longest = texts + 1, max(longest, len(body))
        self.assertEqual(texts, 1305)
        self.assertLess(longest, 256)       # the player copies a line into a 256-byte buffer

    def test_file_table_names_every_file_the_game_reads(self):
        rows, iso = disc.file_table(), disc.iso_files()
        self.assertEqual([hex(a) for a, _, _, name in rows if name is None], [])
        for _, _, size, name in rows:
            if name.endswith((".STR", ".XA")):       # raw sector size in the table, 2048 per sector in the ISO
                self.assertEqual(size // 2336, iso[name][1] // 2048, name)
            else:
                self.assertEqual(size, iso[name][1], name)
        unlisted = {n for n in iso if not n.startswith("DA/")} - {r[3] for r in rows}
        self.assertEqual(unlisted, {"SYSTEM.CNF", "SLPS_007.97", "EF/YUKIN.SPT", "SP/MEDUS2.DAT"})

    def test_exe_strings_have_references(self):
        from exe_strings import RODATA, strings
        jp = [r for r in strings() if any(ord(c) > 0x7F for c in r[2])]
        ro = [r for r in jp if RODATA[0] <= r[0] < RODATA[1]]
        self.assertEqual((len(ro), len(jp) - len(ro)), (463, 219))
        self.assertEqual([r[2] for r in ro if not r[3]], [])
        self.assertEqual({r[0] >> 8 for r in jp if not r[3]}, {0x80099C, 0x80099D, 0x80099E})   # unused name copy

    def test_scripts_decode_and_hold_the_staff_roll(self):
        from credits_pages import pages
        from scripts_dis import Vm, table, walk
        tab = table()
        ends = sorted(set(tab) - {0}) + [0x8001F860]
        vm = Vm()
        bad = [i for i, a in enumerate(tab) if a and not walk(vm, a, ends[ends.index(a) + 1])[1]]
        self.assertEqual((len(tab), bad), (199, []))
        self.assertEqual(len(pages(186)), 16)

    def test_docs_have_no_placeholders(self):
        for name in ("README", "files", "text", "scripts", "graphics", "names"):
            body = (ROOT / f"docs/re/{name}.md").read_text(encoding="utf-8")
            self.assertNotRegex(body, re.compile(r"\| <|TODO|TBD"), name)


if __name__ == "__main__":
    unittest.main()
