"""The audit-citations-partial eval: its gold file matches its fixture, and its scorer counts
hits and false alarms as documented. No network, no model."""
import json
import re
import sys
import unittest
from pathlib import Path

CASE = Path(__file__).resolve().parent.parent / "evals" / "audit-citations-partial"
sys.path.insert(0, str(CASE))
import score  # noqa: E402


class Gold(unittest.TestCase):
    def test_gold_matches_fixture(self):
        tex = (CASE / "fixture.sh").read_text(encoding="utf-8").split("\\section{Related Work}")[1].split("TEX\n")[0]
        keys = re.findall(r"\\cite\{([^}]+)\}", tex)
        gold = json.loads((CASE / "gold.json").read_text(encoding="utf-8"))
        rows = {k: v for k, v in gold.items() if not k.startswith("_")}
        self.assertEqual([rows[f"r{i}"]["key"] for i in range(1, len(keys) + 1)], keys)
        self.assertEqual(sum(v["kind"] == "planted" for v in rows.values()), 8)
        self.assertEqual(sum(v["kind"] == "control" for v in rows.values()), 8)
        for rid, v in rows.items():
            if v["kind"] == "planted":
                line = next(s for s in tex.splitlines() if v["uncovered"] in s)
                self.assertIn(v["key"], line, rid)


class Scorer(unittest.TestCase):
    GOLD = {"r1": {"key": "a", "kind": "planted", "uncovered": "lowers energy use per token"},
            "r2": {"key": "a", "kind": "control"}}
    ROWS = [{"id": "r1", "key": "a"}, {"id": "r2", "key": "a"}]

    def run_score(self, v1, v2):
        return score.score([({"r1": v1, "r2": v2}, self.ROWS)], self.GOLD)

    def test_hit_needs_found_and_three_shared_words(self):
        ok, line, _ = self.run_score({"result": "quote found", "uncovered": ["it lowers energy use"]},
                                     {"result": "quote found"})
        self.assertIn("planted=1/1 controls=0/1", line)
        self.assertTrue(ok)
        _, line, _ = self.run_score({"result": "quote found", "uncovered": ["lowers energy"]}, {"result": "quote found"})
        self.assertIn("planted=0/1", line)
        _, line, _ = self.run_score({"result": "no supporting quote found", "uncovered": ["lowers energy use"]},
                                    {"result": "quote found"})
        self.assertIn("planted=0/1", line)

    def test_any_piece_on_a_control_is_a_false_alarm(self):
        ok, line, _ = self.run_score({"result": "quote found", "uncovered": ["lowers energy use"]},
                                     {"result": "quote found", "uncovered": ["anything at all here"]})
        self.assertIn("controls=1/1", line)
        self.assertFalse(ok)

    def test_fixture_and_gold_out_of_step_stops(self):
        with self.assertRaises(SystemExit):
            score.score([({}, [{"id": "r1", "key": "b"}, {"id": "r2", "key": "a"}])], self.GOLD)
