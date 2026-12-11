"""Check that every claim in the planning docs is traceable to a bib entry.

Usage: python check_citations.py [--root DIR] [--json]
The project root is the nearest directory (from --root or cwd, walking up)
that holds research.config.json. Exit code 1 if any FAIL (2 for a bad
command line, including an unknown option). --json prints one JSON object
instead of the text report. Stdlib only.
The checker reads only the files listed in the config (docs, bibs, tex) and
the files those tex files \\input or \\include, plus the open-items register
(open_items); checks/ is never read unless someone lists it.

Citation format:  [Name](url) [@key, location]

research.config.json keys used here:
  docs                  docs to check, e.g. ["plan.md", "verification.md"]
  bibs                  bib files, e.g. ["bib/references_papers.bib", "bib/references_web.bib"]
  verified_claim_docs   docs where a line with ✓ must carry a [@key] (default: first doc)
  claim_line_exempt_prefixes  lines starting with these define symbols, not claims
  non_citation_urls     links that are not citations (venue / CFP pages)
  tex                   (opt-in) .tex files to check, relative to the root, e.g. ["main.tex"]
  strict                (opt-in) true: a citation with no location is a FAIL, not backlog
  results, sources      (opt-in) paths the paper draws on; a path that is set but
                        missing is a WARN. Their contents are not read.
  open_items            path of the open-items register (default "open-items.md");
                        "" or false turns the open-items reading and report off
Other keys (plan, paper, zotero, ...) are ignored.

A line with ✓ in a verified_claim_docs file needs a [@key], a non-citation link,
or a pointer: the name of another configured doc (by default verification.md).

Tex rules (only when "tex" is non-empty):
  - \\input{x} / \\include{x} are followed (".tex" added; tried from the root, then
    from the including file's directory); each file is scanned once. A missing
    target is a WARN (it may be generated); a missing configured file is a FAIL.
  - A "%" starts a comment unless escaped (odd number of backslashes before it).
    Commented-out cites are ignored; "% TODO cite ..." comments are a FAIL.
  - Cites: \\cite \\citep \\citet \\citeauthor \\nocite (optional *, up to two [..]
    args, {k1, k2}); they may wrap across lines. \\nocite{*} marks every key used.
    Unknown keys are a FAIL.
  - A cite has a location when it has one key and a non-empty [loc] (the second
    [..] if there are two), or when a comment holds [@key, loc] for the key, on a
    line the cite spans or in the comment block directly above it.
  - Keys holding "#" (macro parameters, as in \\newcommand{\\mycite}[1]{\\cite{#1}})
    are skipped.
  - Limits: the scan is line-based, so a "%" inside \\url{...} or verbatim starts a
    comment, and cites inside \\iffalse or comment environments still count. Other
    commands (\\citealp, \\parencite, \\textcite, ...) are not checked.

Open items (never a FAIL; the exit code does not change because of them):
  - "% TODO method [OI-3]: ..." and "% TODO results [OI-3]: ..." markers name an
    item of the register by id. Any "% TODO <kind>" comment with an id is listed,
    and so is every method or results marker without one. Ids may stand anywhere
    in the comment, several per comment; case and spaces do not matter and OI-03
    is read as OI-3. "% TODO cite" is still a FAIL, with or without an id.
  - The register is a Markdown table with ID and State columns. States: open,
    needs-author, needs-run, needs-decision, closed. A marker naming an id that
    is not in the register, or is closed there, is a WARN, as are a duplicate id,
    an unknown state, a register with no such table, one that is not valid UTF-8
    and a path outside the project. A missing register is a WARN only when a
    marker carries an id. With no register and no id nothing is printed.
  - It cannot tell whether an id was reused after its row was deleted.
"""
import argparse
import bisect
import json
import os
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
BIB_ENTRY = re.compile(r"^[ \t]*@(\w+)\s*\{\s*([^,\s]+)\s*,", re.M)
BIB_START = re.compile(r"^[ \t]*@(\w+)\s*[{(]", re.M)
BIB_SKIP = {"string", "preamble", "comment"}
BRACE = re.compile(r"(?<!\\)(?:\\\\)*([{}])")  # a brace that is not escaped as \{ or \}
TEX_CITE = re.compile(r"\\(cite|citep|citet|citeauthor|nocite)\*?\s*((?:\[[^\]]*\]\s*){0,2})\{([^}]*)\}")
TEX_OPT = re.compile(r"\[([^\]]*)\]")
TEX_INPUT = re.compile(r"\\(?:input|include)\s*\{([^}]*)\}")
TODO_CITE = re.compile(r"%\s*TODO\s+cite", re.I)
TODO_MARK = re.compile(r"%\s*TODO\s+([A-Za-z]\w{0,19})", re.I)
OI_ID = re.compile(r"\[\s*OI-(\d+)\s*\]", re.I)
OI_ROW = re.compile(r"OI-(\d+)", re.I)
OI_STATES = ("open", "needs-author", "needs-run", "needs-decision", "closed")
OI_DEFAULT = "open-items.md"


