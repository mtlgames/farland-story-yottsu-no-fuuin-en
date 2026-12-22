"""The debug tool's scene list covers the game's own tables, and the save editor changes only what it is told to."""
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import disc  # noqa: E402
import save  # noqa: E402


def scenes():
    rows = [ln.split("\t") for ln in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
            if ln and ln[0] != "#"]
    return [r[0] for r in rows], rows


class SceneListTest(unittest.TestCase):
    def test_rows(self):
        names, rows = scenes()
        self.assertEqual(len(names), len(set(names)))
        for r in rows:
            self.assertIn(len(r), (2, 3), r)
            self.assertEqual(r[1], "800E7FF0=01", r)

    @unittest.skipUnless(disc.track1(), "no dump in rom/")
    def test_every_stage_event_shop_and_class_is_listed(self):
        disc.extract()
        from exeasm import DATA, DELTA, word
        names = set(scenes()[0])
        want = {f"st{s:02d}" for s in range(25)} | {f"bat{c:02d}{x}" for c in range(58) for x in ("", "_max")}
        for ev in range(199):
            empty = struct.unpack_from("<H", DATA, word(0x80093C58 + 4 * ev) - DELTA)[0] == 0xFFFF
            if ev not in (187, 190) and not empty:  # the title loop itself, the turn dispatcher
                want.add(f"ev{ev:03d}")
        for s in range(25):
            count, row = word(0x80096980 + 8 * s), word(0x80096984 + 8 * s)
            for i in range(count):
                if DATA[row + 8 * i - DELTA] or DATA[row + 8 * i + 1 - DELTA]:  # a shop at 0,0 can't be entered
                    want.add(f"shop{s:02d}_{i}")
        self.assertEqual(want - names, set())
        self.assertEqual({n for n in names if re.match(r"(st|ev|bat|shop)\d", n)} - want, set())


    @unittest.skipUnless(disc.track1(), "no dump in rom/")
    def test_events_the_warp_calls_silent_have_no_text(self):
        """warp.lua lets only these events pass without a line on screen."""
        disc.extract()
        from formats import eve_parse
        import scripts_dis
        files = [name for _, _, _, name in disc.file_table()]
        vm, table, silent = scripts_dis.Vm(), scripts_dis.table(), set()
        starts = sorted(set(table)) + [0x8001F860]
        for ev in range(199):
            ops = [(op, args) for _, op, args, _ in
                   scripts_dis.walk(vm, table[ev], starts[starts.index(table[ev]) + 1])[0]]
            lines = sum(c[0] == 3 for op, args in ops if op == 0x24
                        for c in eve_parse((disc.TREE / files[args[0] + 1]).read_bytes()))
            if not lines or sum(op in (0x25, 0x2A) for op, _ in ops) < 2:  # the first 25 only gets the file ready
                silent.add(ev)
        listed = re.search(r'^local SILENT = "(.+)"', (ROOT / "tools/debug/warp.lua").read_text(encoding="utf-8"), re.M)
        self.assertEqual(silent, {ev for a, b in re.findall(r"(\d+)-(\d+)", listed.group(1))
                                  for ev in range(int(a), int(b) + 1)})


class SaveEditorTest(unittest.TestCase):
    def card(self):
        card = bytearray(0x20000)
        card[:2] = b"MC"
        card[128 * 2] = 0x51
        card[128 * 2 + 10:128 * 2 + 24] = save.NAMES[1]
        for i in (0, 3, 16):
            card[0x4000 + save.UNITS + 28 * i + 5] = i + 1
        return card

    def test_edit_touches_only_the_named_fields(self):
        before = self.card()
        after = save.edit(bytearray(before), {"gold": 65535, "bag3": 99, "party.hp": 999, "unit16.level": 7})
        self.assertEqual(save.slots(after), {1: 0x4000})
        base, units = 0x4000, 0x4000 + save.UNITS
        want = {base + 0x202, base + 0x203, base + save.BAG + 6, units + 28 * 16 + 14}
        want |= {units + 28 * i + 18 + k for i in (0, 3) for k in (0, 1)}
        self.assertEqual({i for i, (a, b) in enumerate(zip(before, after)) if a != b}, want)

    def test_layout_is_contiguous(self):
        # stage, turn, gold, 48 units, 400 occupancy, 804 map, bag, 100 conditions, 40, 1C0, 2 bytes, then the settings
        self.assertEqual(save.UNITS + 48 * 28 + 0x400 + 0x804, save.BAG)
        self.assertEqual(save.BAG + 40 + 0x100 + 0x40 + 0x1C0 + 2, save.HEAD["anim"][0])

    def test_unknown_field_and_card_are_refused(self):
        for bad in ("mana", "unit3.luck", "gold2"):
            with self.assertRaises(SystemExit):
                save.edit(self.card(), {bad: 1})
        with self.assertRaises(SystemExit):
            save.slots(bytes(0x20000))


if __name__ == "__main__":
    unittest.main()
