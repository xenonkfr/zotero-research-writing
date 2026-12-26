"""The Layout section of the project CLAUDE.md template stays in step with the guide."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = ROOT / "templates" / "CLAUDE.md"
GUIDE_PATH = ROOT / "docs" / "GUIDE.md"
SKILL_PATH = ROOT / "skills" / "research-init" / "SKILL.md"

GUIDE_URL = "docs/GUIDE.md#4-where-everything-lives"
MAP_PATHS = (
    "research.config.json", "plan.md", "decisions.md", "verification.md",
    "open-items.md", "bib/", "checks/", "reviews/", "worklog.md", "figures/",
    "audits/", "audits-log.md",
)
CODE_SPAN = re.compile(r"`([^`\n]+)`")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def layout_block():
    """The lines of the template's Layout section, heading included."""
    lines = read(TEMPLATE_PATH).split("\n")
    start = lines.index("## Layout")
    end = start + 1
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    return lines[start:end]


def block_body():
    """The Layout section without its heading, HTML comment and blank lines."""
    text = "\n".join(layout_block()[1:])
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return [line for line in text.split("\n") if line.strip()]


def block_spans():
    return [span for line in block_body() for span in CODE_SPAN.findall(line)]


def guide_part(first, after):
    """Guide text from section `first` up to section `after`."""
    lines = read(GUIDE_PATH).split("\n")
    numbered = {}
    for index, line in enumerate(lines):
        match = re.match(r"## (\d+)\.", line)
        if match:
            numbered[int(match.group(1))] = index
    return "\n".join(lines[numbered[first]:numbered[after]])


def named_in(path, spans):
    """True if one of the guide's code spans names this path."""
    return any(
        span == path
        or (path.endswith("/") and span.startswith(path))
        or span.endswith("/" + path)
        for span in spans
    )


class LayoutBlockTests(unittest.TestCase):
    def test_block_paths_are_in_the_guide(self):
        text = re.sub(r"^```.*?^```", "", guide_part(2, 5),
                      flags=re.DOTALL | re.MULTILINE)
        guide_spans = CODE_SPAN.findall(text)
        paths = [s for s in block_spans()
                 if "/" in s or s.endswith((".md", ".json"))]
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue(named_in(path, guide_spans),
                                f"{path} is not in guide sections 2 to 4")

    def test_fixed_locations_are_in_the_block(self):
        fixed = []
        for line in guide_part(4, 5).split("\n"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) > 2 and cells[2] == "fixed":
                fixed.append(cells[1])
        self.assertTrue(fixed)
        spans = block_spans()
        for where in fixed:
            with self.subTest(where=where):
                match = CODE_SPAN.search(where)
                self.assertIsNotNone(match, "a fixed row needs a `path`")
                top, slash, _ = match.group(1).partition("/")
                self.assertIn(top + slash, spans)

    def test_block_is_a_short_map_without_rules(self):
        headings = [l for l in read(TEMPLATE_PATH).split("\n") if l.startswith("## ")]
        self.assertEqual(
            headings, ["## Research workflow", "## Layout", "## Project notes"])
        block = "\n".join(layout_block())
        for text in ("<COLLECTION>", "<PDF_FOLDER>", "sources."):
            self.assertNotIn(text, block)
        body = block_body()
        self.assertLessEqual(len(body), 10)
        spans = block_spans()
        for path in MAP_PATHS:
            with self.subTest(path=path):
                self.assertIn(path, spans)
        self.assertIn("Folders appear when their command first runs", block)
        audits = [line for line in body if "`audits/`" in line]
        self.assertEqual(len(audits), 1)
        self.assertIn("git-ignored, local only", audits[0])
        for line in body:
            self.assertNotRegex(line, r"(?i)\b(must|always)\b")
            if line != audits[0]:
                self.assertNotRegex(line, r"(?i)\bnever\b")

    def test_block_links_to_the_guide_table(self):
        self.assertIn(GUIDE_URL, "\n".join(layout_block()))
        self.assertIn("## 4. Where everything lives", read(GUIDE_PATH).split("\n"))


def skill_part(start, end):
    """The research-init skill text from the line starting `start` up to `end`."""
    text = read(SKILL_PATH)
    first = text.index("\n" + start)
    return text[first:text.index("\n" + end, first + 1)]


class LayoutSkillTests(unittest.TestCase):
    def test_an_unbound_claude_md_gets_both_sections_once(self):
        rule = next(l for l in skill_part("## 2.", "## 3.").split("\n") if "For an existing `CLAUDE.md`" in l)
        append, offer = rule.split("if it does mention it")
        self.assertIn("does not mention `research.config.json`", append)
        self.assertIn('"Research workflow" and "Layout"', append)
        self.assertIn('leave "Layout" out when the file already has a `Layout` heading', append)
        self.assertIn('"Layout offer"', offer)

    def test_the_offer_skips_a_file_that_has_the_heading(self):
        offer = skill_part("## Layout offer", "## Bind mode")
        self.assertRegex(offer, r"(?m)^1\. If `CLAUDE\.md` has a Markdown heading whose text is exactly `Layout` "
                                r"\(any level\), skip the offer")

    def test_the_offer_writes_only_on_a_yes_and_describes_no_folder(self):
        offer = skill_part("## Layout offer", "## Bind mode")
        for text in ("Only on an explicit yes", "Without a yes, write nothing",
                     "never write `<what it holds>` into the file", "Never describe a folder yourself"):
            self.assertIn(text, offer)
        self.assertNotIn("added only with the user's yes", offer.split("\n1. ")[0])
        self.assertIn('do the "Layout offer"', skill_part("## Adopt mode", "## Layout offer"))
        self.assertIn("adding the Layout section", skill_part("## Modes", "## 1."))

    def test_the_section_names_the_configured_paths(self):
        rule = skill_part("### The section's paths", "## Bind mode")
        for key in ("`plan`", "`docs`", "`bibs`", "`open_items`", "`audit.log`", "research.config.json"):
            self.assertIn(key, rule)
        self.assertIn("Drop `audits-log.md` when `audit.log` is `false`", rule)
        self.assertIn("The section's paths", skill_part("## 2.", "## 3."))
        self.assertIn("The section's paths", skill_part("## Layout offer", "### The section's paths"))

    def test_the_figures_line_does_not_claim_existing_figures(self):
        line = next(l for l in block_body() if "`figures/`" in l)
        self.assertNotIn("`figures/`: `/figure` outputs", line)
        self.assertIn("`/figure` writes", line)


if __name__ == "__main__":
    unittest.main()
