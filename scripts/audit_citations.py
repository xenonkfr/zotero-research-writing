#!/usr/bin/env python3
"""Citation audit for one section of a LaTeX paper.

Run from inside a project with research.config.json. Standard library only.

    audit_citations.py rows   [--section NAME] [--json]
    audit_citations.py bib    [--online]
    audit_citations.py fetch  [--text-dir DIR]
    audit_citations.py verify --in FILE
    audit_citations.py report
    audit_citations.py clean

rows    One row per (cited sentence, key) in the audited section: file, line, sentence,
        key and the location recorded in \\cite[loc]{key} or a % [@key, loc] comment.
        Sentences without a cite are listed in the report (not audited); % [own] on a
        sentence's line leaves it out.
bib     Bib entries cited in those rows that lack required fields for their type, or have no row
        (or no identifier) in bib/bib_verification_log.md. --online also looks up each entry's
        exact DOI on api.crossref.org and arXiv id on export.arxiv.org and reports a different
        year, first author or title. Nothing else is sent; without --online nothing is sent.
fetch   For each cited key, the full text of its PDF from Zotero's own full-text index
        (Zotero desktop, localhost:23119), cached in audits/.cache/. --text-dir loads
        <key>.txt files from a folder instead. Text that is mostly (at least half) (cid:N) or
        U+FFFD marks, or that a fixed character shift turns into common English, German,
        French, Spanish, Italian or Dutch words, gets the status "unreadable text" and is not
        cached.
verify  Reads a JSON file of offered quotes and checks each quote against the cached
        source text. A row is "quote", null, or {"quote": "...", "uncovered": ["...", ...]}:
        up to 3 pieces of the cited sentence the quote does not cover, each kept only if its
        words (3 or more; LaTeX commands, cites and math ignored) are a run of whole words of
        the sentence, and shown as the sentence's own words. The list form
        [{"row": ..., "quote": ..., "uncovered": [...]}] is accepted too. A top-level "unread" list
        names the rows (or cite keys) whose agent did not read the whole paper: a rejected quote
        is noted as such, and a row without a quote is "not checked". Any other value gets a
        WARN, and every row without a supporting quote is noted.
report  Writes audits/YYYY-MM-DD.md (never overwrites an existing report), then appends one
        line of counts (no quotes, sentences, keys or titles) to audits-log.md at the project
        root, a file meant to be committed. "audit": {"log": "<path>.md"} moves it (inside the
        project, not under audits/ or .git/); "log": false turns it off.
clean   Deletes audits/.cache/.

The section comes from --section, else "audit": {"section": "..."} in
research.config.json, else "Related Work". Nothing outside audits/ is written except that
one appended line; audits/ gets a .gitignore containing "*" so reports and cached text are
not committed.

Exit codes: 0 ran, 2 could not run.
"""
import argparse
import datetime
import hashlib
import json
import re
import shutil
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_citations import (  # noqa: E402  (also sets stdout to UTF-8)
    CITE, CONFIG_NAME, TEX_INPUT, TEX_OPT, ConfigError, cite_keys, find_root,
    load_config, network_path, safe, split_comment,
)

DEFAULT_SECTION = "Related Work"
AUDIT_LOG_DEFAULT = "audits-log.md"
AUDIT_LOG_HEAD = (
    "# Audit log",
    "",
    "One line per /audit-citations report, written by the script: counts only. The reports stay in audits/, "
    "which is not committed. A line shows that an audit ran, not that anyone read the report. Keep this file "
    "for this log only. Add nothing below the table.",
    "",
    "| Date | Section | Fingerprint | Rows | Papers | No supporting quote | Not checked | No source text "
    "| Quote found | Uncovered rows | Uncited sentences | Bib problems | Report |",
    "|" + " --- |" * 13,
)
ZOTERO = "http://localhost:23119/api"
QUOTE_CAP = 300
MIN_QUOTE_WORDS = 6
MIN_PART_WORDS = 3   # each piece of a quote split with ...
MAX_PARTS = 3
UNVERIFIED_CAP = 80  # an offered quote that is not in the source is shown only in part
MAX_UNCOVERED = 3    # pieces of a sentence a found quote does not cover
PIECE_CAP = 160
WRAP = 160

FOUND = "quote found"
NOT_FOUND = "no supporting quote found"
NO_TEXT = "no source text"
UNREADABLE = "unreadable text"
NOT_CHECKED = "not checked"
UNREAD_NOTE = "the agent did not read the whole paper, so check it by hand"
UNREAD_UNSURE_NOTE = ("an agent did not read a whole paper and which rows that affects was not recorded, "
                      "so check it by hand")
NOT_CHECKED_NOTE = ("no usable answer was recorded for this row: run /audit-citations again or check it "
                    "by hand")

SECTION = re.compile(r"\\section\*?\s*(?:\[[^\]]*\]\s*)?\{((?:[^{}]|\{[^{}]*\})*)\}")
# natbib and biblatex forms too; the checker's TEX_CITE knows only the classic ones.
TEX_CITE = re.compile(r"\\(nocite|[cC]ite[pt]?|citealp|citealt|citeauthor|citeyear|[pP]arencite|[tT]extcite"
                      r"|[aA]utocite|[fF]ootcite|[sS]martcite|supercite)\*?\s*((?:\[[^\]]*\]\s*){0,2})\{([^}]*)\}")
HEADING = re.compile(r"\\(?:sub)+section\*?\s*(?:\[[^\]]*\]\s*)?\{((?:[^{}]|\{[^{}]*\})*)\}|\\paragraph\*?\s*\{[^{}]*\}")
MATH = re.compile(r"(\\[\\$])|\$\$.*?\$\$|\$(?:\\.|[^$\\])*\$|\\\(.*?\\\)|\\\[.*?\\\]"
                  r"|\\begin\{(equation|align|gather|multline|eqnarray)(\*?)\}.*?\\end\{\2\3\}", re.S)  # group 1: \$ or \\, not math
# Commands that make a span non-prose when nothing else is left (a lone \label, a figure's graphics).
NON_PROSE = re.compile(r"\\(?:label|ref|eqref|cref|Cref|autoref|pageref|begin|end|includegraphics)\*?\s*(?:\[[^\]]*\]\s*)?(?:\{[^{}]*\})?")
OWN = re.compile(r"\[\s*own\s*\]", re.I)
BACK_REFERENCE = re.compile(r"\b(?:this|these|those|such|they|their|its|the same|that same|as shown)\b", re.I)
UNCITED_MIN_WORDS = 3
BACK_REFERENCE_WINDOW = 5
ABBREV = {"al", "e.g", "i.e", "fig", "figs", "eq", "eqs", "sec", "secs", "tab", "cf", "vs",
          "resp", "approx", "no", "ref", "refs", "ch", "chap", "app", "et", "ca", "viz"}

