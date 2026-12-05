"""Check that every claim in the planning docs is traceable to a bib entry.

Usage: python check_citations.py [--root DIR]
The project root is the nearest directory (from --root or cwd, walking up)
that holds research.config.json. Exit code 1 if any FAIL. Stdlib only.
Files in the exempt directories (default checks/) are never read.

Citation format:  [Name](url) [@key, location]

research.config.json keys used here:
  docs                  docs to check, e.g. ["plan.md", "verification.md"]
  bibs                  bib files, e.g. ["bib/references_papers.bib", "bib/references_web.bib"]
  verified_claim_docs   docs where a line with ✓ must carry a [@key] (default: first doc)
  claim_line_exempt_prefixes  lines starting with these define symbols, not claims
  non_citation_urls     links that are not citations (venue / CFP pages)
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

CONFIG_NAME = "research.config.json"

LINK = re.compile(r"\[[^\]]*\]\((https?://[^)\s]+)\)")
CITE = re.compile(r"\[@([^\]]+)\]")
ARXIV = re.compile(r"arxiv\.org/abs/(\d{4}\.\d{4,5})")
URL_FIELD = re.compile(r"(?:url|howpublished)\s*=\s*\{(?:\\url\{)?([^}]+)\}", re.I)
EPRINT_FIELD = re.compile(r"eprint\s*=\s*\{([^}]+)\}", re.I)


def find_root(start):
    for d in [start, *start.parents]:
        if (d / CONFIG_NAME).is_file():
            return d
    return None


def load_config(root):
    cfg = json.loads((root / CONFIG_NAME).read_text(encoding="utf-8"))
    docs = cfg.get("docs", ["plan.md", "verification.md"])
    return {
        "docs": docs,
        "bibs": cfg.get("bibs", ["bib/references_papers.bib", "bib/references_web.bib"]),
        "verified_claim_docs": cfg.get("verified_claim_docs", docs[:1]),
        "exempt_prefixes": tuple(cfg.get("claim_line_exempt_prefixes", ["**Legend", "**How this", "| Item"])),
        "non_citation_urls": set(cfg.get("non_citation_urls", [])),
    }


def norm(url):
    return url.rstrip("/").lower()


def parse_bibs(root, bibs):
    entries, fails = {}, []
    for rel in bibs:
        path = root / rel
        if not path.is_file():
            fails.append(f"{rel}: bib file missing")
            continue
        text = path.read_text(encoding="utf-8")
        if text.count("{") != text.count("}"):
            fails.append(f"{rel}: unbalanced braces")
        starts = [m for m in re.finditer(r"^@(\w+)\{([^,\s]+),", text, re.M)]
        for i, m in enumerate(starts):
            body = text[m.end(): starts[i + 1].start() if i + 1 < len(starts) else len(text)]
            key = m.group(2)
            if key in entries:
                fails.append(f"{rel}: duplicate key {key}")
            ep = EPRINT_FIELD.search(body)
            entries[key] = {
                "file": rel,
                "eprint": ep.group(1).strip() if ep else None,
                "urls": {norm(u) for u in URL_FIELD.findall(body)},
            }
    return entries, fails


def cite_keys(cite_body):
    """'@a, §5; @b' -> [(a, '§5'), (b, '')]"""
    out = []
    for part in cite_body.split(";"):
        part = part.strip().lstrip("@")
        key, _, loc = part.partition(",")
        out.append((key.strip(), loc.strip()))
    return out


def main(argv):
    start = Path(argv[argv.index("--root") + 1]) if "--root" in argv else Path.cwd()
    root = find_root(start.resolve())
    if root is None:
        print(f"FAIL  no {CONFIG_NAME} found in {start} or its parents (run /research-init)")
        print("RESULT: FAIL")
        return 1
    cfg = load_config(root)
    non_cite = {norm(u) for u in cfg["non_citation_urls"]}

    entries, fails = parse_bibs(root, cfg["bibs"])
    warns, used, no_loc = [], set(), []

    for doc in cfg["docs"]:
        path = root / doc
        if not path.is_file():
            fails.append(f"{doc}: doc missing")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for n, line in enumerate(lines, 1):
            where = f"{doc}:{n}"
            for c in CITE.finditer(line):
                for key, loc in cite_keys(c.group(1)):
                    if key not in entries:
                        fails.append(f"{where}: unknown key [@{key}]")
                        continue
                    used.add(key)
                    if not loc:
                        no_loc.append(f"{where}: {key}")

            for m in LINK.finditer(line):
                url = m.group(1)
                if norm(url) in non_cite:
                    continue
                nxt = CITE.match(line[m.end():].lstrip())
                if not nxt:
                    fails.append(f"{where}: link without [@key]: {url}")
                    continue
                key = cite_keys(nxt.group(1))[0][0]
                if key not in entries:
                    continue  # already reported
                ax = ARXIV.search(url)
                if ax and entries[key]["eprint"] != ax.group(1):
                    fails.append(f"{where}: {url} does not match eprint of {key} ({entries[key]['eprint']})")
                elif not ax and entries[key]["urls"] and norm(url) not in entries[key]["urls"]:
                    warns.append(f"{where}: {url} differs from the URL in {key}")

            if "✓" in line and doc in cfg["verified_claim_docs"]:
                ok = CITE.search(line) or "verification.md" in line or any(
                    norm(u) in non_cite for u in LINK.findall(line))
                # Legend and header lines define the symbol rather than claim a fact.
                if not ok and not line.startswith(cfg["exempt_prefixes"]):
                    fails.append(f"{where}: ✓ claim with no [@key] or verification.md pointer")

    unused = sorted(set(entries) - used)
    print(f"bib entries: {len(entries)} ({', '.join(cfg['bibs'])})")
    for w in warns:
        print("WARN ", w)
    print(f"INFO  {len(no_loc)} citations have no location yet (backlog):")
    for x in no_loc:
        print("      ", x)
    print(f"INFO  {len(unused)} bib entries never cited: {', '.join(unused) or '-'}")
    for f in fails:
        print("FAIL ", f)
    print("RESULT:", "FAIL" if fails else "PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
