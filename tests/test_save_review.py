"""Tests for scripts/save_review.py (stdlib unittest)."""
import datetime
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "save_review.py"


def run(root, text, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args],
                          input=text.encode("utf-8"), capture_output=True)


class SaveReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "research.config.json").write_text("{}", encoding="utf-8")
        self.today = datetime.date.today().isoformat()

    def tearDown(self):
        self.tmp.cleanup()

    def test_creates_dated_file(self):
        r = run(self.root, "# Review\n\nOverall: 6\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.decode().strip(), f"reviews/{self.today}.md")
        self.assertEqual((self.root / "reviews" / f"{self.today}.md").read_text(encoding="utf-8"),
                         "# Review\n\nOverall: 6\n")

    def test_never_overwrites(self):
        run(self.root, "first\n")
        r = run(self.root, "second\n")
        self.assertEqual(r.stdout.decode().strip(), f"reviews/{self.today}-2.md")
        self.assertEqual((self.root / "reviews" / f"{self.today}.md").read_text(encoding="utf-8"), "first\n")
        r = run(self.root, "third\n")
        self.assertEqual(r.stdout.decode().strip(), f"reviews/{self.today}-3.md")

    def test_finds_root_from_subdir(self):
        sub = self.root / "sections"
        sub.mkdir()
        r = run(sub, "x\n")
        self.assertEqual(r.returncode, 0)
        self.assertTrue((self.root / "reviews" / f"{self.today}.md").is_file())
        self.assertFalse((sub / "reviews").exists())

    def test_empty_input_writes_nothing(self):
        r = run(self.root, "  \n")
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.root / "reviews").exists())

    def test_no_config(self):
        with tempfile.TemporaryDirectory() as d:
            r = run(d, "x\n")
            self.assertEqual(r.returncode, 1)
            self.assertIn(b"no research.config.json", r.stderr)

    def test_root_last_argument(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "--root"], input=b"x", capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(b"Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