# Required fields per entry type. A tuple means any one of the names will do.
REQUIRED = {
    "article": ["author", "title", ("journal", "journaltitle"), ("year", "date")],
    "book": [("author", "editor"), "title", "publisher", ("year", "date")],
    "inbook": [("author", "editor"), "title", ("chapter", "pages"), "publisher", ("year", "date")],
    "incollection": ["author", "title", "booktitle", "publisher", ("year", "date")],
    "inproceedings": ["author", "title", "booktitle", ("year", "date")],
    "conference": ["author", "title", "booktitle", ("year", "date")],
    "proceedings": ["title", ("year", "date")],
    "phdthesis": ["author", "title", ("school", "institution"), ("year", "date")],
    "mastersthesis": ["author", "title", ("school", "institution"), ("year", "date")],
    "thesis": ["author", "title", ("school", "institution"), ("year", "date")],
    "techreport": ["author", "title", "institution", ("year", "date")],
    "report": ["author", "title", "institution", ("year", "date")],
    "manual": ["title"],
    "unpublished": ["author", "title", "note"],
    "online": [("author", "editor"), "title", ("year", "date"), "url"],
    "misc": [],
}
MONTHS = {m: m.capitalize() for m in
          ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")}


class Stop(Exception):
    """The command could not run; the message says why."""


# ---------------------------------------------------------------- project and paths

def project():
    root = find_root(Path.cwd())
    if root is None:
        raise Stop(f"no {CONFIG_NAME} found here or above (run /research-init)")
    try:
        cfg = load_config(root)
    except ConfigError as e:
        raise Stop(str(e))
    raw = json.loads((root / CONFIG_NAME).read_text(encoding="utf-8"))
    audit = raw.get("audit") or {}
    if not isinstance(audit, dict):
        raise Stop(f'{CONFIG_NAME}: "audit" must be an object')
    section = audit.get("section", DEFAULT_SECTION)
    if not isinstance(section, str) or not section.strip():
        raise Stop(f'{CONFIG_NAME}: "audit.section" must be a non-empty string')
    cfg["audit_section"] = section
    cfg["audit_log"] = audit_log_path(root, audit.get("log", AUDIT_LOG_DEFAULT))
    z = raw.get("zotero") or {}
    key = z.get("collection_key", "") if isinstance(z, dict) else ""
    cfg["zotero_collection"] = key.strip() if isinstance(key, str) and re.fullmatch(r"\s*[A-Z0-9]{8}\s*", key) else ""
    return root, cfg


def audit_log_path(root, value):
    """The "audit.log" value as a project-relative path with forward slashes, or "" for off."""
    if value is False:
        return ""
    bad = Stop(f'{CONFIG_NAME}: "audit.log" must be a .md file path inside the project '
               "(not under audits/ or .git/), or false")
    if not isinstance(value, str) or not value:
        raise bad
    # the same checks on every OS; ':' covers drive letters and NTFS alternate data streams,
    # and Windows drops a trailing '.' or space, so "audits./x.md" would land in audits/
    parts = re.split(r"[/\\]", value)
    if (":" in value or any(unicodedata.category(c).startswith("C") for c in value)
            or any(not part or part.endswith((".", " ")) for part in parts)):
        raise bad
    # resolved too: a link may lead into audits/, out of the project or to another kind of file
    try:
        real = root.joinpath(*parts).resolve().relative_to(root.resolve()).parts
    except (OSError, RuntimeError, ValueError):
        raise bad
    for found in (parts, real):
        if not found or found[0].casefold() in ("audits", ".git") or not found[-1].casefold().endswith(".md"):
            raise bad
    return "/".join(parts)


def audits_dir(root):
    d = root / "audits"
    d.mkdir(exist_ok=True)
    ignore = d / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    elif "*" not in ignore.read_text(encoding="utf-8", errors="replace").split():
        print("WARN  audits/.gitignore does not contain a line '*': cached paper text and reports may be committed")
    return d


def cache_dir(root):
    d = audits_dir(root) / ".cache"
    d.mkdir(exist_ok=True)
    return d


def key_file(key):
    """Cache file name for a key; keys may hold characters Windows forbids in names."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16] + ".txt"


def save_json(root, name, data):
    (cache_dir(root) / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def load_json(root, name, step):
    p = root / "audits" / ".cache" / name
    if not p.is_file():
        raise Stop(f"run `{step}` first ({p.relative_to(root).as_posix()} is missing)")
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- tex scanner

def tex_lines(root, path, seen, out, warns):
    """Append (file, line, code, comment) for path in document order, expanding
    \\input and \\include where they occur. Paths outside root are refused."""
    real = path.resolve()
    try:
        rel = real.relative_to(root.resolve()).as_posix()
    except ValueError:
        raise Stop(f"tex file outside the project: {path}")
    if real in seen:
        return
    seen.add(real)
    for n, line in enumerate(real.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
        code, comment = split_comment(line.rstrip("\r"))
        pos = 0
        for m in TEX_INPUT.finditer(code):
            k = m.start()
            while k and code[k - 1] == "\\":
                k -= 1
            if (m.start() - k) % 2:
                continue
            out.append((rel, n, code[pos:m.start()], None))
            pos = m.end()
            name = m.group(1).strip()
            name = name if Path(name).suffix else name + ".tex"
            if network_path(name):
                warns.append(f"{rel}:{n}: \\input of a network path refused: {safe(m.group(1).strip())}")
                continue
            target = next((p for p in (root / name, path.parent / name) if p.is_file()), None)
            if target is None:
                warns.append(f"{rel}:{n}: \\input target not found: {m.group(1).strip()}")
                continue
            try:
                target.resolve().relative_to(root.resolve())
            except ValueError:
                warns.append(f"{rel}:{n}: \\input outside the project refused: {m.group(1).strip()}")
                continue
            out.append((rel, n, "", None))  # a file boundary ends any sentence
            tex_lines(root, target, seen, out, warns)
            out.append((rel, n, "", None))
        out.append((rel, n, code[pos:], comment))


def norm_title(s):
    s = re.sub(r"\\[a-zA-Z]+\*?|~", " ", s).replace("{", "").replace("}", "")
    return " ".join(s.split()).casefold()


def paragraphs(lines):
    """Yield (section, [(file, line, code)], comments) for each paragraph. comments maps a
    stream index to its comment text; a section command or a blank line ends a paragraph."""
    section, buf, comments = None, [], {}

    for i, (f, n, code, com) in enumerate(lines):
        if com is not None:
            comments[i] = com
        m = SECTION.search(code)
        if m:
            if buf:
                yield section, buf
            buf = []
            section = m.group(1)
            code = code[:m.start()] + code[m.end():]
        h = HEADING.search(code)
        if h:  # subsections belong to their section but end the paragraph
            if buf:
                yield section, buf
            buf = []
            code = code[:h.start()] + code[h.end():]
        if not code.strip() and com is None:
            if buf:
                yield section, buf
            buf = []
            continue
        buf.append((i, f, n, code))
    if buf:
        yield section, buf


def mask(text):
    """Same length as text, with math and cite commands blanked so their dots never end a
    sentence."""
    out = list(text)
    for rx in (MATH, TEX_CITE):
        for m in rx.finditer(text):
            if rx is MATH and m.group(1):
                continue
            for k in range(m.start(), m.end()):
                out[k] = "x"
    return "".join(out)


def sentence_spans(text):
    """[(start, end)] of the sentences in a paragraph's text."""
    masked, spans, start = mask(text), [], 0
    for m in re.finditer(r"[.?!]['\")}]*(?=\s|$)", masked):
        end = m.end()
        nxt = re.match(r"\s*(\S)", masked[end:])
        if nxt and not (nxt.group(1).isupper() or nxt.group(1) in "\\(`'\"[" or nxt.group(1).isdigit()):
            continue
        if masked[m.start()] == ".":
            word = re.search(r"([A-Za-z][A-Za-z.]*)$", masked[start:m.start()])
            if word and word.group(1).casefold().rstrip(".") in ABBREV:
                continue
            if word and len(word.group(1)) == 1 and word.group(1).isupper():
                continue  # an initial, as in "A. Smith"
        spans.append((start, end))
        start = end
    if text[start:].strip():
        spans.append((start, len(text)))
    return spans


def comment_loc_map(texts):
    out = {}
    for t in texts:
        for c in CITE.finditer(t):
            for k, loc in cite_keys(c.group(1)):
                if loc and k not in out:
                    out[k] = loc
    return out


def comments_above(lines, i):
    """The comments of the comment-only lines directly above stream line i, nearest first."""
    above, j = [], i - 1
    while j >= 0 and not lines[j][2].strip() and lines[j][3] is not None:
        above.append(lines[j][3])
        j -= 1
    return above


def prose_words(text):
    """The words of a span with cites, math, commands and non-prose commands removed. Math goes
    first, so a display equation's \\begin and \\end are not stripped before it is recognised."""
    t = MATH.sub(lambda m: m.group(0) if m.group(1) else " ", text)
    return re.findall(r"[^\W\d_]+", strip_tex(NON_PROSE.sub(" ", t)))


def note_uncited(lines, text, owners, a, b, last_keys, uncited):
    """Add the span text[a:b], which has no cite, to the uncited list unless it is not prose,
    or its line carries % [own] (then only count it)."""
    words = prose_words(text[a:b])
    if len(words) < UNCITED_MIN_WORDS:
        return
    first = a
    while text[first].isspace():
        first += 1
    last = b - 1
    while text[last].isspace():
        last -= 1
    i0, f, n = owners[first]
    i1 = owners[last][0]
    hidden = any(lines[k][3] and OWN.search(lines[k][3]) for k in range(i0, i1 + 1))
    if not hidden and not text[:first].rsplit("\n", 1)[-1].strip():
        hidden = any(OWN.search(c) for c in comments_above(lines, i0))
    if hidden:
        uncited["own"] += 1
        return
    back = bool(last_keys) and bool(BACK_REFERENCE.search(" ".join(words[:BACK_REFERENCE_WINDOW])))
    uncited["sentences"].append({"file": f, "line": n, "sentence": " ".join(text[a:b].split()),
                                 "after": list(last_keys), "back_reference": back})


def scan_rows(root, cfg, section):
    if not cfg["tex"]:
        raise Stop(f'no tex files configured: add "tex": ["main.tex"] to {CONFIG_NAME}')
    lines, seen, warns = [], set(), []
    for t in cfg["tex"]:
        p = root / t
        if not p.is_file():
            raise Stop(f"tex file missing: {t}")
        tex_lines(root, p, seen, lines, warns)

    want = norm_title(section)
    found_sections, rows, sid = [], [], 0
    uncited = {"sentences": [], "own": 0}
    for sec, buf in paragraphs(lines):
        if sec is not None and norm_title(sec) not in [norm_title(s) for s in found_sections]:
            found_sections.append(sec)
        if sec is None or norm_title(sec) != want:
            continue
        text, owners, last_keys = "", [], []
        for i, f, n, code in buf:
            for _ in range(len(code) + 1):
                owners.append((i, f, n))
            text += code + "\n"
        for a, b in sentence_spans(text):
            sentence = " ".join(text[a:b].split())
            cites = [m for m in TEX_CITE.finditer(text, a, b) if m.group(1) != "nocite"]
            if not cites:
                note_uncited(lines, text, owners, a, b, last_keys, uncited)
                continue
            sid += 1
            last_keys = list(dict.fromkeys(k.strip() for m in cites for k in m.group(3).split(",") if k.strip()))
            for m in cites:
                i0, f, n = owners[m.start()]
                i1 = owners[m.end() - 1][0]
                above = comments_above(lines, i0)
                locs = comment_loc_map(above + [lines[k][3] for k in range(i0, i1 + 1) if lines[k][3]])
                keys = [k.strip() for k in m.group(3).split(",") if k.strip()]
                opts = [o.strip() for o in TEX_OPT.findall(m.group(2))]
                for key in keys:
                    loc = opts[-1] if len(keys) == 1 and opts and opts[-1] else locs.get(key, "")
                    rows.append({"id": f"r{len(rows) + 1}", "sid": f"s{sid}", "file": f, "line": n,
                                 "section": sec, "sentence": sentence, "key": key, "location": loc})
    if not any(norm_title(s) == want for s in found_sections):
        names = ", ".join(f'"{s}"' for s in found_sections) or "none"
        raise Stop(f'section "{section}" not found in the tex files (sections found: {names}). '
                   f'Set "audit": {{"section": "..."}} in {CONFIG_NAME} or pass --section.')
    return rows, warns, uncited


# ---------------------------------------------------------------- bib parser

def _value(s, i, strings):
    """Parse a field value starting at s[i]; returns (text, index after it)."""
    parts = []
    while True:
        while i < len(s) and s[i].isspace():
            i += 1
        if i >= len(s):
            break
        c = s[i]
        if c == "{":
            depth, j = 1, i + 1
            while j < len(s) and depth:
                depth += {"{": 1, "}": -1}.get(s[j], 0) if s[j - 1] != "\\" else 0
                j += 1
            parts.append(s[i + 1:j - 1])
            i = j
        elif c == '"':
            depth, j = 0, i + 1
            while j < len(s) and not (s[j] == '"' and depth == 0 and s[j - 1] != "\\"):
                if s[j - 1] != "\\":
                    depth += {"{": 1, "}": -1}.get(s[j], 0)
                j += 1
            parts.append(s[i + 1:j])
            i = j + 1
        else:
            m = re.match(r"[^\s,#}\)]+", s[i:])
            if not m:
                break
            tok = m.group(0)
            parts.append(tok if tok.isdigit() else strings.get(tok.casefold(), ""))
            i += m.end()
        while i < len(s) and s[i].isspace():
            i += 1
        if i < len(s) and s[i] == "#":
            i += 1
            continue
        break
    return "".join(parts), i


def _body(s, i, close):
    """Index of the bracket closing the entry body that starts at s[i]."""
    depth, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            if depth == 0 and close == "}":
                return j
            depth -= 1
        elif c == ")" and close == ")" and depth == 0:
            return j
        j += 1
    return len(s)


def parse_bib(text):
    """{key: {"type": t, "fields": {name: value}}} for one bib file's text."""
    strings, entries = dict(MONTHS), {}
    for m in re.finditer(r"@\s*(\w+)\s*([{(])", text):
        kind = m.group(1).casefold()
        close = "}" if m.group(2) == "{" else ")"
        end = _body(text, m.end(), close)
        body = text[m.end():end]
        if kind in ("comment", "preamble"):
            continue
        if kind == "string":
            n = re.match(r"\s*([^\s=]+)\s*=", body)
            if n:
                strings[n.group(1).casefold()] = _value(body, n.end(), strings)[0]
            continue
        km = re.match(r"\s*([^,\s]+)\s*,", body)
        if not km:
            continue
        fields, i = {}, km.end()
        while True:
            fm = re.compile(r"\s*([\w:.-]+)\s*=").match(body, i)
            if not fm:
                break
            val, i = _value(body, fm.end(), strings)
            fields[fm.group(1).casefold()] = " ".join(val.split())
            while i < len(body) and body[i] in ", \t\r\n":
                i += 1
        entries.setdefault(km.group(1), {"type": kind, "fields": fields})
    return entries


def missing_fields(entry):
    need = REQUIRED.get(entry["type"])
    if need is None:
        return []
    f = entry["fields"]
    out = []
    for n in need:
        names = n if isinstance(n, tuple) else (n,)
        if not any(f.get(x, "").strip() for x in names):
            out.append(" or ".join(names))
    return out


# A parent's title and identifiers belong to the parent (a proceedings, a book), not to the
# paper: inheriting them would hide a missing title or match the wrong record.
NOT_INHERITED = {"title", "subtitle", "titleaddon", "shorttitle", "doi", "eprint", "eprinttype",
                 "archiveprefix", "eprintclass", "primaryclass", "url", "ids", "crossref", "xdata",
                 "xref", "isbn", "issn", "pages", "note", "howpublished", "addendum"}
TITLE_TO_BOOKTITLE = {"proceedings", "mvproceedings", "book", "mvbook", "collection", "mvcollection",
                      "reference", "mvreference"}


def load_bibs(root, cfg):
    entries = {}
    for b in cfg["bibs"]:
        p = root / b
        if p.is_file():
            for k, v in parse_bib(p.read_text(encoding="utf-8", errors="replace")).items():
                entries.setdefault(k, {**v, "file": b})
    def parents(key):
        f = entries[key]["fields"]
        keys = [f.get("crossref", "").strip()] + [x.strip() for x in f.get("xdata", "").split(",")]
        return [k for k in keys if k in entries and k != key]

    # Fields inherited through crossref / xdata count as present. Parents are resolved before
    # their children (no recursion, so a chain of any length works; a loop stops).
    done = set()
    for start in entries:
        stack, onpath = [start], {start}
        while stack:
            key = stack[-1]
            todo = [p for p in parents(key) if p not in done and p not in onpath]
            if todo:
                stack.append(todo[0])
                onpath.add(todo[0])
                continue
            stack.pop()
            onpath.discard(key)
            if key in done:
                continue
            e = entries[key]
            for pkey in parents(key):
                parent = entries[pkey]
                for name, val in parent["fields"].items():
                    if name not in NOT_INHERITED:
                        e["fields"].setdefault(name, val)
                if parent["type"] in TITLE_TO_BOOKTITLE and "title" in parent["fields"]:
                    e["fields"].setdefault("booktitle", parent["fields"]["title"])
            done.add(key)
    return entries


# ---------------------------------------------------------------- Zotero full text

NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def zget(path, params=None):
    url = ZOTERO + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"Zotero-API-Version": "3"})
    with NO_PROXY.open(req, timeout=30) as r:  # localhost only: never through a system proxy
        return json.loads(r.read().decode("utf-8"))


