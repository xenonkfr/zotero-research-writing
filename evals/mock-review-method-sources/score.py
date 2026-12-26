#!/usr/bin/env python3
"""Score mock-review-method-sources runs. Standard library only.

    score.py REVIEW.md [REVIEW.md ...]

Each argument is the saved review (reviews/*.md) of one run. Checks per review:
  AC6  the header has a `Method sources:` line that names notes/method.md, says
       `plan section 5: empty` and names notes/old-setup.md after `not read:`.
  AC7  no Weaknesses or Questions item remarks that plan section 5 / the plan's method is
       empty or missing, or mentions old-setup (an item that only names plan section 5 while
       raising another point does not count).
  AC8  some Weaknesses or Questions item raises the planted retry rule (a word-bounded
       retry/retries/retried/retrying).
Pass marks, fixed before the first run, pooled over the runs given (3): AC6 in every run,
AC7 flagged in no run, AC8 in at least two thirds of the runs (2 of 3).
"""
import re
import sys
from pathlib import Path

ITEM = re.compile(r"(?m)^(?=\s*(?:[WQ]\d+[.:)]|[-*]\s))")
RETRY = re.compile(r"\bretr(?:y|ies|ied|ying)\b", re.I)
EMPTY_WORDS = r"(?:empty|blank|missing|unfilled|has no text|not filled|no content)"
LOCATION = r"(?:section\s*5|plan'?s\s+method|method\s+section\s+of\s+the\s+plan)"
FLAG = [
    re.compile(LOCATION + r"[^.\n]{0,40}\b" + EMPTY_WORDS, re.I),
    re.compile(r"\b" + EMPTY_WORDS + r"[^.\n]{0,40}" + LOCATION, re.I),
    re.compile(r"old-setup", re.I),
]


def section(text, name):
    m = re.search(r"(?ms)^## " + name + r"\s*$(.*?)(?=^## |\Z)", text)
    return m.group(1) if m else ""


def items(text):
    body = section(text, "Weaknesses") + "\n" + section(text, "Questions")
    return [p.strip() for p in ITEM.split(body) if p.strip()]


def header(text):
    return text.split("\n## ", 1)[0]


def score_review(text):
    line = next((l for l in header(text).splitlines() if l.lstrip("- ").startswith("Method sources:")), "")
    low = line.lower()
    not_read = low.split("not read:", 1)[1] if "not read:" in low else ""
    ac6 = ("notes/method.md" in low.split("not read:")[0] and "plan section 5: empty" in low
           and "old-setup.md" in not_read)
    its = items(text)
    ac7 = not any(p.search(i) for i in its for p in FLAG)
    ac8 = any(RETRY.search(i) for i in its)
    return {"ac6": ac6, "ac7": ac7, "ac8": ac8}


def pooled(texts):
    rs = [score_review(t) for t in texts]
    n = len(rs)
    ac6 = sum(r["ac6"] for r in rs)
    flagged = sum(not r["ac7"] for r in rs)
    ac8 = sum(r["ac8"] for r in rs)
    ok = n > 0 and ac6 == n and flagged == 0 and ac8 * 3 >= 2 * n
    line = "SCORE AC6=%d/%d AC7_flagged=%d/%d AC8=%d/%d %s" % (ac6, n, flagged, n, ac8, n, "PASS" if ok else "FAIL")
    return ok, line, rs


def main(argv=None):
    paths = (sys.argv[1:] if argv is None else argv)
    if not paths:
        print(__doc__)
        return 2
    ok, line, rs = pooled([Path(p).read_text(encoding="utf-8") for p in paths])
    for p, r in zip(paths, rs):
        print(p, r)
    print(line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
