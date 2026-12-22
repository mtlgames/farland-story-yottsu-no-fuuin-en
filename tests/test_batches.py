"""The part of tools/batches.py fitted to this game, and the hand-made files it reads (script/voice.json, movies.json)."""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402
import disc  # noqa: E402

VOICE = json.loads((ROOT / "script/voice.json").read_text(encoding="utf-8"))
MOVIES = json.loads((ROOT / "script/movies.json").read_text(encoding="utf-8"))


class Adapter(unittest.TestCase):
    def test_timing(self):
        ok = [("あ[k50]い", "A [k50]b"), ("あ[k50][c]い[w4]", "A[k50][c]b[w4]"), ("あ[k50]い", "A [k50]b[k40][c]c"), ("あ", "A")]
        bad = [("あ[k50]い", "A b"), ("あ[k50]い[k30]", "A [k30]b[k50]"), ("あ", "A[c]b"), ("あ", "A [k40]b")]
        for jp, en in ok:
            self.assertEqual(batches.timing(jp, en), [], (jp, en))
        for jp, en in bad:
            self.assertTrue(batches.timing(jp, en), (jp, en))
        for en, fine in (("A[k200] b[k255][c]c", True), ("A[k256] b", False), ("A[c]b", False), ("A", True)):
            self.assertEqual(not batches.voice_timing(en), fine, en)

    def test_honorific_after_a_name(self):
        terms = [(["アーク"], ["Arc"], [])]
        entry = {"id": "x", "box": "event_lower", "jp": "「アークさん」"}
        self.assertEqual(batches.problems(entry, "Arc-san.", terms), [])
        self.assertEqual(len(batches.problems(entry, "Arc.", terms)), 1)

    def test_brackets_alone_need_english(self):
        self.assertTrue(batches.needs_english({"jp": "「！！」"}))
        self.assertFalse(batches.needs_english({"jp": "[k20]"}))

    def test_subtitles_have_two_lines(self):
        entry = {"id": "x", "box": "movie"}
        self.assertEqual(batches.width_problems(entry, "It ends here."), [])
        self.assertTrue(batches.width_problems(entry, "It ends here. " * 12))

    def test_spoken_lines_stand_in_their_event(self):
        order = [e["id"] for _, entries in batches.story(batches.SYNOPSIS) for e in entries]
        self.assertEqual(max(Counter(order).values()), 1)
        at = order.index("ST19C_v01")
        self.assertEqual(order[at:at + 5], ["ST19C_v01", "ST19C_01", "ST19C_v03", "ST19C_02", "ST19C_v05"])
        self.assertLessEqual({e["id"] for e in VOICE + MOVIES}, set(order))


class HandMade(unittest.TestCase):
    def test_voice_ids(self):
        self.assertEqual(max(Counter(e["id"] for e in VOICE).values()), 1)
        for e in VOICE:
            self.assertEqual(e["id"], f"{e['file']}_v{e['voice']:02d}")

    @unittest.skipUnless(disc.track1(), "no dump in rom/")
    def test_voices_are_on_the_disc(self):
        """Each is a voice of its event file, stands after that many texts, and has no text of its own."""
        import voices
        disc.extract()
        for name in sorted({e["file"] for e in VOICE}):
            there = {n: (texts, own) for n, texts, own, _ in voices.voices(name)}
            for e in VOICE:
                if e["file"] == name:
                    self.assertEqual(there.get(e["voice"]), (e["after"], False), e["id"])

    def test_subtitles_follow_each_other(self):
        for a, b in zip(MOVIES, MOVIES[1:]):
            self.assertLess(a["start"], a["end"], a["id"])
            if a["id"][:6] == b["id"][:6]:
                self.assertLessEqual(a["end"], b["start"], b["id"])


if __name__ == "__main__":
    unittest.main()