class ConfigError(Exception):
    pass


class UsageError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):  # argparse would print usage to stderr and exit
        raise UsageError(message)


def read_utf8(path):
    """The file's text, or None if it is not valid UTF-8."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def find_root(start):
    for d in [start, *start.parents]:
        if (d / CONFIG_NAME).is_file():
            return d
    return None


def load_config(root):
    try:
        cfg = json.loads((root / CONFIG_NAME).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConfigError(f"{CONFIG_NAME} is not valid JSON: {e.msg} (line {e.lineno}, column {e.colno})")
    except UnicodeDecodeError as e:
        raise ConfigError(f"{CONFIG_NAME} is not valid UTF-8: {e.reason}")
    if not isinstance(cfg, dict):
        raise ConfigError(f"{CONFIG_NAME} must be a JSON object, not {type(cfg).__name__}")
    for k in ("docs", "bibs", "verified_claim_docs", "claim_line_exempt_prefixes", "non_citation_urls", "tex"):
        v = cfg.get(k)
        ok = v is None or (isinstance(v, list) and all(isinstance(x, str) for x in v)) or (k == "tex" and isinstance(v, str))
        if not ok or (k != "tex" and k in cfg and v is None):
            raise ConfigError(f'{CONFIG_NAME}: "{k}" must be a list of strings')
    results = cfg.get("results") or ""
    if not isinstance(results, str):
        raise ConfigError(f'{CONFIG_NAME}: "results" must be a string')
    sources = cfg.get("sources") or {}
    if not isinstance(sources, dict) or not all(
            isinstance(v, list) and all(isinstance(x, str) for x in v) for v in sources.values()):
        raise ConfigError(f'{CONFIG_NAME}: "sources" must be an object of string lists')
    open_items = cfg.get("open_items")
    if open_items is None:
        open_items = OI_DEFAULT
    elif open_items is False:
        open_items = ""
    elif not isinstance(open_items, str):
        raise ConfigError(f'{CONFIG_NAME}: "open_items" must be a string')
    docs = cfg.get("docs", ["plan.md", "verification.md"])
    tex = cfg.get("tex") or []
    return {
        "open_items": open_items,
        "results": results,
        "sources": sources,
        "docs": docs,
        "bibs": cfg.get("bibs", ["bib/references_papers.bib", "bib/references_web.bib"]),
        "verified_claim_docs": cfg.get("verified_claim_docs", docs[:1]),
        "exempt_prefixes": tuple(cfg.get("claim_line_exempt_prefixes", ["**Legend", "**How this", "| Item"])),
        "non_citation_urls": set(cfg.get("non_citation_urls", [])),
        "tex": [tex] if isinstance(tex, str) else list(tex),
        "strict": cfg.get("strict") is True,
    }


def norm(url):
    return url.rstrip("/").lower()


def parse_bibs(root, bibs, warns=None):
    entries, fails = {}, []
    warns = [] if warns is None else warns
    for rel in bibs:
        path = root / rel
        if not path.is_file():
            fails.append(f"{rel}: bib file missing")
            continue
        text = read_utf8(path)
        if text is None:
            fails.append(f"{rel}: not valid UTF-8 (save the file as UTF-8)")
            continue
        braces = BRACE.findall(text)
        if braces.count("{") != braces.count("}"):
            fails.append(f"{rel}: unbalanced braces")
        starts = [m for m in BIB_ENTRY.finditer(text) if m.group(1).lower() not in BIB_SKIP]
        unread = sum(m.group(1).lower() not in BIB_SKIP for m in BIB_START.finditer(text)) - len(starts)
        if unread > 0:
            warns.append(f"{rel}: {unread} entry start(s) not read (expected '@type{{key,')")
        for i, m in enumerate(starts):
            body = text[m.end(): starts[i + 1].start() if i + 1 < len(starts) else len(text)]
            key = m.group(2)
            if key in entries:
                fails.append(f"{rel}: duplicate key {key}")
                continue  # the first entry stays the one that links are checked against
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


def split_comment(line):
    """(text before the first unescaped %, comment text after it or None)"""
    for i, ch in enumerate(line):
        if ch == "%":
            j = i
            while j and line[j - 1] == "\\":
                j -= 1
            if (i - j) % 2 == 0:
                return line[:i], line[i + 1:]
    return line, None


def comment_locs(texts):
    """Keys with a non-empty location in the [@key, loc] citations of some comment texts."""
    return {k for t in texts for c in CITE.finditer(t) for k, loc in cite_keys(c.group(1)) if loc}


def scan_tex(root, path, entries, state):
    """Scan one tex file (and what it \\inputs); results go into state."""
    real = path.resolve()
    if real in state["seen"]:
        return
    state["seen"].add(real)
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    state["files"].append(rel)
    raw = real.read_text(encoding="utf-8", errors="replace").split("\n")
    code, comments = [], {}
    for n, line in enumerate(raw, 1):
        c, com = split_comment(line)
        code.append(c)
        if com is not None:
            comments[n] = com
            m = TODO_CITE.search("%" + com)
            if m:
                rest = ("%" + com)[m.end():].strip().lstrip(":").strip()
                state["fails"].append(f"{rel}:{n}: TODO cite marker: {rest}")
            mk = TODO_MARK.search("%" + com)
            if mk:
                kind = mk.group(1).lower()
                ids = []
                for i in OI_ID.finditer(com):
                    oid = f"OI-{int(i.group(1))}"
                    if oid not in ids:
                        ids.append(oid)
                if ids or kind in ("method", "results"):
                    state["markers"].append({"file": rel, "line": n, "kind": kind, "ids": ids})
    text = "\n".join(code)
    starts = [0]
    for c in code[:-1]:
        starts.append(starts[-1] + len(c) + 1)

    def line_of(off):
        return bisect.bisect_right(starts, off)

    def escaped(off):
        k = off
        while k and text[k - 1] == "\\":
            k -= 1
        return (off - k) % 2 == 1

    for m in TEX_INPUT.finditer(text):
        if escaped(m.start()):
            continue
        name = m.group(1).strip()
        name = name if os.path.splitext(name)[1] else name + ".tex"
        target = next((p for p in (root / name, path.parent / name) if p.is_file()), None)
        if target:
            scan_tex(root, target, entries, state)
        else:
            state["warns"].append(f"{rel}:{line_of(m.start())}: \\input target not found: {m.group(1).strip()}")

    for m in TEX_CITE.finditer(text):
        if escaped(m.start()):
            continue
        cmd = m.group(1)
        start, end = line_of(m.start()), line_of(m.end() - 1)
        keys = [k.strip() for k in m.group(3).split(",") if k.strip()]
        opts = [o.strip() for o in TEX_OPT.findall(m.group(2))]
        if cmd == "nocite" and "*" in keys:
            state["used"].update(entries)
        if cmd == "nocite":
            located = None  # \nocite prints nothing, so it needs no location
        elif len(keys) == 1 and opts and opts[-1]:
            located = set(keys)
        else:
            above, n = [], start - 1
            while n >= 1 and raw[n - 1].lstrip().startswith("%"):
                above.append(comments[n])
                n -= 1
            located = comment_locs(above + [comments[k] for k in range(start, end + 1) if k in comments])
        for key in keys:
            if (key == "*" and cmd == "nocite") or "#" in key:
                continue
            if key not in entries:
                state["fails"].append(f"{rel}:{start}: unknown key \\{cmd}{{{key}}}")
                continue
            state["used"].add(key)
            if located is not None and key not in located:
                state["no_loc"].append(f"{rel}:{start}: {key}")


def read_register(root, rel):
    """(status, items, warns) for the register at rel. Status: off, missing, unreadable, ok.

    items is a list of {"id", "state", "line"}; an unknown state counts as open."""
    if not rel:
        return "off", [], []
    path = (root / rel).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return "unreadable", [], [f"open_items: {rel} is outside the project"]
    if path.exists() and not path.is_file():
        return "unreadable", [], [f"open_items: {rel} is not a file"]
    if not path.is_file():
        return "missing", [], []
    text = read_utf8(path)
    if text is None:
        return "unreadable", [], [f"{rel}: not valid UTF-8 (save the file as UTF-8)"]
    if text.startswith("\ufeff"):
        text = text[1:]
    items, warns, first, col = [], [], {}, None
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = re.split(r"(?<!\\)\|", line)[1:]
        if cells and not cells[-1].strip():
            cells.pop()
        cells = [c.replace("`", "").replace("*", "").strip() for c in cells]
        head = [c.lower() for c in cells]
        if head and head[0] == "id" and "state" in head:
            col = head.index("state")
            continue
        m = OI_ROW.fullmatch(cells[0].replace("`", "").replace("*", "").strip()) if cells and col is not None else None
        if not m:
            continue
        oid = f"OI-{int(m.group(1))}"
        if oid in first:
            warns.append(f"{rel}:{n}: duplicate id {oid} (first on line {first[oid]})")
            continue
        first[oid] = n
        raw = cells[col] if col < len(cells) else ""
        state = raw.lower()
        if state not in OI_STATES:
            shown = f' unknown state "{raw}"' if re.fullmatch(r"[A-Za-z][\w-]{0,29}", raw) else " no valid state"
            warns.append(f"{rel}:{n}: {oid} has{shown} (use open, needs-author, needs-run, needs-decision or closed)")
            state = "open"
        items.append({"id": oid, "state": state, "line": n})
    if col is None:
        return "unreadable", [], [f"{rel}: no table with ID and State columns"]
    return "ok", items, warns


def open_items_report(rel, status, items, markers):
    """(warns, INFO text lines, JSON object) for the open-items part of the report."""
    warns = []
    tagged = [m for m in markers if m["ids"]]
    if status == "missing" and tagged:
        warns.append(f"open_items: {rel} not found")
    state_of = {i["id"]: i["state"] for i in items}
    lines = []
    if status == "ok":
        for m in tagged:
            for oid in m["ids"]:
                if oid not in state_of:
                    warns.append(f"{m['file']}:{m['line']}: TODO marker names {oid}, which is not in {rel}")
                elif state_of[oid] == "closed":
                    warns.append(f"{m['file']}:{m['line']}: TODO marker names {oid}, which is closed in {rel}")
        if items or markers:
            counts = {s: sum(1 for i in items if i["state"] == s) for s in OI_STATES}
            n_open = len(items) - counts["closed"]
            kinds = ", ".join(f"{counts[s]} {s}" for s in ("needs-author", "needs-run", "needs-decision", "open") if counts[s])
            lines.append(f"INFO  {n_open} open items{f' ({kinds})' if n_open else ''}, {counts['closed']} closed; "
                         f"{len(markers)} TODO markers:")
            for m in markers:
                ids = " ".join(f"[{oid}]" for oid in m["ids"]) or "(no id)"
                lines.append(f"       {m['file']}:{m['line']}: {m['kind']} {ids}")
    if status == "off":
        return warns, lines, None
    data = {"register": rel if status == "ok" else None, "items": items if status == "ok" else [], "markers": markers}
    return warns, lines, data


def stop(message, code, as_json):
    """Report an error that ends the run before any file is checked."""
    if as_json:
        print(json.dumps({"result": "FAIL", "fails": [message]}, ensure_ascii=False, indent=2))
    else:
        print(f"FAIL  {message}")
        print("RESULT: FAIL")
    return code


def main(argv):
    parser = Parser(prog="check_citations.py", add_help=False)
    parser.add_argument("--root")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except UsageError as e:
        as_json = "--json" in argv
        if "--root" in str(e) and "expected one argument" in str(e):
            return stop("--root needs a directory", 2, as_json)
        return stop(f"bad command line: {e} (usage: check_citations.py [--root DIR] [--json])", 2, as_json)
    start = Path(args.root) if args.root is not None else Path.cwd()
    root = find_root(start.resolve())
    if root is None:
        return stop(f"no {CONFIG_NAME} found in {start} or its parents (run /research-init)", 1, args.json)
    try:
        cfg = load_config(root)
    except ConfigError as e:
        return stop(str(e), 1, args.json)
    non_cite = {norm(u) for u in cfg["non_citation_urls"]}

    warns, used, no_loc = [], set(), []
    entries, fails = parse_bibs(root, cfg["bibs"], warns)

    if cfg["results"] and not (root / cfg["results"]).exists():
        warns.append(f"results: {cfg['results']} not found")
    for kind, paths in cfg["sources"].items():
        warns.extend(f"sources.{kind}: {p} not found" for p in paths if not (root / p).exists())

    for doc in cfg["docs"]:
        path = root / doc
        if not path.is_file():
            fails.append(f"{doc}: doc missing")
            continue
        text = read_utf8(path)
        if text is None:
            fails.append(f"{doc}: not valid UTF-8 (save the file as UTF-8)")
            continue
        lines = text.splitlines()
        # A ✓ line may point to another configured doc instead of citing a key.
        pointers = [d for d in cfg["docs"] if d != doc] or ["verification.md"]
        pointer_name = "verification.md" if "verification.md" in pointers else " / ".join(pointers)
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
                ok = CITE.search(line) or any(p in line for p in pointers) or any(
                    norm(u) in non_cite for u in LINK.findall(line))
                # Legend and header lines define the symbol rather than claim a fact.
                if not ok and not line.startswith(cfg["exempt_prefixes"]):
                    fails.append(f"{where}: ✓ claim with no [@key] or {pointer_name} pointer")

    tex = {"seen": set(), "files": [], "fails": fails, "warns": warns, "used": used, "no_loc": no_loc, "markers": []}
    for rel in cfg["tex"]:
        path = root / rel
        if path.is_file():
            scan_tex(root, path, entries, tex)
        else:
            fails.append(f"{rel}: tex missing")

    status, oi_items, oi_warns = read_register(root, cfg["open_items"])
    more_warns, oi_lines, oi_data = open_items_report(cfg["open_items"], status, oi_items, tex["markers"])
    warns.extend(oi_warns + more_warns)

    if cfg["strict"]:
        fails.extend(f"{x}: citation has no location (strict)" for x in no_loc)

    unused = sorted(set(entries) - used)
    if args.json:
        print(json.dumps({
            "result": "FAIL" if fails else "PASS",
            "root": root.as_posix(),
            "bibs": cfg["bibs"],
            "bib_entries": len(entries),
            "tex_files": tex["files"],
            "fails": fails,
            "warns": warns,
            "no_location": no_loc,
            "uncited": unused,
            "open_items": oi_data,
        }, ensure_ascii=False, indent=2))
        return 1 if fails else 0
    print(f"bib entries: {len(entries)} ({', '.join(cfg['bibs'])})")
    if cfg["tex"]:
        print(f"tex files: {', '.join(tex['files']) or '-'}")
    for w in warns:
        print("WARN ", w)
    print(f"INFO  {len(no_loc)} citations have no location yet (backlog):")
    for x in no_loc:
        print("      ", x)
    print(f"INFO  {len(unused)} bib entries never cited: {', '.join(unused) or '-'}")
    for x in oi_lines:
        print(x)
    for f in fails:
        print("FAIL ", f)
    print("RESULT:", "FAIL" if fails else "PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
