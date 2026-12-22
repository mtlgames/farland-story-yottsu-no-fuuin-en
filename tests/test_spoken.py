"""Lines the game only speaks (script/voice.json) get a text, and pages stay long enough to be read."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tests")]
from test_engine import Console, HAVE_ROM, STACK, STOP, reg, unicorn  # noqa: E402

CONTEXT, VARS, STATE, TEXT, OP = 0x800D5BFC, 0x80130000, 0x80097A0E, 0x80130008, 0x80140000


@unittest.skipUnless(HAVE_ROM, "needs the original disc")
class Lines(unittest.TestCase):
    def test_every_line_is_shown_once_and_in_order(self):
        import limits
        import spoken
        from formats import eve_build, eve_parse
        for name, known in spoken.lines().items():
            chunks = eve_parse((spoken.TREE / f"EVE/{name}.EVE").read_bytes())
            new, shown = spoken.add(name, chunks)
            self.assertEqual([e["voice"] for group, *_ in shown for e in group], sorted(known), name)
            for group, _, _, text in shown:
                self.assertTrue(all(e["en"] in text for e in group), text)
            self.assertEqual(limits.event_problems(name, eve_build(new)), [])
            self.assertEqual(sum(bool(s & spoken.CHAIN) for k, s, _, _ in new if k == spoken.VOICE), len(shown), name)

    def test_they_fit(self):
        import spoken
        self.assertEqual(spoken.problems(), [])


@unittest.skipUnless(HAVE_ROM and unicorn, "needs the original disc and pip install unicorn")
class Routines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import engine
        exe, cls.labels = engine.assemble()
        cls.pc = Console(exe)
        cls.pc.write(CONTEXT, struct.pack("<I", VARS))

    def put(self, at, form, *values):
        self.pc.write(at, struct.pack("<" + form, *values))

    def test_a_marked_chunk_follows_at_once(self):
        def state(sub, before, played):
            self.pc.write(VARS, bytes(0x200))
            self.put(VARS + 2, "H", sub)
            self.put(VARS + 0x58, "h", before)
            self.put(VARS + 0x15A, "B", played)
            uc = self.pc.uc
            uc.reg_write(reg.UC_MIPS_REG_S0, STATE)
            uc.reg_write(reg.UC_MIPS_REG_A1, 1)
            uc.emu_start(0x8004EC14, 0x8004ECC4, count=100)
            self.assertEqual(struct.unpack("<H", self.pc.read(VARS + 2, 2))[0], sub & 0x3FFF)
            return self.pc.read(STATE, 1)[0]

        self.assertEqual([state(0, 3, 1), state(0, 1, 1), state(0, 1, 0)], [5, 4, 6])   # as in the original
        self.assertEqual([state(0x4001, 3, 1), state(0x4001, 3, 0)], [4, 6])

    def test_time_to_read(self):
        read = self.labels["was_read"]
        for letters in (0, 1, 40, 150):
            self.put(self.labels["line_letters"], "H", letters)
            need = letters * 3 // 2 + 20
            for time, want in ((0, 0), (need - 1, 0), (need, 1), (60000, 1)):
                self.put(self.labels["line_time"], "H", time)
                self.assertEqual(self.pc.call(read), want, (letters, time))

    def test_only_the_dialogue_waits_and_circle_ends_it(self):
        page = self.labels["page_read"]
        self.put(self.labels["line_time"], "HH", 0, 100)
        self.put(0x800D8E7E, "H", 0)
        self.assertEqual(self.pc.call(page, s0=TEXT), 0)
        self.assertEqual(self.pc.call(page, s0=TEXT + 0x100), 1)
        self.put(0x800D8E7E, "H", 0x20)
        self.assertEqual(self.pc.call(page, s0=TEXT), 1)

    def test_a_line_outlasts_its_voice(self):
        def busy(speaking=0, window=1, done=5, count=9, comes=3, typed=0x20, time=0):
            self.pc.write(VARS, bytes(0x200))
            self.put(VARS, "h", comes)
            self.put(VARS + 0x18, "H", window)
            self.put(VARS + 0x36, "B", typed)
            self.put(VARS + 0x48, "I", count)
            self.put(VARS + 0x4C, "h", done)
            self.put(self.labels["line_time"], "HH", time, 100)
            self.pc.write(0x8004E740, struct.pack("<II", 0x03E00008, 0x24020000 | speaking))
            self.pc.uc.ctl_remove_cache(0x4E740, 0x4E748)       # it keeps the code it has run
            self.pc.uc.ctl_flush_tb()
            return self.pc.call(self.labels["line_busy"])

        self.assertEqual(busy(speaking=1), 1)
        self.assertEqual((busy(), busy(time=169), busy(time=170)), (1, 1, 0))
        self.assertEqual(busy(comes=0), 0)                      # more speech for the same line
        self.assertEqual(busy(comes=0, done=9), 1)              # no: that was the last chunk
        self.assertEqual(busy(window=0), 0)

    def test_next_line_waits_for_the_last(self):
        """Op 25 without an op 2B in front: 1 = the next stop starts, 0 = the op comes again."""
        def goes(speaking=0, window=1, comes=1, typed=0x20, time=0, passed=0, held=0, circle=0):
            self.pc.write(VARS, bytes(0x200))
            self.put(0x800D8E7E, "H", circle)
            self.put(VARS, "h", comes)
            self.put(VARS + 0x18, "H", window)
            self.put(VARS + 0x36, "B", typed)
            self.put(self.labels["line_time"], "HHHH", time, 100, passed, held)
            for a, v in ((0x8004E740, speaking), (0x8004E780, 1), (0x8002E5E0, 0)):
                self.pc.write(a, struct.pack("<II", 0x03E00008, 0x24020000 | v))
                self.pc.uc.ctl_remove_cache(a & 0x1FFFFF, (a & 0x1FFFFF) + 8)
            self.pc.uc.ctl_flush_tb()
            out = self.pc.call(self.labels["next_stop"], s0=OP)
            # held: not 0, or op 06 would count the op as done and the line's voice would be lost
            self.assertEqual(self.pc.read(OP + 8, 2), b"\0\0" if out else b"\2\0")
            if out:                                            # the next line starts from nothing
                self.assertEqual(self.pc.read(self.labels["line_passed"], 4), bytes(4))
            return out

        self.assertEqual((goes(), goes(time=169), goes(time=170)), (0, 0, 1))
        self.assertEqual((goes(speaking=1), goes(speaking=1, time=170), goes(typed=0, time=170)), (0, 1, 0))
        self.assertEqual((goes(circle=0x20), goes(typed=0, circle=0x20)), (1, 0))
        self.assertEqual((goes(comes=0), goes(window=0), goes(passed=1), goes(typed=0, held=600)), (1, 1, 1, 1))


if __name__ == "__main__":
    unittest.main()
