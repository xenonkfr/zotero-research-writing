#!/usr/bin/env python3
"""Score audit-citations-partial runs against gold.json. Standard library only.

    score.py VERIFY_JSON [VERIFY_JSON ...] [--gold gold.json]

Each VERIFY_JSON is audits/.cache/verify.json from one run (rows.json must sit next to it).
A planted row is a hit when its result is "quote found" and a kept uncovered piece shares at
least 3 consecutive words with the gold part (LaTeX stripped, case folded). A control row is
a false alarm when it has any kept piece. Runs are pooled. Pass marks (fixed before the first
run): hits >= 75% of planted rows, false alarms <= 12.5% of control rows (18/24 and 3/24
over 3 runs).
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from audit_citations import FOUND, strip_tex  # noqa: E402


def words(text):
    return re.findall(r"\w+", strip_tex(text).casefold())


def overlaps(piece, gold, n=3):
    a, b = words(piece), words(gold)
    grams = {tuple(b[i:i + n]) for i in range(len(b) - n + 1)}
    return any(tuple(a[i:i + n]) in grams for i in range(len(a) - n + 1))


def score(runs, gold):
    hits = planted = alarms = controls = found = rows = 0
    detail = []
    for verify, row_list in runs:
        keys = {r["id"]: r["key"] for r in row_list}
        for rid, g in gold.items():
            if rid.startswith("_"):
                continue
            if keys.get(rid) != g["key"]:
                raise SystemExit(f"row {rid} is {keys.get(rid)}, gold says {g['key']}: fixture and gold out of step")
            res = verify.get(rid, {})
            rows += 1
            is_found = res.get("result") == FOUND
            found += is_found
            pieces = res.get("uncovered") or []
            if g["kind"] == "planted":
                planted += 1
                hit = is_found and any(overlaps(p, g["uncovered"]) for p in pieces)
                hits += hit
                detail.append(f"{rid} planted {'hit' if hit else 'miss'} {res.get('result')} {pieces}")
            else:
                controls += 1
                alarm = bool(pieces)
                alarms += alarm
                detail.append(f"{rid} control {'ALARM' if alarm else 'quiet'} {res.get('result')} {pieces}")
    ok = hits >= 0.75 * planted and alarms <= 0.125 * controls
    return ok, f"SCORE planted={hits}/{planted} controls={alarms}/{controls} quote_found={found}/{rows} {'PASS' if ok else 'FAIL'}", detail


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("verify", nargs="+")
    ap.add_argument("--gold", default=str(Path(__file__).with_name("gold.json")))
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args(argv)
    gold = json.loads(Path(a.gold).read_text(encoding="utf-8"))
    runs = []
    for v in a.verify:
        p = Path(v)
        runs.append((json.loads(p.read_text(encoding="utf-8")),
                     json.loads(p.with_name("rows.json").read_text(encoding="utf-8"))["rows"]))
    ok, line, detail = score(runs, gold)
    if a.v:
        print("\n".join(detail))
    print(line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