ARXIV_ID = re.compile(r"(?:arxiv\.org/(?:abs|pdf)/|arXiv:\s*|10\.48550/arXiv\.)(\d{4}\.\d{4,5})", re.I)


def norm_doi(v):
    v = (v or "").strip().casefold()
    v = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", v)
    return v if v.startswith("10.") else ""


def norm_plain_title(t):
    t = re.sub(r"\\[a-zA-Z]+\*?|[{}]", "", t or "")
    return re.sub(r"[\W_]+", " ", t).strip().casefold()


def ids_of_bib(entry):
    """(DOI, arXiv id, title) of a bib entry, each normalised, '' when absent."""
    f = (entry or {}).get("fields", {})
    m = ARXIV_ID.search(" ".join(f.get(x, "") for x in ("eprint", "url", "doi", "note", "howpublished")))
    bare = re.fullmatch(r"(\d{4}\.\d{4,5})(?:v\d+)?", f.get("eprint", "").strip())
    arxiv = m.group(1) if m else (bare.group(1) if bare else "")
    return norm_doi(f.get("doi")), arxiv, norm_plain_title(f.get("title"))


def ids_of_item(d):
    blob = " ".join(str(d.get(x) or "") for x in ("url", "DOI", "extra", "archiveID"))
    m = ARXIV_ID.search(blob)
    return norm_doi(d.get("DOI")), m.group(1) if m else "", norm_plain_title(d.get("title"))


MIN_TITLE_WORDS = 4


def year_of(text):
    m = re.search(r"\b(1[89]\d\d|20\d\d)\b", text or "")
    return m.group(1) if m else ""


NOT_IN_COLLECTION = "not in the project's Zotero collection"


def libraries():
    libs = ["/users/0"]
    try:
        libs += [f"/groups/{g['id']}" for g in zget("/users/0/groups", {"format": "json"})]
    except urllib.error.HTTPError:
        pass
    return libs


def pages(path):
    """Every item from a paged listing such as /users/0/items/top."""
    start = 0
    while True:
        batch = zget(path, {"format": "json", "limit": 100, "start": start})
        yield from batch
        if len(batch) < 100:
            return
        start += 100


def collection_sources(collection):
    """(library, [item listing paths]) for the collection and its subcollections, or None."""
    for lib in libraries():
        try:
            zget(f"{lib}/collections/{collection}", {"format": "json"})
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise
        todo, seen = [collection], []
        while todo:
            c = todo.pop()
            seen.append(c)
            todo += [x["data"]["key"] for x in pages(f"{lib}/collections/{c}/collections")
                     if isinstance(x.get("data"), dict) and x["data"].get("key") not in seen]
        return lib, [f"{lib}/collections/{c}/items/top" for c in seen]
    return None


def match_in(listings, keys, bib):
    """{cite key: (item key, how matched)} among the items of the listings. An item matches by
    its citation key, else by the bib entry's DOI, arXiv id or title (a title needs at least
    four words, and the years must agree when both are known)."""
    index = {"key": {}, "doi": {}, "arxiv": {}, "title": {}}
    for path in listings:
        for it in pages(path):
            d = it.get("data") if isinstance(it, dict) else None
            if not isinstance(d, dict) or not d.get("key"):
                continue
            ck = d.get("citationKey") or ""
            if not ck:
                m = re.search(r"^Citation Key:\s*(\S+)", d.get("extra") or "", re.M)
                ck = m.group(1) if m else ""
            doi, arxiv, title = ids_of_item(d)
            for kind, v in (("key", ck), ("doi", doi), ("arxiv", arxiv), ("title", title)):
                if v:
                    index[kind].setdefault(v, (d["key"], year_of(d.get("date"))))
    found = {}
    for k in keys:
        entry = bib.get(k)
        doi, arxiv, title = ids_of_bib(entry)
        if len(title.split()) < MIN_TITLE_WORDS:
            title = ""
        f = (entry or {}).get("fields", {})
        bib_year = year_of(f.get("year") or f.get("date"))
        for kind, v in (("key", k), ("doi", doi), ("arxiv", arxiv), ("title", title)):
            if not v or v not in index[kind]:
                continue
            item, item_year = index[kind][v]
            if kind == "title" and bib_year and item_year and bib_year != item_year:
                continue
            found[k] = (item, kind)
            break
    return found


def zotero_items(keys, bib, collection=""):
    """{cite key: (library path, item key, how matched)}. With a collection key, only that
    collection and its subcollections are searched. Without one, your own library is
    searched first, then each group library."""
    if collection:
        src = collection_sources(collection)
        if src is None:
            raise Stop(f'the project\'s Zotero collection "{collection}" was not found in Zotero '
                       "(check zotero.collection_key, or run /research-init bind)")
        lib, listings = src
        return {k: (lib, item, how) for k, (item, how) in match_in(listings, keys, bib).items()}
    found = {}
    for lib in libraries():
        todo = [k for k in keys if k not in found]
        if not todo:
            break
        try:
            hits = match_in([f"{lib}/items/top"], todo, bib)
        except urllib.error.HTTPError:
            if lib == "/users/0":
                raise
            continue  # one unreadable group library does not stop the rest
        found.update({k: (lib, item, how) for k, (item, how) in hits.items()})
    return found


def wrap(text):
    """Short lines, so the reading agent's file reader shows every line whole."""
    out = []
    for para in text.split("\n"):
        line = ""
        for w in para.split():
            if line and len(line) + 1 + len(w) > WRAP:
                out.append(line)
                line = w
            else:
                line = f"{line} {w}" if line else w
        out.append(line)
    return "\n".join(out) + "\n"


def zotero_error(e):
    if isinstance(e, urllib.error.HTTPError):
        hint = " (is 'Allow other applications on this computer to communicate with Zotero' on?)" if e.code == 403 else ""
        return f"Zotero local API error {e.code}{hint}"
    return "Zotero not running"


