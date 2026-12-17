import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import shotlist_checker as sc

GOOD = {"id": "s1", "duration": 4, "start": "a", "action": "b", "end": "c",
        "camera": "pan left", "continuity": "opening"}


class TestChecker(unittest.TestCase):
    def levels(self, issues):
        return [(i.level, i.message) for i in issues]

    def test_good_shot_passes_clean(self):
        self.assertEqual(sc.check_shotlist({"shots": [GOOD]}), [])

    def test_missing_action_chain_is_error(self):
        shot = dict(GOOD); del shot["end"]
        issues = sc.check_shotlist({"shots": [shot]})
        self.assertTrue(any(i.level == "error" and "'end'" in i.message for i in issues))

    def test_duration_rules(self):
        for dur, needle in [(10, "> 8s"), (6, "> 5s"), (2, "< 3s")]:
            issues = sc.check_shotlist({"shots": [dict(GOOD, duration=dur)]})
            self.assertTrue(any(needle in i.message for i in issues), dur)
        issues = sc.check_shotlist({"shots": [dict(GOOD, duration=0)]})
        self.assertTrue(any(i.level == "error" for i in issues))

    def test_weak_motion_phrases_english_and_chinese(self):
        for phrase in ["subtle motion", "静态纸片感"]:
            issues = sc.check_shotlist({"shots": [dict(GOOD, action=phrase)]})
            self.assertTrue(any("weak-motion" in i.message for i in issues), phrase)

    def test_continuity_required_from_second_shot(self):
        s2 = dict(GOOD, id="s2"); del s2["continuity"]
        issues = sc.check_shotlist({"shots": [GOOD, s2]})
        self.assertTrue(any("continuity" in i.message for i in issues))
        s1 = dict(GOOD); del s1["continuity"]
        self.assertEqual(sc.check_shotlist({"shots": [s1]}), [])

    def test_empty_and_duplicate_ids(self):
        self.assertEqual(sc.check_shotlist({"shots": []})[0].level, "error")
        issues = sc.check_shotlist({"shots": [GOOD, GOOD]})
        self.assertTrue(any("duplicate" in i.message for i in issues))

    def test_chinese_weak_motion_camera_words(self):
        for word in ("静镜", "微推", "缓推", "缓拉", "定格", "灯晃"):
            shot = dict(GOOD, camera=word)
            issues = sc.check_shotlist({"shots": [shot]})
            self.assertTrue(any("weak-motion" in i.message for i in issues), word)

    def test_cli_exit_codes_on_examples(self):
        here = Path(__file__).resolve().parents[1]
        self.assertEqual(sc.main([str(here / "examples/sample_shotlist.json")]), 0)
        self.assertEqual(sc.main([str(here / "examples/bad_shotlist.json")]), 1)
        self.assertEqual(sc.main([str(here / "examples/nope.json")]), 2)


if __name__ == "__main__":
    unittest.main()
