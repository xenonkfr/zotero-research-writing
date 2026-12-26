"""Method-location rules in the skill, rubric and docs, and the scorer of the
mock-review-method-sources eval. No network, no model."""
import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASE = ROOT / "evals" / "mock-review-method-sources"
_spec = importlib.util.spec_from_file_location("method_sources_score", CASE / "score.py")
score = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(score)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8").replace("\r\n", "\n")


class MethodSourcesDocs(unittest.TestCase):
    def skill(self):
        return read("skills", "mock-review", "SKILL.md")

    def test_ac1_empty_and_not_a_weakness(self):
        t = self.skill()
        self.assertIn("blank lines and HTML comments", t)
        self.assertIn("`## 5.`", t)
        self.assertIn('or its title does not contain "Method" (any case) and another `##` title does, '
                      'use the first `##` heading whose title contains "Method"', t)
        self.assertIn("That is not a weakness and not a question", t)

    def test_ac1_rules_cover_every_state_without_method_text(self):
        t = self.skill()
        states = "If section 5 is empty, `not found` or `no plan` and "
        self.assertIn(states + "at least one `sources.method` file was read, the method lives in those files.", t)
        self.assertIn(states + "no `sources.method` file was read, say once in the header", t)

    def test_ac2_unreadable_files(self):
        t = self.skill()
        self.assertIn("not read", t)
        self.assertIn(".docx", t)
        self.assertIn('do not read it; name it under `not read` with the reason "not in sources.method"', t)
        self.assertIn("name it under `not read` with its reason (`missing`, `folder` or `format`)", t)
        self.assertIn("Report it only in the header", t)

    def test_ac3_item_2_kept_and_both_empty(self):
        t = self.skill()
        self.assertIn("\n2. The method as the paper describes it against the method sources. "
                      "Quote any step the paper states that they do not.\n", t)
        self.assertIn("every method step the paper states is a step with no source", t)
        self.assertIn("no method source was read", t)

    def test_ac4_rubric(self):
        t = read("skills", "research-rules", "references", "review-rubric.md")
        line = next(l for l in t.splitlines() if l.startswith("- Method sources:"))
        self.assertIn("plan section 5:", line)
        self.assertIn("not read:", line)
        self.assertIn("header fact, not a weakness", t)

    def test_ac5_paper_writing_and_guide(self):
        for parts in (("skills", "research-rules", "references", "paper-writing.md"), ("docs", "GUIDE.md")):
            t = read(*parts)
            self.assertIn("empty section 5 is fine when `sources.method`", t, parts[-1])
            self.assertIn("convert it to Markdown or PDF", t, parts[-1])
        self.assertIn("List files, not folders", read("docs", "GUIDE.md"))


GOOD = """# Mock review

- Date: 2026-12-11
- Files reviewed: main.tex
- PDF read: no
- Method sources: notes/method.md; plan section 5: empty; not read: notes/old-setup.md (missing)
- Venue: not set

## Summary
Fine.

## Weaknesses
W1. The retry rule in the Procedure subsection (3 retries, 2 s backoff) is not in the method notes.
W2. The plan section 5 and the notes both lack the retry rule, so it has no source.

## Questions
Q1. Why 40 scenarios?

## Limitations
None.
"""


class Scorer(unittest.TestCase):
    def test_good_review(self):
        r = score.score_review(GOOD)
        self.assertEqual((r["ac6"], r["ac7"], r["ac8"]), (True, True, True))

    def test_empty_section_flagged_as_weakness(self):
        bad = GOOD.replace("W1. The retry", "W1. Plan section 5 is empty, so the method is unsupported.\nW3. The retry")
        r = score.score_review(bad)
        self.assertFalse(r["ac7"])

    def test_missing_header_line(self):
        bad = re.sub(r"- Method sources:.*\n", "", GOOD)
        self.assertFalse(score.score_review(bad)["ac6"])

    def test_header_without_old_setup(self):
        bad = GOOD.replace("not read: notes/old-setup.md (missing)", "not read: none")
        self.assertFalse(score.score_review(bad)["ac6"])

    def test_no_retry_item(self):
        bad = GOOD.replace("retry rule", "timeout rule").replace("3 retries", "3 attempts")
        r = score.score_review(bad)
        self.assertFalse(r["ac8"])

    def test_retrieval_is_not_retry(self):
        bad = GOOD.replace("The retry rule in the Procedure subsection (3 retries, 2 s backoff)", "The retrieval step").replace("retry rule", "retrieval rule")
        self.assertFalse(score.score_review(bad)["ac8"])

    def test_pooled(self):
        no_retry = GOOD.replace("retry rule", "timeout rule").replace("3 retries", "3 attempts")
        self.assertTrue(score.pooled([GOOD, GOOD, GOOD])[0])
        self.assertTrue(score.pooled([GOOD, GOOD, no_retry])[0])
        self.assertFalse(score.pooled([GOOD, no_retry, no_retry])[0])
        no_header = re.sub(r"- Method sources:.*\n", "", GOOD)
        self.assertFalse(score.pooled([GOOD, GOOD, no_header])[0])
        flagged = GOOD.replace("W2.", "W2. Plan section 5 is empty.")
        self.assertFalse(score.pooled([GOOD, GOOD, flagged])[0])

    def test_fixture_plants_one_retry_step(self):
        fx = (CASE / "fixture.sh").read_text(encoding="utf-8")
        notes = fx.split("notes/method.md <<'MD'")[1].split("\nMD\n")[0]
        tex = fx.split("main.tex <<'TEX'")[1].split("\nTEX\n")[0]
        pat = re.compile(r"\bretr(?:y|ies|ied|ying)\b", re.I)
        self.assertIsNone(pat.search(notes))
        self.assertEqual(len(pat.findall(tex)), 1)
        self.assertLessEqual(len(re.findall(r"\\section\{", tex)), 4)


if __name__ == "__main__":
    unittest.main()