def fetch_zotero(keys, bib, cache, collection=""):
    status = {}
    try:
        items = zotero_items(keys, bib, collection)
    except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return {k: {"status": zotero_error(e)} for k in keys}
    for k in keys:
        if k not in items:
            status[k] = {"status": NOT_IN_COLLECTION if collection else "no Zotero item"}
            continue
        try:
            status[k] = fetch_one(k, items[k], cache)
        except (urllib.error.URLError, OSError, ValueError) as e:
            status[k] = {"status": zotero_error(e)}
        except (KeyError, TypeError, AttributeError):
            status[k] = {"status": "unexpected reply from Zotero"}
    return status


# Unreadable source text (see text_verdict). Fixed constants, not config options.
UNREADABLE_MIN_CHARS = 1000
UNREADABLE_MIN_WORDS = 200
BAD_MARK_SHARE = 0.5
LATIN_MIN_SHARE = 0.5
FUNCTION_WORD_MIN_SHARE = 0.05
SHIFT_MIN_SHARE = 0.15
SHIFT_SAMPLE = 20000
SHIFT_TARGETS = "etaoinsr"
CID = re.compile(r"\(cid:\d+\)")
FUNCTION_WORDS = frozenset((
    "the of and to in is that for with as on by are this be from or an at which we it not can "
    "was were has have its these their our also than but such into between when more each other "
    "der die das und ist nicht mit von zu den des ein eine im auf für sich dem auch als wird werden "
    "le la les et des du une est que dans pour par sur pas qui au aux ce il sont "
    "el los las del en por con para una es se lo "
    "di che per non sono della "
    "het een van dat op niet zijn voor").split())


def function_share(tokens):
    if not tokens:
        return 0.0
    return sum(1 for t in tokens if t.casefold() in FUNCTION_WORDS) / len(tokens)


def text_verdict(text):
    """Name the rule that decided whether a source text is readable (first rule that applies):
    short, marks, non-Latin, few words, common words, shifted, no shift."""
    t = unicodedata.normalize("NFKC", text)
    g = CID.sub("\ufffd", t)
    chars = sum(1 for c in g if not c.isspace())
    if chars < UNREADABLE_MIN_CHARS:
        return "short"
    if g.count("\ufffd") / chars >= BAD_MARK_SHARE:
        return "marks"
    letters = [c for c in CID.sub("", t) if c.isalpha()]
    if letters and sum(1 for c in letters if unicodedata.name(c, "").startswith("LATIN")) / len(letters) < LATIN_MIN_SHARE:
        return "non-Latin"
    tokens = re.findall(r"[^\W\d_]+", CID.sub("", t))
    if len(tokens) < UNREADABLE_MIN_WORDS:
        return "few words"
    if function_share(tokens) >= FUNCTION_WORD_MIN_SHARE:
        return "common words"
    sample = CID.sub("", text)[:SHIFT_SAMPLE]
    freq = {}
    for c in sample:
        if not c.isspace():
            freq[c] = freq.get(c, 0) + 1
    for c in sorted(freq, key=lambda x: -freq[x])[:3]:
        for target in SHIFT_TARGETS:
            k = ord(target) - ord(c)
            if k == 0:
                continue
            moved = "".join(c2 if c2.isspace() or not 0 <= ord(c2) + k <= 0x10FFFF else chr(ord(c2) + k)
                            for c2 in sample)
            if function_share(re.findall(r"[^\W\d_]+", moved)) >= SHIFT_MIN_SHARE:
                return "shifted"
    return "no shift"


def unreadable(text):
    """True when the text is mostly marks or a fixed character shift of readable text."""
    return text_verdict(text) in ("marks", "shifted")


def fetch_one(k, match, cache):
    lib, item, how = match
    pdfs = [c["data"]["key"] for c in zget(f"{lib}/items/{item}/children", {"format": "json"})
            if isinstance(c.get("data"), dict) and c["data"].get("contentType") == "application/pdf"
            and c["data"].get("key")]
    if not pdfs:
        return {"status": "no PDF", "matched": how, "library": lib}
    garbled = False
    for att in pdfs:
        try:
            ft = zget(f"{lib}/items/{att}/fulltext")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise
        content = ft.get("content") or ""
        if not content.strip():
            continue
        if unreadable(content):
            garbled = True
            continue
        (cache / key_file(k)).write_text(wrap(content), encoding="utf-8")
        ip, tp = ft.get("indexedPages"), ft.get("totalPages")
        ic, tc = ft.get("indexedChars"), ft.get("totalChars")
        truncated = bool((ip and tp and ip < tp) or (ic and tc and ic < tc))
        return {"status": "ok", "file": key_file(k), "truncated": truncated,
                "pages": f"{ip} of {tp}" if tp else "", "matched": how, "library": lib}
    return {"status": UNREADABLE if garbled else "no full text", "matched": how, "library": lib}


def fetch_dir(keys, folder, cache):
    status = {}
    for k in keys:
        p = folder / f"{k}.txt"
        if network_path(k) or p.resolve().parent != folder.resolve() or not p.is_file():
            status[k] = {"status": "no text file"}
            continue
        text = p.read_text(encoding="utf-8")
        if unreadable(text):
            status[k] = {"status": UNREADABLE}
            continue
        (cache / key_file(k)).write_text(wrap(text), encoding="utf-8")
        status[k] = {"status": "ok", "file": key_file(k), "truncated": False, "pages": ""}
    return status


# ---------------------------------------------------------------- quote check

QUOTE_MARKS = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2032": "'",
                             "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"', "\u2033": '"',
                             "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-",
                             "\u2212": "-", "\u00ad": None, "\u00a0": " "})


def normalise(text):
    """Text reduced so layout differences do not matter: compatibility forms (ligatures),
    plain quote marks and dashes, line-end hyphenation joined, then all whitespace and
    hyphens dropped and case folded."""
    t = unicodedata.normalize("NFKC", text).translate(QUOTE_MARKS)
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)
    return re.sub(r"[\s-]+", "", t).casefold()


def quote_in(quote, source_norm):
    parts = [p for p in re.split(r"\.\.\.|\u2026|\[\.\.\.\]", quote) if p.strip()]
    if len(parts) > MAX_PARTS or any(len(p.split()) < MIN_PART_WORDS for p in parts):
        return False
    pos = 0
    for p in parts:
        k = source_norm.find(normalise(p), pos)
        if k < 0:
            return False
        pos = k + len(normalise(p))
    return bool(parts)


TEX_COMMAND = re.compile(r"\\[a-zA-Z@]+\*?")
TEX_ESCAPE = re.compile(r"\\([^a-zA-Z@])")


def strip_tex(text):
    """The words of a LaTeX sentence or piece: cite commands, math, commands, braces and ~
    removed; \\% and the like kept as the character; `` and '' made plain quotes."""
    t = MATH.sub(lambda m: "$" if m.group(1) == "\\$" else " ", TEX_CITE.sub(" ", text))  # \\ is a line break
    t = t.replace("``", '"').replace("''", '"')
    t = TEX_ESCAPE.sub(lambda m: " " if m.group(1).isspace() else m.group(1), t)
    t = TEX_COMMAND.sub(" ", t)
    return " ".join(t.replace("{", "").replace("}", "").replace("~", " ").split())


def parse_reply(value):
    """One row of the agent's reply: (quote or None, offered pieces, well formed). A row may be
    a quote string, null, or {"quote": ..., "uncovered": [...]}."""
    if value is None:
        return None, [], True
    if isinstance(value, str):
        return value.strip() or None, [], True
    if isinstance(value, dict):
        q, u = value.get("quote"), value.get("uncovered")
        ok = "quote" in value and (q is None or isinstance(q, str)) and (u is None or isinstance(u, list))
        q = (q.strip() or None) if isinstance(q, str) else None
        return q, (u if isinstance(u, list) else []), ok
    return None, [], False


def has_answer(value):
    """Whether a row's reply holds a readable answer (a quote or null), whatever its
    "uncovered" field holds."""
    if value is None or isinstance(value, str):
        return True
    return isinstance(value, dict) and "quote" in value and isinstance(value["quote"], (str, type(None)))


def _word_keys(text):
    """(tokens, [(key, token index)]) for stripped text; a key ignores case, layout and the
    punctuation around a word. Tokens that are only punctuation get no key."""
    tokens, keys = text.split(), []
    for i, w in enumerate(tokens):
        k = re.sub(r"^\W+|\W+$", "", normalise(w))
        if k:
            keys.append((k, i))
    return tokens, keys


def check_uncovered(sentence, pieces, key=None):
    """Keep the offered pieces that are whole words of the sentence. Returns (kept, not in
    the sentence, dropped for another reason: not text, under 3 words, citing another
    paper, repeated or over the limit). A kept piece is the sentence's own words for
    the matched run (LaTeX stripped), never the text the agent sent."""
    tokens, sent = _word_keys(strip_tex(sentence))
    skeys = [k for k, _ in sent]
    kept, seen, not_in, other = [], set(), 0, 0
    for p in pieces:
        if not isinstance(p, str):
            other += 1
            continue
        if key is not None and any(m.group(1) != "nocite" and key not in [k.strip() for k in m.group(3).split(",")]
                                   for m in TEX_CITE.finditer(p)):
            other += 1  # a piece that cites another paper is about that paper
            continue
        pkeys = [k for k, _ in _word_keys(strip_tex(p))[1]]
        if len(pkeys) < MIN_PART_WORDS:
            other += 1
            continue
        at = next((i for i in range(len(skeys) - len(pkeys) + 1) if skeys[i:i + len(pkeys)] == pkeys), None)
        if at is None:
            not_in += 1
        elif tuple(pkeys) in seen or len(kept) >= MAX_UNCOVERED:
            other += 1
        else:
            seen.add(tuple(pkeys))
            kept.append(" ".join(tokens[sent[at][1]:sent[at + len(pkeys) - 1][1] + 1]))
    return kept, not_in, other


def unread_rows(value, rows):
    """(the ids of the rows an "unread" value names, whether part of it names none).

    A row id in any case or with spaces counts, and a cite key stands for all its rows."""
    if value is None or value is False:
        return set(), False
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return set(), True
    named, unsure = set(), False
    for x in value:
        x = x.strip() if isinstance(x, str) else None
        found = {r["id"] for r in rows if x is not None and (r["id"].lower() == x.lower() or r.get("key") == x)}
        named |= found
        unsure = unsure or not found
    return named, unsure


