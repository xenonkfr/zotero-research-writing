"""Tests for scripts/commit_gate.py. Run from the repo root: python -m unittest"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / "scripts" / "commit_gate.py"


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def project(self, tex, **cfg):
        cfg = {"docs": [], "bibs": ["refs.bib"], "tex": ["main.tex"], **cfg}
        (self.tmp / "research.config.json").write_text(json.dumps(cfg), encoding="utf-8")
        (self.tmp / "refs.bib").write_text("@article{a, title={A}}\n", encoding="utf-8")
        (self.tmp / "main.tex").write_text(tex, encoding="utf-8")

    def gate(self, command, cwd=None, raw=None):
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(cwd or self.tmp),
                   "tool_input": {"command": command}}
        data = raw if raw is not None else json.dumps(payload).encode("utf-8")
        p = subprocess.run([sys.executable, str(GATE)], input=data, capture_output=True)
        self.assertNotIn(b"Traceback", p.stderr)
        return p.returncode, p.stderr.decode("utf-8")

    def test_blocks_commit_when_checker_fails(self):
        self.project("\\cite{ghost}\n")
        code, err = self.gate('git commit -m "x"')
        self.assertEqual(code, 2)
        self.assertIn("Commit blocked: the citation checker reports 1 FAIL line(s)", err)
        self.assertIn("FAIL  main.tex:1: unknown key \\cite{ghost}", err)

    def test_allows_commit_when_checker_passes(self):
        self.project("% [@a, Sec. 1]\n\\cite{a}\n")
        self.assertEqual(self.gate('git commit -m "x"'), (0, ""))

    def test_open_item_warnings_do_not_block(self):
        self.project("% TODO method [OI-9]: x\n")
        (self.tmp / "open-items.md").write_text("| ID | Needs | State |\n| --- | --- | --- |\n", encoding="utf-8")
        self.assertEqual(self.gate('git commit -m "x"'), (0, ""))

    def test_ignores_other_commands(self):
        self.project("\\cite{ghost}\n")
        for command in ("git status", "git log --grep commit", "git show commit", "ls", "git commit-tree abc"):
            self.assertEqual(self.gate(command)[0], 0, command)

    def test_sees_commit_in_compound_and_flagged_commands(self):
        self.project("\\cite{ghost}\n")
        for command in ("git add -A && git commit -m x", "git -c user.name=x commit -m y", "cd . ; git commit",
                        "git -C . --no-pager commit --amend"):
            self.assertEqual(self.gate(command)[0], 2, command)

    def test_silent_outside_a_research_project(self):
        self.assertEqual(self.gate('git commit -m "x"'), (0, ""))

    def test_finds_project_root_from_subdirectory(self):
        self.project("\\cite{ghost}\n")
        sub = self.tmp / "sections"
        sub.mkdir()
        self.assertEqual(self.gate("git commit -m x", cwd=sub)[0], 2)

    def test_commit_gate_false_turns_it_off(self):
        self.project("\\cite{ghost}\n", commit_gate=False)
        self.assertEqual(self.gate("git commit -m x"), (0, ""))

    def test_bad_config_blocks_with_the_checker_message(self):
        (self.tmp / "research.config.json").write_text("{ not json", encoding="utf-8")
        code, err = self.gate("git commit -m x")
        self.assertEqual(code, 2)
        self.assertIn("research.config.json is not valid JSON", err)

    def test_garbage_input_never_blocks(self):
        for raw in (b"", b"not json", b"[1, 2]", b'{"tool_input": null}', b'{"tool_input": {"command": 5}}'):
            self.assertEqual(self.gate("", raw=raw)[0], 0, raw)


if __name__ == "__main__":
    unittest.main()
