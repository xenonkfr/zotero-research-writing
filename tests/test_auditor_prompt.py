"""The citation-auditor prompt and skill carry the slice-reading and unread rules, and the
audit-citations-long eval is consistent. No network, no model."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASE = ROOT / "evals" / "audit-citations-long"
sys.path.insert(0, str(ROOT / "scripts"))
import audit_citations  # noqa: E402


def read(p):
    return Path(p).read_text(encoding="utf-8").replace("\r\n", "\n")


def words(s):
    return re.findall(r"[a-z0-9']+", s.lower())


class AuditorPrompt(unittest.TestCase):
    def setUp(self):
        text = read(ROOT / "agents" / "citation-auditor.md")
        _, self.front, self.body = text.split("---\n", 2)

    def test_frontmatter_unchanged(self):
        lines = self.front.splitlines()
        self.assertIn("tools: Read, Grep", lines)
        self.assertIn("disallowedTools: Bash, PowerShell, Write, Edit, NotebookEdit, WebFetch, WebSearch, Agent, "
                      "mcp__zotero__*, mcp__plugin_zotero-research_zotero__*", lines)
        self.assertIn("model: haiku", lines)

    def test_reading_rules(self):
        for phrase in ("400 lines", "3,200 lines", "offset", "limit", "Grep with line numbers", "100 lines",
                       "numbered lines", '"unread": true', "do not stop reading because Grep found a passage",
                       "never add it, even if you used Grep", "Send that object once",
                       "Quote only words you were shown as the file's own numbered lines",
                       "Return `null` for a row when you read the whole file as numbered lines"):
            self.assertIn(phrase, self.body)
        low = self.body.lower()
        for bad in ("hook", "router", "mod "):
            self.assertNotIn(bad, low)

    def test_skill_runs_one_command_per_call(self):
        skill = read(ROOT / "skills" / "audit-citations" / "SKILL.md")
        self.assertIn("Run one command per tool call", skill)
        self.assertIn("never join commands with `&&`, `||` or `;`", skill)
        self.assertIn("do not put `cd` in front of a command", skill)

    def test_skill_handles_unread(self):
        skill = read(ROOT / "skills" / "audit-citations" / "SKILL.md")
        self.assertIn('"unread": true', skill)
        self.assertNotIn("not read: check by hand", skill)
        self.assertNotIn("use `null` for its rows", skill)
        self.assertIn("remove that key before saving", skill)
        self.assertIn("last one that is a complete top-level JSON object", skill)
        self.assertIn("leave that key's rows out", skill)
        self.assertIn("leave out that reply's rows whose value is `null`", skill)
        self.assertIn("`not checked`", skill)
        self.assertIn("in any JSON object of a reply, not only the last one you chose", skill)
        self.assertIn('top-level `"unread"` list', skill)
        self.assertIn("did not read the whole paper", skill)


class LongEval(unittest.TestCase):
    def setUp(self):
        self.gold = json.loads(read(CASE / "gold.json"))
        self.fixture = read(CASE / "fixture.sh")

    def test_gold_matches_fixture(self):
        tex = self.fixture.split("\\section{Related Work}")[1].split("TEX\n")[0]
        keys = re.findall(r"\\cite\{([^}]+)\}", tex)
        self.assertEqual([self.gold[f"r{i}"]["key"] for i in range(1, len(keys) + 1)], keys)
        self.assertEqual(len(keys), 3)
        self.assertEqual([self.gold[f"r{i}"]["expect"] for i in (1, 2, 3)],
                         ["quote found", "no supporting quote found", "quote found"])

    @unittest.skipIf(os.name == "nt" or shutil.which("bash") is None, "needs bash on Linux or macOS")
    def test_long_text(self):
        tex = self.fixture.split("\\section{Related Work}")[1].split("TEX\n")[0]
        sents = [s for s in tex.splitlines() if "\\cite" in s]
        s1, s2 = (re.sub(r"\\cite\{[^}]*\}|%.*", "", s) for s in sents[:2])
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        subprocess.run(["bash", (CASE / "fixture.sh").as_posix()], cwd=d, check=True)
        raw = (Path(d) / "texts" / "omega2023.txt").read_text(encoding="utf-8")
        text = audit_citations.wrap(raw)
        lines = text.splitlines()
        self.assertGreaterEqual(len(lines), 3000)
        self.assertLessEqual(len(lines), 3200)
        self.assertGreater(len(text.encode("utf-8")), 262144)
        p1 = [i for i, l in enumerate(lines, 1) if "grid-ordered placement method" in l]
        self.assertEqual(len(p1), 1)
        self.assertGreater(p1[0], 2500)
        p3 = [i for i, l in enumerate(lines, 1) if "greedy heuristic" in l]
        self.assertEqual(len(p3), 1)
        self.assertLess(p3[0], 100)
        pw, sw = words(" ".join(lines[p1[0] - 1:p1[0] + 5])), words(s1)
        runs = {tuple(sw[i:i + 3]) for i in range(len(sw) - 2)}
        self.assertFalse(any(tuple(pw[i:i + 3]) in runs for i in range(len(pw) - 2)))
        self.assertFalse(set(pw) & set(self.gold["r1_sentence_words"]))
        self.assertTrue(set(self.gold["r1_sentence_words"]) <= set(sw))
        low = text.lower()
        for w in self.gold["r2_claim_words"]:
            self.assertIsNone(re.search(rf"\b{w}\b", low), w)
            self.assertIn(w, words(s2))


if __name__ == "__main__":
    unittest.main()