def check_quotes(rows, status, quotes, cache, unread=(), unsure=False):
    results, texts = {}, {}
    for r in rows:
        st = status.get(r["key"], {"status": "not fetched"})
        value = quotes.get(r["id"])
        q, pieces, _ = parse_reply(value)
        partly = r["id"] in unread or (isinstance(value, dict) and bool(value.get("unread")))
        res = {"quote": q or None, "note": ""}
        if st["status"] != "ok":
            res["result"] = f"{NO_TEXT} ({st['status']})"
        elif r["id"] not in quotes or (not q and (partly or not has_answer(value))):
            res["result"] = NOT_CHECKED
            res["note"] = NOT_CHECKED_NOTE
        elif not q and st.get("truncated"):
            res["result"] = f"{NO_TEXT} (truncated: Zotero indexed {st.get('pages') or 'part'} pages)"
            res["note"] = "no quote in the indexed part"
        elif not q:
            res["result"] = NOT_FOUND
        else:
            if r["key"] not in texts:
                # named from the key, not from fetch.json: a project may come with its own cache folder
                texts[r["key"]] = normalise((cache / key_file(r["key"])).read_text(encoding="utf-8"))
            if len(q.split()) < MIN_QUOTE_WORDS:
                res["result"] = NOT_FOUND
                res["note"] = f"the offered quote has fewer than {MIN_QUOTE_WORDS} words"
            elif quote_in(q, texts[r["key"]]):
                res["result"] = FOUND
            elif st.get("truncated"):
                res["result"] = f"{NO_TEXT} (truncated: Zotero indexed {st.get('pages') or 'part'} pages)"
                res["note"] = "the offered quote is not in the indexed part"
            else:
                res["result"] = NOT_FOUND
                res["note"] = "the offered quote is not in the source"
            if partly and res["result"] != FOUND:
                res["note"] += "; " + UNREAD_NOTE
        if unsure and not partly and res["result"] == NOT_FOUND:
            res["note"] = "; ".join(x for x in (res["note"], UNREAD_UNSURE_NOTE) if x)
        if res["result"] == FOUND and pieces and r.get("sentence"):
            kept, not_in, other = check_uncovered(r["sentence"], pieces, r.get("key"))
            if kept:
                res["uncovered"] = kept
            if not_in:
                res["uncovered_not_in_sentence"] = not_in
            if other:
                res["uncovered_dropped_other"] = other
        results[r["id"]] = res
    return results


# ---------------------------------------------------------------- report

MD_SPECIAL = re.compile(r"([\\`*_\[\]()#|!<>])")


def md(text, cap=None):
    text = " ".join(str(text).split())
    if cap and len(text) > cap:
        text = text[:cap].rstrip() + "\u2026"
    return MD_SPECIAL.sub(r"\\\1", text.replace("&", "&amp;"))


def code(text):
    """Text for inside a code span, where Markdown escapes would show literally."""
    return " ".join(str(text).replace("`", "'").split())


REPORT_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})(?:-(\d+))?\.md")
AUDIT_LINE = re.compile(r'^<!-- audit section=("(?:[^"\\\n]|\\.)*") fingerprint=([0-9a-f]{12})'
                        r'(?: written=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z))? -->$', re.M)


def fingerprint(rows, entries):
    """12 hex digits over the cited sentences (file, text, key, in order) and their bib entries
    (sorted by key, fields sorted by name). Line numbers and line endings do not count."""
    h = hashlib.sha256()

    def add(item):
        h.update(json.dumps(item, ensure_ascii=False).encode("utf-8") + b"\n")

    for r in rows:
        add(["row", r["file"], " ".join(r["sentence"].split()), r["key"], " ".join(r["location"].split())])
    for key in sorted({r["key"] for r in rows}):
        e = entries.get(key)
        add(["bib", key, "missing"] if e is None else
            ["bib", key, e["type"], sorted((n, " ".join(v.split())) for n, v in e["fields"].items())])
    return h.hexdigest()[:12]


def audit_line(section, fp, written):
    """Hidden line a later run reads back; '-' is escaped so the comment cannot be closed early."""
    sec = json.dumps(section, ensure_ascii=False).replace("-", chr(92) + "u002d")
    return f"<!-- audit section={sec} fingerprint={fp} written={written} -->"


def latest_report(root, section):
    """(path, fingerprint) of the newest report for this section that has a fingerprint, or None.
    Reads only. Newest means the latest write time recorded in the report (a time in the future
    does not count), then the latest date in the file name, then the highest -N suffix."""
    d = root / "audits"
    if not d.is_dir():
        return None
    want, best = norm_title(section), None
    soon = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    for p in d.iterdir():
        m = REPORT_NAME.fullmatch(p.name)
        if not m or p.is_symlink() or not p.is_file():
            continue
        try:
            with p.open(encoding="utf-8", errors="replace") as fh:
                head = fh.read(4000)
        except OSError:
            continue
        a = AUDIT_LINE.search(head)
        if not a:
            continue
        try:
            sec = json.loads(a.group(1))
        except ValueError:
            continue
        if not isinstance(sec, str) or norm_title(sec) != want:
            continue
        written = a.group(3) if a.group(3) and a.group(3) <= soon else ""
        rank = (written, m.group(1), int(m.group(2) or 1))  # the write time first: names can be reused
        if best is None or rank > best[0]:
            best = (rank, p, a.group(2))
    return (best[1], best[2]) if best else None


def report_path(root, today):
    d = audits_dir(root)
    p = d / f"{today}.md"
    n = 2
    while p.exists():
        p = d / f"{today}-{n}.md"
        n += 1
    return p


def uncovered_lines(r, res, keys_of):
    """Report lines for the parts of a sentence that a found quote does not cover."""
    out = []
    if res.get("uncovered"):
        pieces = "; ".join(f"\u201c{md(p, PIECE_CAP)}\u201d" for p in res["uncovered"])
        out += ["", f"Not covered by this quote (the model's reading, not a full list): {pieces}."]
        others = sorted({k for k in keys_of.get(r["sid"], []) if k != r["key"]})
        if others:
            names = ", ".join(f"`{code(k)}`" for k in others)
            out += ["", f"This sentence also cites {names}; parts about it may be backed there."]
    notes = []
    if res.get("uncovered_not_in_sentence"):
        notes.append(f"{res['uncovered_not_in_sentence']} offered piece(s) were not in the sentence")
    if res.get("uncovered_dropped_other"):
        notes.append(f"{res['uncovered_dropped_other']} offered piece(s) were dropped (under {MIN_PART_WORDS} words, "
                     f"citing another paper, repeated or over {MAX_UNCOVERED})")
    if notes:
        out += ["", "Pieces: " + "; ".join(notes) + "."]
    return out


def uncited_line(uncited):
    n = len(uncited["sentences"])
    back = sum(1 for u in uncited["sentences"] if u["back_reference"])
    return f"UNCITED sentences={n} back_reference={back} own={uncited['own']}"


def uncited_lines(uncited):
    items = uncited["sentences"]
    back = sum(1 for u in items if u["back_reference"])
    extra = f"; {back} with a back-reference after a cite" if back else ""
    out = ["", f"## Uncited sentences, not audited ({len(items)}{extra})", "",
           "Listed for you to read; nothing here was checked against a source. \"Back-reference after a cite\" "
           "means the sentence has a word such as \"this\", \"they\" or \"such\" in its first five words and "
           "follows a cited sentence in the same paragraph: check whether it states the source's claim (then cite it) or your own. "
           "Write `% [own]` on a sentence's line to leave it, and every other uncited sentence on that line, "
           "out of later lists. Pieces of fewer than three words are not listed; a table's text is listed as raw LaTeX.", ""]
    if not items:
        out.append("None.")
    for u in items:
        where = ("after " + ", ".join(f"`{code(k)}`" for k in u["after"])) if u["after"] else "no earlier cite in the paragraph"
        mark = ", back-reference after a cite" if u["back_reference"] else ""
        out.append(f"- {md(u['file'])}:{u['line']}, {where}{mark}: {md(u['sentence'], 600)}")
    if uncited["own"]:
        out += ["", f"{uncited['own']} sentence(s) marked `% [own]` are not listed."]
    return out


def cell(text, cap=80):
    """User text for one cell of a table row: one line, no control characters, Markdown escaped."""
    text = " ".join(str(text).split())
    return md("".join(c for c in text if not unicodedata.category(c).startswith("C")), cap)


def log_row(meta, rows, counts, flagged, uncited, bib_problems, today, report_rel):
    """The audit log's table row for one report: counts only, nothing from the papers or their text."""
    values = [today, cell(meta["section"]), meta.get("fingerprint") or "-", len(rows), meta["papers"],
              *(counts.get(g, 0) for g in (NOT_FOUND, NOT_CHECKED, NO_TEXT, FOUND)), flagged,
              "-" if uncited is None else len(uncited["sentences"]), bib_problems, report_rel]
    return "| " + " | ".join(str(v) for v in values) + " |"


def append_log(root, rel, row):
    """Append the row in binary, so earlier bytes are never decoded or rewritten.
    Returns None, or why the line was not written."""
    path = root / rel
    try:
        head = last = b""
        try:
            with open(path, "rb") as f:
                head = f.read(65536)
                if head:
                    f.seek(-1, 2)
                    last = f.read(1)
        except FileNotFoundError:
            pass
        if head:
            i = head.find(b"\n")
            end = b"\r\n" if i > 0 and head[i - 1:i] == b"\r" else b"\n"
            start = b"" if last == b"\n" else end
        else:
            end = b"\n"
            start = "".join(line + "\n" for line in AUDIT_LOG_HEAD).encode("utf-8")
        with open(path, "ab") as f:
            f.write(start + row.encode("utf-8") + end)
    except OSError as e:
        return e.strerror or str(e)
    return None


