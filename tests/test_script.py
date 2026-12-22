"""script/ holds all of the game's text: it goes back into the files byte for byte, and no text on the disc is missing."""
import re
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
from textcodec import decode, encode  # noqa: E402

MEDIA = (".STR", ".XA", ".DA")
# Two-byte kana in a row, and whole NUL-terminated words of two-byte characters (兵士 has no kana)
KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){2,}")
KANA_LONG = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x40-\x42\x45\x5b]){4,}")
WORD = re.compile(rb"(?<=[\0\x80])(?:[\x88-\x9f][\x40-\x7e\x80-\xfc]){2,}\0")


def kana_runs(path):
    """Text-like runs in one file of the disc, raw and in each of its compressed blocks."""
    from formats import eve_parse, lz_blocks, lz_dec
    data, name = path.read_bytes(), path.relative_to(disc.TREE).as_posix()
    parts = [d for kind, _, d, _ in eve_parse(data) if kind != 3] if path.suffix == ".EVE" else [data]
    parts += [lz_dec(b, o)[0] for b, o in lz_blocks(name, data)]
    found = [m[0].decode("cp932", "replace") for p in parts for m in KANA_LONG.finditer(p)]
    return name, [s for s in found if len(set(s)) > 2]


class CodecTest(unittest.TestCase):
    def test_codes(self):
        for raw, text in ((b"/k60//cA", "[k60][c]A"), (b"/l12,3//f0/\n", "[l12,3][f0]\n"), (b"and//or", "and/or"),
                          (b"/l0,", "[/]l0,"), (b"/", "[/]"), (b"\xf9 [", "[xF9] [x5B]"), (b"\xba\xde", "ｺﾞ"),
                          (b"\x81\x5c\x87\x9b\x82", "―[x879B][x82]")):
            self.assertEqual((decode(raw), encode(text)), (text, raw))

    def test_bad_text_is_refused(self):
        for text in ("[k]", "[pause]", "[x5b]", "a]", "tab\t", "back\\slash", "\u00e9"):
            with self.assertRaises(ValueError, msg=text):
                encode(text)