def write_report(root, rows, meta, bib, results, today, status=None, uncited=None):
    order = [NOT_FOUND, NOT_CHECKED, NO_TEXT, FOUND]
    group = {g: [] for g in order}
    for r in rows:
        res = results.get(r["id"], {"result": NOT_CHECKED, "quote": None, "note": NOT_CHECKED_NOTE})
        g = next(g for g in order if res["result"].startswith(g))
        group[g].append((r, res))
    group[FOUND].sort(key=lambda x: not x[1].get("uncovered"))  # stable: flagged rows first
    flagged = sum(1 for _, res in group[FOUND] if res.get("uncovered"))
    keys_of = {}
    for r in rows:
        keys_of.setdefault(r["sid"], []).append(r["key"])
    out = [f"# Citation audit, {today}", "",
           f"Section: {md(meta['section'])}. Cited sentences: {meta['sentences']}. "
           f"Rows: {len(rows)}. Papers: {meta['papers']}.", ""]
    fp = meta.get("fingerprint")
    if fp:
        out += [f"Fingerprint: `{fp}` (changes when a cited sentence or its bib entry changes).", "",
                audit_line(meta["section"], fp, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")), ""]
    out += ["> **Read this first.** `quote found` means the source contains the quoted words. It does "
           "not mean the source supports the sentence: read each quote against its sentence. The "
           "audit does not detect selective citing (a source that qualifies the quote elsewhere). "
           "One quote may back only one of several claims in a sentence; check every claim. "
           "Quotes were proposed by a model and checked by a script against the PDF's indexed text.",
           "", f"## Bib entry problems ({sum(1 for b in bib if b.get('kind', 'fields') in BIB_KINDS)})", ""]
    kinds = [("fields", "Missing from the bib or missing required fields"),
             ("log", "No row, or no identifier, in bib/bib\\_verification\\_log.md: check where the entry came from"),
             ("doi", "DOI not in Crossref: check that the DOI opens (one registered elsewhere, e.g. DataCite, is fine)"),
             ("online", "Different from the Crossref or arXiv record (`--online`)"),
             ("unchecked", "Not checked online (not counted)")]
    for kind, title in kinds:
        these = [b for b in bib if b.get("kind", "fields") == kind]
        if these:
            out += [f"{title}:", ""]
            out += [f"- `{code(b['key'])}` ({md(b['type'])}, {md(b['file'])}): {md(b['problem'])}" for b in these]
            out.append("")
    notes = [b for b in bib if b.get("kind") == "note"]
    if notes:
        out += ["Notes (not counted):", ""] + [f"- {md(b['problem'])}" for b in notes] + [""]
    if not bib:
        out.append("None.")
    titles = {NOT_FOUND: "No supporting quote found", NOT_CHECKED: "Not checked", NO_TEXT: "No source text", FOUND: "Quote found"}
    for g in order:
        if g == NOT_CHECKED and not group[g]:
            continue
        extra = f"; {flagged} with parts the quote does not cover" if g == FOUND and flagged else ""
        out += ["", f"## {titles[g]} ({len(group[g])}{extra})", ""]
        if not group[g]:
            out.append("None.")
        for r, res in group[g]:
            loc = f", recorded location: {md(r['location'])}" if r["location"] else ", no recorded location"
            out += [f"### {r['id']} · {md(r['file'])}:{r['line']}, `{code(r['key'])}`{loc}", "",
                    f"Sentence ({r['sid']}): {md(r['sentence'], 600)}", "",
                    f"Result: {md(res['result'])}" + (f"; {md(res['note'])}." if res["note"] else ".")]
            note = source_note((status or {}).get(r["key"], {})).strip()
            if note:
                out += ["", f"Source: Zotero item {md(note.strip('()'))}. Check that it is the cited paper."]
            if res["quote"]:
                if g == FOUND:
                    out += ["", f"> Quote: \u201c{md(res['quote'], QUOTE_CAP)}\u201d"]
                else:
                    out += ["", f"> Offered quote (not verified): \u201c{md(res['quote'], UNVERIFIED_CAP)}\u201d"]
            out += uncovered_lines(r, res, keys_of)
            out.append("")
    if uncited and (uncited["sentences"] or uncited["own"]):
        out += uncited_lines(uncited)
    result_of = {r["id"]: res["result"] for g in order for r, res in group[g]}
    out += ["", f"## Index in paper order ({len(rows)})", "", "| Row | Place | Key | Result |", "| --- | --- | --- | --- |"]
    out += [f"| {r['id']} | {md(r['file'])}:{r['line']} | {md(r['key'])} | {md(result_of[r['id']])} |" for r in rows]
    p = report_path(root, today)
    p.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    return p, {g: len(v) for g, v in group.items()}, flagged


# ---------------------------------------------------------------- commands

def cmd_rows(args, root, cfg):
    section = args.section or cfg["audit_section"]
    rows, warns, uncited = scan_rows(root, cfg, section)
    papers = sorted({r["key"] for r in rows})
    meta = {"section": section, "sentences": len({r["sid"] for r in rows}), "papers": len(papers),
            "fingerprint": fingerprint(rows, load_bibs(root, cfg))}
    prev = latest_report(root, section)
    save_json(root, "rows.json", {"meta": meta, "rows": rows, "uncited": uncited})
    for w in warns:
        print("WARN  " + w)
    same = prev and {"report": prev[0].relative_to(root).as_posix(), "same": prev[1] == meta["fingerprint"]}
    if args.json:
        print(json.dumps({"meta": meta, "rows": rows, "uncited": uncited, "previous": same or None}, ensure_ascii=False, indent=1))
        return
    if same:
        print(f"{'SAME' if same['same'] else 'CHANGED'}  report={same['report']}")
    for r in rows:
        print(f"{r['id']}\t{r['file']}:{r['line']}\t{r['key']}\t{r['location'] or '-'}\t{r['sentence']}")
    print(uncited_line(uncited))
    print(f'COUNT section="{section}" sentences={meta["sentences"]} rows={len(rows)} papers={len(papers)}')


LOG_PATH = "bib/bib_verification_log.md"


def split_row(line):
    """Cells of a Markdown table row; '\\|' stays inside a cell."""
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    cells = re.split(r"(?<!\\)\|", s)
    return [c.strip().replace("\\|", "|") for c in cells]


def log_key(cell):
    m = re.fullmatch(r"\[([^\]]+)\]\([^)]*\)", cell)
    return (m.group(1) if m else cell).strip().strip("`").strip()


def read_log(root):
    """{key: identifier} from every table in the verification log with Key and Identifier
    columns, or None when there is no log."""
    p = root / LOG_PATH
    if not p.is_file():
        return None
    out, cols = {}, None
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            cols = None
            continue
        cells = split_row(line)
        low = [c.casefold() for c in cells]
        if "key" in low and any("identifier" in c for c in low):
            cols = (low.index("key"), next(i for i, c in enumerate(low) if "identifier" in c))
            continue
        if cols is None or all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        k = log_key(cells[cols[0]]) if cols[0] < len(cells) else ""
        if k:
            ident = cells[cols[1]].strip() if cols[1] < len(cells) else ""
            out[k] = "" if ident.casefold() in ("-", "\u2013", "\u2014", "n/a", "na", "none", "tbd", "?") else ident
    return out


# ---------------------------------------------------------------- online checks (--online)

def plugin_version():
    try:
        v = json.loads((Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json")
                       .read_text(encoding="utf-8")).get("version")
        return v if isinstance(v, str) and re.fullmatch(r"[0-9A-Za-z.+-]{1,32}", v) else "unknown"
    except (OSError, ValueError):
        return "unknown"


USER_AGENT = f"zotero-research-writing/{plugin_version()} (+https://github.com/xenonkfr/zotero-research-writing)"
CROSSREF = "https://api.crossref.org/works/"
ARXIV_API = "https://export.arxiv.org/api/query"
ONLINE_BUDGET = 90.0
REQUEST_TIMEOUT = 20
MAX_BODY = 5 * 1024 * 1024
ARXIV_BATCH = 50
SHOW_CAP = 120
LETTERS = {"\u00df": "ss", "\u00f8": "o", "\u0142": "l", "\u00e6": "ae", "\u0153": "oe", "\u0111": "d",
           "\u00f0": "d", "\u00fe": "th", "\u0131": "i"}
TEX_LETTERS = {"ss": "ss", "o": "o", "O": "o", "l": "l", "L": "l", "ae": "ae", "AE": "ae", "oe": "oe",
               "OE": "oe", "aa": "a", "AA": "a", "i": "i", "j": "j"}


def fold(text):
    """Lower-case ASCII words: LaTeX accents and special letters and Unicode accents removed."""
    t = re.sub(r"\\(?:[`'^\"~=.]|[uvHtcdbkr](?![A-Za-z]))\s*\{?\s*([A-Za-z])\s*\}?", r"\1", (text or "")[:2000])
    t = re.sub(r"\\(ss|ae|AE|oe|OE|aa|AA|o|O|l|L|i|j)(?![A-Za-z])", lambda m: TEX_LETTERS[m.group(1)], t)
    t = re.sub(r"\\[a-zA-Z]+\*?", " ", t).replace("{", "").replace("}", "")
    t = "".join(LETTERS.get(c, c) for c in t.casefold())
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", t)


def shown(text):
    """Fetched text as data: control characters removed, one line, capped."""
    t = " ".join("".join(c if c.isprintable() else " " for c in str(text or "")).split())
    return t if len(t) <= SHOW_CAP else t[:SHOW_CAP].rstrip() + "\u2026"


def bib_doi(entry):
    raw = re.sub(r"\\([_&%#$])", r"\1", entry["fields"].get("doi", "")).replace("{", "").replace("}", "")
    return norm_doi(raw)


def first_author(entry):
    """(name, is_organisation) of the bib entry's first author, ('', False) if none."""
    a = entry["fields"].get("author", "").strip()
    if not a:
        return "", False
    first = re.split(r"\s+and\s+", a, maxsplit=1)[0].strip()
    org = first.startswith("{") and first.endswith("}") and first.count("{") == 1
    return first, org


class Blocked(Exception):
    pass


class SameHostRedirects(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to the same scheme, host and port, so a lookup never goes anywhere else."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        def where(u):
            p = urllib.parse.urlsplit(u)
            return p.scheme, p.hostname, p.port
        if where(newurl) != where(req.full_url):
            raise urllib.error.HTTPError(newurl, code, "redirect to another host", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_get(url, accept):
    """The body of one GET, at most MAX_BODY bytes, read within twice the request timeout."""
    import time
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    start, chunks, size = time.monotonic(), [], 0
    with urllib.request.build_opener(SameHostRedirects).open(req, timeout=REQUEST_TIMEOUT) as r:
        read = getattr(r, "read1", r.read)  # read1 returns what has arrived, so a slow server can't stall a read
        while True:
            chunk = read(65536)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if size > MAX_BODY:
                raise ValueError("response too large")
            if time.monotonic() - start > 2 * REQUEST_TIMEOUT:
                raise ValueError("answer too slow")
    return b"".join(chunks)


def plain(text):
    """Crossref title text without HTML or MathML tags and entities (CO<sub>2</sub> -> CO2)."""
    import html
    return html.unescape(re.sub(r"<[^>]*>", "", text or ""))


def crossref_record(doi):
    if ".." in urllib.parse.unquote(doi).split("/"):
        return {"kind": "doi", "error": "DOI has a '..' part: check it"}
    try:
        data = json.loads(http_get(CROSSREF + urllib.parse.quote(urllib.parse.unquote(doi), safe="/"), "application/json"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"kind": "doi", "error": f"not in Crossref: check that https://doi.org/{doi} opens "
                                            "(a DOI registered elsewhere, e.g. DataCite, is fine)"}
        if e.code in (403, 429, 503):
            raise Blocked(f"Crossref refused (HTTP {e.code}); try later or from another network")
        return {"error": f"could not check (HTTP {e.code})"}
    msg = data.get("message") if isinstance(data, dict) else None
    if not isinstance(msg, dict):
        return {"error": "could not check (unexpected answer)"}

    def first(v):
        return plain(v[0]) if isinstance(v, list) and v and isinstance(v[0], str) else ""

    def year(k):
        parts = (msg.get(k) or {}).get("date-parts") if isinstance(msg.get(k), dict) else None
        ok = isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0] and isinstance(parts[0][0], int)
        return str(parts[0][0]) if ok else ""
    dates = {k: year(k) for k in ("issued", "published-print", "published-online", "published")}
    authors = msg.get("author") if isinstance(msg.get("author"), list) else []
    a0 = authors[0] if authors and isinstance(authors[0], dict) else {}
    return {"source": f"Crossref, doi {doi}", "title": first(msg.get("title")),
            "subtitle": first(msg.get("subtitle")), "family": a0.get("family") if isinstance(a0.get("family"), str) else "",
            "years": {y for y in dates.values() if y},
            "online_only": bool(dates["published-online"]) and not dates["published-print"]}



ATOM = "{http://www.w3.org/2005/Atom}"


NAME_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def family_of(name):
    """The family name in an arXiv author string ("John Smith Jr." -> "Smith")."""
    words = name.replace(",", " ").split()
    while len(words) > 1 and words[-1].strip(".").casefold() in NAME_SUFFIXES:
        words.pop()
    return words[-1] if words else ""


def arxiv_records(ids):
    """{id: record} for one batch of arXiv ids (versions dropped)."""
    import xml.etree.ElementTree as ET
    q = urllib.parse.urlencode({"id_list": ",".join(ids), "max_results": str(len(ids))})
    try:
        body = http_get(f"{ARXIV_API}?{q}", "application/atom+xml")
    except urllib.error.HTTPError as e:
        if e.code in (403, 429, 503):
            raise Blocked(f"arXiv refused (HTTP {e.code}); try later or from another network")
        return {i: {"error": f"could not check (HTTP {e.code})"} for i in ids}
    if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
        return {i: {"error": "could not check (unexpected answer)"} for i in ids}
    try:
        feed = ET.fromstring(body)
    except ET.ParseError:
        return {i: {"error": "could not check (unexpected answer)"} for i in ids}
    out = {}
    for e in feed.findall(ATOM + "entry"):
        m = re.search(r"(\d{4}\.\d{4,5})(v\d+)?$", (e.findtext(ATOM + "id") or "").strip())
        title = " ".join((e.findtext(ATOM + "title") or "").split())
        if not m or title == "Error":
            continue
        name = (e.find(ATOM + "author/" + ATOM + "name") is not None and e.findtext(ATOM + "author/" + ATOM + "name")) or ""
        out[m.group(1)] = {"source": f"arXiv {m.group(1)}", "title": title, "subtitle": "",
                           "family": family_of(name),
                           "years": {y for y in [year_of(e.findtext(ATOM + "published") or "")] if y}}
    return {i: out.get(i, {"error": "could not check (arXiv returned no record for this id)"}) for i in ids}


TITLE_STOP = {"the", "of", "and", "for", "in", "on", "an", "to", "with", "by", "from", "at", "via", "as", "or",
              "its", "into", "towards", "toward", "using", "is", "are", "be"}


def title_terms(text):
    """Folded title words without one-letter words and small words like 'the' or 'of'."""
    return [w for w in fold(text) if len(w) > 1 and w not in TITLE_STOP]


def term_key(w):
    """'Models'/'Model' and 'optimisation'/'optimization' compare equal: plural s dropped, first 6 letters."""
    w = w[:-1] if len(w) > 3 and w.endswith("s") else w
    return w[:6]


def missing_terms(words, other_text):
    """Words not found in the other title, even inside it with the spaces removed (CO2, Longterm, 3D)."""
    keys = {term_key(w) for w in title_terms(other_text)}
    joined = "".join(fold(other_text))
    return [w for w in words if term_key(w) not in keys and w not in joined]


def title_match(bib_title, rec):
    """False when the bib title has 2 or more words the record's title and subtitle lack, or the
    record's main title (before any colon) has 2 or more words the bib title lacks."""
    b = title_terms(bib_title)
    if not b or not rec["title"]:
        return True
    if len(missing_terms(b, f"{rec['title']} {rec['subtitle']}")) >= 2:
        return False
    main = rec["title"].split(":", 1)[0]
    return len(missing_terms(title_terms(main), bib_title)) < 2



def compare(entry, rec, via_arxiv_bib):
    """Problems (strings) between a bib entry and a fetched record."""
    f, probs = entry["fields"], []
    year = year_of(f.get("year", "")) or year_of(f.get("date", ""))
    if year and rec["years"] and year not in rec["years"]:
        note = " (preprint vs published year?)" if via_arxiv_bib or rec["source"].startswith("arXiv") else ""
        if rec.get("online_only"):
            note += " (the record has only an online date; the issue year may be later)"
        probs.append(f"year {year}, record says {', '.join(sorted(rec['years']))}{note}")
    name, org = first_author(entry)
    fam = fold(rec["family"])
    long_fam = {t for t in fam if len(t) > 1}  # one-letter words alone prove nothing either way
    if name and not org and long_fam and not long_fam & set(fold(name)):
        probs.append(f"first author \u201c{shown(name)}\u201d, record says \u201c{shown(rec['family'])}\u201d")
    if not title_match(f.get("title", ""), rec):
        full = rec["title"] + (f": {rec['subtitle']}" if rec["subtitle"] else "")
        probs.append(f"title \u201c{shown(f.get('title', ''))}\u201d, record says \u201c{shown(full)}\u201d")
    return probs


def online_checks(keys, entries, clock=None, sleep=None):
    """[(key, kind, problem)] for cited entries with a DOI or arXiv id, and the number of ids
    sent. kind is "online" (differs from the record), "doi" (not in Crossref) or "unchecked"."""
    import time
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    start, found = clock(), []
    crossref, arxiv = [], []
    for k in keys:
        e = entries.get(k)
        if e is None:
            continue
        doi, ax, _ = ids_of_bib(e)
        doi = bib_doi(e) or doi
        m = re.fullmatch(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})(?:v\d+)?", doi)
        if m:
            arxiv.append((k, m.group(1)))
        elif doi:
            crossref.append((k, doi))
        elif ax:
            arxiv.append((k, ax))
        elif re.search(r"arxiv", " ".join(e["fields"].get(x, "") for x in ("eprint", "archiveprefix", "eprinttype", "url", "journal")), re.I):
            found.append((k, "unchecked", "could not check (old-style or unrecognised arXiv id; only ids like 2101.12345 are looked up)"))

    def result(k, rec, via_arxiv_bib):
        if "error" in rec:
            return [(k, rec.get("kind", "unchecked"), rec["error"])]
        return [(k, "online", f"{rec['source']}: {p}") for p in compare(entries[k], rec, via_arxiv_bib)]

    def over(stopped):
        return stopped or ("time limit" if clock() - start > ONLINE_BUDGET else None)

    stopped, done, sent_cr, sent_ax = None, {}, set(), set()
    for k, doi in crossref:
        if doi in done:
            found += result(k, done[doi], bool(ids_of_bib(entries[k])[1]))
            continue
        stopped = over(stopped)
        if not stopped and sent_cr:
            sleep(0.25)  # Crossref's public pool: 5 lookups a second, one at a time
            stopped = over(stopped)
        if stopped:
            found.append((k, "unchecked", f"could not check ({stopped})"))
            continue
        if ".." in urllib.parse.unquote(doi).split("/"):
            found.append((k, "doi", "DOI has a '..' part: check it"))
            continue
        sent_cr.add(doi)
        try:
            rec = crossref_record(doi)
        except Blocked as e:
            stopped = str(e)
            found.append((k, "unchecked", f"could not check ({stopped})"))
            continue
        except Exception as e:  # any network or parsing failure: one entry not checked, the rest go on
            rec = {"error": f"could not check ({shown(getattr(e, 'reason', e) or type(e).__name__)})"}
        done[doi] = rec
        found += result(k, rec, bool(ids_of_bib(entries[k])[1]))
    stopped = over(None)
    keys_of = {}
    for k, a in arxiv:
        keys_of.setdefault(a, []).append(k)
    ids = sorted(keys_of)  # each arXiv id asked once, even when cited under several keys
    for b in range(0, len(ids), ARXIV_BATCH):
        batch = ids[b:b + ARXIV_BATCH]
        stopped = over(stopped)
        if not stopped and (b or sent_cr):
            sleep(3)  # arXiv: one request every three seconds
            stopped = over(stopped)
        if stopped:
            found += [(k, "unchecked", f"could not check ({stopped})") for a in batch for k in keys_of[a]]
            continue
        sent_ax.update(batch)
        try:
            recs = arxiv_records(batch)
        except Blocked as e:
            stopped = str(e)
            found += [(k, "unchecked", f"could not check ({stopped})") for a in batch for k in keys_of[a]]
            continue
        except Exception as e:  # any network or parsing failure: this batch not checked, the rest go on
            recs = {a: {"error": f"could not check ({shown(getattr(e, 'reason', e) or type(e).__name__)})"} for a in batch}
        for a in batch:
            for k in keys_of[a]:
                found += result(k, recs[a], True)
    return found, len(sent_cr) + len(sent_ax), len(sent_cr), len(sent_ax)



BIB_KINDS = ("fields", "log", "doi", "online")  # counted; "unchecked" and "note" are shown but not counted


def cmd_bib(args, root, cfg):
    rows = load_json(root, "rows.json", "rows")["rows"]
    entries = load_bibs(root, cfg)
    keys = sorted({r["key"] for r in rows})
    problems = []

    def add(key, kind, problem):
        e = entries.get(key)
        problems.append({"key": key, "type": "@" + e["type"] if e else "-", "file": e["file"] if e else "-",
                         "kind": kind, "problem": problem})

    for key in keys:
        e = entries.get(key)
        if e is None:
            add(key, "fields", "not in any configured bib file")
            continue
        miss = missing_fields(e)
        if miss:
            add(key, "fields", "missing " + ", ".join(miss))
    log = read_log(root)
    if log is None:
        print(f"WARN  no {LOG_PATH}: cannot check where the cited entries came from")
        add("-", "note", f"no {LOG_PATH}: where the cited entries came from was not checked")
    else:
        log = {k.casefold(): v for k, v in log.items()}  # bib keys are case-insensitive
        by_cf = {k.casefold(): k for k in entries}
        logged_files = {entries[by_cf[k]]["file"] for k in log if k in by_cf}
        unlogged = {}
        for key in keys:
            e = entries.get(key)
            if e is None:
                continue
            if e["file"] not in logged_files:
                unlogged.setdefault(e["file"], []).append(key)
            elif key.casefold() not in log:
                add(key, "log", f"no row in {LOG_PATH}")
            elif not log[key.casefold()]:
                add(key, "log", f"its row in {LOG_PATH} has no identifier")
        for f, ks in sorted(unlogged.items()):
            print(f"WARN  {f}: none of its entries is in {LOG_PATH}, so its {len(ks)} cited entries were not checked against the log")
            add("-", "note", f"{f}: none of its entries is in {LOG_PATH}; its {len(ks)} cited entries have no log row "
                             "(origin unknown; --online checks them against Crossref and arXiv)")
    if args.online:
        found, sent, n_cr, n_ax = online_checks(keys, entries)
        for key, kind, problem in found:
            add(key, kind, problem)
        print(f"ONLINE sent {n_cr} DOI(s) to api.crossref.org and {n_ax} arXiv id(s) to export.arxiv.org")
    save_json(root, "bib.json", problems)
    for p in problems:
        if p["kind"] == "note":
            print(f"NOTE  {p['problem']}")
        else:
            print(f"BIB   {p['key']} ({p['type']}, {p['file']}): {p['problem']}")
    n = {k: sum(1 for p in problems if p["kind"] == k) for k in BIB_KINDS + ("unchecked",)}
    counted = sum(n[k] for k in BIB_KINDS)
    print(f"COUNT bib_problems={counted} fields={n['fields']} log={n['log']} "
          + (f"doi={n['doi']} online={n['online']} unchecked={n['unchecked']}" if args.online else "online=off"))



def source_note(s):
    """'(matched by doi)', '(from group library 123)' or both, for anything but a citation-key
    match in your own library."""
    parts = []
    if s.get("matched") and s["matched"] != "key":
        parts.append(f"matched by {s['matched']}")
    lib = s.get("library", "")
    if lib.startswith("/groups/"):
        parts.append(f"from group library {lib.split('/')[-1]}")
    return f"\t({', '.join(parts)})" if parts else ""


def cmd_fetch(args, root, cfg):
    rows = load_json(root, "rows.json", "rows")["rows"]
    keys = sorted({r["key"] for r in rows})
    cache = cache_dir(root)
    if args.text_dir:
        folder = Path(args.text_dir)
        folder = folder if folder.is_absolute() else Path.cwd() / folder
        if not folder.is_dir():
            raise Stop(f"--text-dir is not a folder: {args.text_dir}")
        status = fetch_dir(keys, folder, cache)
    else:
        collection = cfg["zotero_collection"]
        if not collection:
            print("WARN  no zotero.collection_key in research.config.json: searching your whole Zotero "
                  "library and group libraries (run /research-init bind to tie the project to a collection)")
        status = fetch_zotero(keys, load_bibs(root, cfg), cache, collection)
    save_json(root, "fetch.json", status)
    for k in keys:
        s = status[k]
        extra = " (truncated: Zotero indexed " + s["pages"] + " pages)" if s.get("truncated") else ""
        path = f"\taudits/.cache/{s['file']}" if s["status"] == "ok" else ""
        path += source_note(s)
        print(f"TEXT  {k}\t{s['status']}{extra}{path}")
    ok = sum(1 for s in status.values() if s["status"] == "ok")
    print(f"COUNT papers={len(keys)} with_text={ok}")


ROW_ID_CAP, UNKNOWN_SHOWN = 20, 10


def cmd_verify(args, root, cfg):
    rows = load_json(root, "rows.json", "rows")["rows"]
    status = load_json(root, "fetch.json", "fetch")
    p = Path(args.infile)
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise Stop(f"cannot read quotes from {args.infile}: {e}")
    if isinstance(data, list):
        data = {str(d.get("row")): ({x: d[x] for x in ("quote", "uncovered", "unread") if x in d}
                                    if "uncovered" in d or "unread" in d or "quote" not in d else d["quote"])
                for d in data if isinstance(d, dict) and d.get("row") is not None}
    if not isinstance(data, dict):
        raise Stop('quotes file must be a JSON object {"<row id>": "quote", null or {"quote": ..., "uncovered": [...]}}')
    unread, unsure = unread_rows(data.pop("unread", None), rows)
    known = {r["id"] for r in rows}
    data = {str(k): v for k, v in data.items()}
    unknown = sorted(k for k in data if k not in known)
    results = check_quotes(rows, status, data, root / "audits" / ".cache", unread, unsure)
    save_json(root, "verify.json", results)
    if unsure:
        print('WARN  "unread" in the quotes file does not say which rows were not read in full. Write it as a list '
              'of row ids, e.g. "unread": ["r4", "r7"], and run verify again. Until then every row without a '
              "supporting quote is noted.")
    for w in unknown[:UNKNOWN_SHOWN]:  # ids come from the agent's reply: capped and escaped
        print(f"WARN  quote for unknown row {ascii(w[:ROW_ID_CAP])}{'...' if len(w) > ROW_ID_CAP else ''} ignored")
    if len(unknown) > UNKNOWN_SHOWN:
        print(f"WARN  quotes for {len(unknown) - UNKNOWN_SHOWN} more unknown rows ignored")
    for r in rows:
        value = data.get(r["id"])
        ok = parse_reply(value)[2]
        if not ok:
            what = ("its list of uncovered pieces was ignored" if has_answer(value)
                    else "no answer could be read from it, so the row is reported as not checked")
            print(f"WARN  reply for row {r['id']} is malformed (want a quote, null or {{\"quote\": ..., \"uncovered\": [...]}}); "
                  + what)
    for r in rows:
        print(f"{r['id']}\t{r['key']}\t{results[r['id']]['result']}")
    counts = {}
    for res in results.values():
        g = next((g for g in (NOT_FOUND, NOT_CHECKED, NO_TEXT, FOUND) if res["result"].startswith(g)), res["result"])
        counts[g] = counts.get(g, 0) + 1
    flagged = sum(1 for res in results.values() if res.get("uncovered"))
    print("COUNT " + " ".join(f'"{g}"={counts.get(g, 0)}' for g in (NOT_FOUND, NOT_CHECKED, NO_TEXT, FOUND))
          + f" uncovered_rows={flagged}")


def cmd_report(args, root, cfg):
    data = load_json(root, "rows.json", "rows")
    bib = load_json(root, "bib.json", "bib")
    results = load_json(root, "verify.json", "verify")
    status = load_json(root, "fetch.json", "fetch")
    today = args.date or datetime.date.today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", today):
        raise Stop("--date must be YYYY-MM-DD")
    p, counts, flagged = write_report(root, data["rows"], data["meta"], bib, results, today, status,
                                       data.get("uncited"))
    report_rel = p.relative_to(root).as_posix()
    bib_problems = sum(1 for b in bib if b.get("kind", "fields") in BIB_KINDS)
    print(f"REPORT {report_rel}")
    if data.get("uncited") is not None:
        print(uncited_line(data["uncited"]))
    print("COUNT " + " ".join(f'"{g}"={n}' for g, n in counts.items()) + f" bib_problems={bib_problems}"
          + f" uncovered_rows={flagged}")
    rel = cfg["audit_log"]
    if rel:
        why = append_log(root, rel, log_row(data["meta"], data["rows"], counts, flagged, data.get("uncited"),
                                            bib_problems, today, report_rel))
        print(f"WARN  audit log not written ({rel}): {why}" if why else f"LOG {rel}")


def cmd_clean(args, root, cfg):
    d = root / "audits" / ".cache"
    if d.is_dir():
        shutil.rmtree(d)
    print("CLEAN audits/.cache removed")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="audit_citations.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("rows")
    p.add_argument("--section")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("bib")
    p.add_argument("--online", action="store_true")
    p = sub.add_parser("fetch")
    p.add_argument("--text-dir")
    p = sub.add_parser("verify")
    p.add_argument("--in", dest="infile", required=True)
    p = sub.add_parser("report")
    p.add_argument("--date", help=argparse.SUPPRESS)
    sub.add_parser("clean")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        root, cfg = project()
        {"rows": cmd_rows, "bib": cmd_bib, "fetch": cmd_fetch, "verify": cmd_verify,
         "report": cmd_report, "clean": cmd_clean}[args.cmd](args, root, cfg)
    except Stop as e:
        print(f"STOP  {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