@unittest.skipUnless(disc.track1(), "no dump in rom/")
class ScriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disc.extract()
        import script
        cls.s = script
        cls.new = script.extracted()
        cls.exe = [(int(e["id"], 16), e) for n, rows in cls.new.items() if n.startswith("exe/") for e in rows]

    def test_script_is_what_the_disc_holds(self):
        have = self.s.load()
        self.assertEqual(sorted(have), sorted(self.new))
        for name, rows in self.new.items():
            got = [{k: v for k, v in e.items() if k in self.s.GENERATED} for e in have[name]]
            self.assertEqual(got, rows, name)
        ids = [e["id"] for rows in have.values() for e in rows]
        self.assertEqual((len(ids), len(set(ids))), (2046, 2046))

    def test_japanese_rebuilds_every_file(self):
        files = self.s.original_files(self.s.load())
        self.assertEqual(len(files), 133 + 46 + 1)       # events, 23 fighters' overlays (left and right), the EXE
        for name, data in files.items():
            self.assertEqual(data, self.s.original(name), name)

    def test_every_string_survives_the_codec(self):
        """Not through the script: straight from the bytes, so a string cut short would show."""
        raws = [raw for lo, hi, *_ in self.s.GROUPS for _, raw in self.s.ranges(lo, hi)]
        raws += [raw for n in self.s.overlay_names() for _, raw, _ in self.s.overlay_strings(n)]
        raws += [raw for p in (disc.TREE / "EVE").glob("*.EVE") for _, _, raw in self.s.eve_lines(p.stem)]
        self.assertEqual(len(raws), 699 + 122 + 1305)
        self.assertEqual([r for r in raws if encode(decode(r)) != r], [])

    def test_a_longer_line_goes_in(self):
        from formats import eve_parse
        rows = self.s.load()["eve/ST01A.json"]
        rows[0]["en"], rows[-1]["en"] = "A line " * 30, "x"
        path = "EVE/ST01A.EVE"
        new = eve_parse(self.s.game_files({"eve/ST01A.json": rows})[path])
        old = eve_parse(self.s.original(path))
        texts = [d for kind, _, d, _ in new if kind == 3]
        lines = texts[0][:-1].split(b"\n")              # the build breaks dialogue into lines of the box
        self.assertEqual((b"\x1c".join(lines), texts[-1]), (b"A\x1cline\x1c" * 30, b"x\0"))
        self.assertGreater(len(lines), 5)
        self.assertEqual([c[:3] for c in new if c[0] != 3], [c[:3] for c in old if c[0] != 3])
        rows[0]["en"] = "x" * 768
        with self.assertRaises(ValueError):
            self.s.game_files({"eve/ST01A.json": rows})

    def test_exe_has_no_other_text(self):
        """Every kana pair and every kanji word of the EXE lies in a script entry or in the unused copy of the names."""
        known = bytearray(len(self.s.DATA))
        for a, e in self.exe:
            o = a - self.s.DELTA
            known[o:o + len(encode(e["jp"]))] = b"\1" * len(encode(e["jp"]))
        lo, hi = (a - self.s.DELTA for a in self.s.UNUSED_NAMES)
        known[lo:hi] = b"\1" * (hi - lo)
        lost = [m for m in KANA.finditer(self.s.DATA) if not known[m.start()]]
        # data the game reads; code, the font and the scenario scripts look like words by chance
        lost += [m for m in WORD.finditer(self.s.DATA, 0x80093B00 - self.s.DELTA) if not known[m.start()]]
        self.assertEqual([(hex(m.start() + self.s.DELTA), m[0].decode("cp932", "replace")) for m in lost], [])

    def test_exe_strings_can_be_moved(self):
        """Each string has a reference, the references inside a string are its numbers', and nothing uses the copy."""
        from exe_strings import refs
        where = refs()
        self.assertEqual([e["id"] for _, e in self.exe if not e["refs"]], [])
        for a, e in self.exe:
            inner = {v - a for v in where if a < v < a + len(encode(e["jp"])) and
                     any(r[0] == "C" for r in where[v])}
            self.assertLessEqual(inner, {o for o, _ in e.get("numbers", [])}, e["id"])
        self.assertEqual([v for v in where if self.s.UNUSED_NAMES[0] <= v < self.s.UNUSED_NAMES[1]], [])

    def test_every_number_write_is_known(self):
        from exeasm import CALLS
        table = self.s.NUMBERS
        sites = [c for rows in table.values() for _, _, calls in rows for c in calls.split()] + self.s.APPENDED
        self.assertEqual(sorted(sites), sorted(f"{a:08x}" for a in CALLS[0x80040220]))
        strings = dict(self.exe)
        for a, rows in table.items():
            raw = encode(strings[a]["jp"])
            for o, n, calls in rows:
                want = rb"0+" if calls else rb"[0-9]|\x4f"
                self.assertRegex(raw[o:o + n], rb"^(?:" + want + rb")$", f"{a:08x}+{o}")

    def test_overlays_have_no_other_text(self):
        for name in self.s.overlay_names():
            data = self.s.original(f"BIN/{name}.BIN")
            spans = [(o, o + len(raw)) for o, raw, _ in self.s.overlay_strings(name)]
            lost = [m[0].decode("cp932") for m in KANA_LONG.finditer(data)
                    if not any(lo <= m.start() < hi for lo, hi in spans)]
            self.assertEqual(lost, [], name)

    def test_other_files_have_no_text(self):
        files = [p for p in disc.TREE.rglob("*") if p.is_file() and p.suffix not in MEDIA and p.parent.name != "BIN"
                 and p.name != self.s.EXE]
        with ProcessPoolExecutor(4) as pool:
            found = [(n, s) for n, s in pool.map(kana_runs, files, chunksize=8) if s]
        self.assertGreater(len(files), 400)
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
