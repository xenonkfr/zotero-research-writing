"""Check that every claim in the planning docs is traceable to a bib entry.

Usage: python check_citations.py [--root DIR] [--json]
The project root is the nearest directory (from --root or cwd, walking up)
that holds research.config.json. Exit code 1 if any FAIL (2 for a bad
command line, including an unknown option). --json prints one JSON object
instead of the text report. Stdlib only.
The checker reads only the files listed in the config (docs, bibs, tex) and
the files those tex files \\input or \\include, plus the open-items register
(open_items) and, when "codebook" is set, the codebook and the first line of each
.csv under sources.data; checks/ is never read unless someone lists it.
With a figures manifest (figures_manifest, default figures/manifest.md, read only
when the file exists) it also reads that manifest, the bytes of the scripts and data
files the manifest names (hashed, never parsed or run) and the listed rows of the
results file; see "Figures" below. With "numbers" set it also reads the numbers in the
tex files and the results file, and checks that the files named on its Source lines
exist (never opened); see "Numbers" below.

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
                        missing is a WARN. Their contents are not read, except that
                        with "codebook" set the first line of each .csv under
                        sources.data is, that the manifest's named files and
                        listed results rows are hashed (see "Figures"), and that
                        with "numbers" set the results file is read (see "Numbers").
                        An http(s) link in sources.code is not checked and never fetched.
  A network path (//host/share, \\\\host\\share) is never opened: in docs, bibs, tex, results
  or sources it is a config error, and in \\input it is a WARN.
  codebook              (opt-in) path of the data codebook; "" or false (the default)
                        turns the codebook reading and report off
  open_items            path of the open-items register (default "open-items.md");
                        "" or false turns the open-items reading and report off
  figures_manifest      path of the figures manifest (default "figures/manifest.md");
                        "" or false turns the figures check off
  numbers               (opt-in) true: compare the numbers in the tex with the results
                        file (see "Numbers"); absent, null or false (the default) is off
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

Codebook (only when "codebook" is set; never a FAIL, the exit code does not change):
  - The codebook is a Markdown table whose header row holds Column and Meaning
    (Unit, File and Source are optional). The first such table is used; it ends at
    the first line that does not start with "|". A Meaning that is empty, "?" or
    starts with TODO counts as undefined. A File cell limits a row to those CSVs.
  - Only the first line of each .csv named in sources.data, or found under a
    sources.data folder, is read; data rows never are. At most 50 CSVs and 5000
    folder entries are looked at, and symlinks that leave the project are skipped.
  - One WARN per CSV lists its header columns the codebook does not define (at most
    20 names, each cut at 60 characters, control characters shown as "?"). Other
    WARNs: a codebook that is missing, outside the project, not a file, not UTF-8 or
    without a table; a duplicate codebook row; a CSV that is empty, not UTF-8, has a
    duplicate column or a header over 64 KiB; a sources.data path outside the project;
    either cap reached. Parquet, Excel, JSON and TSV files are not read.

Figures (only when the manifest file exists; a missing manifest is silent; never a
FAIL, the exit code does not change; a malformed "figures_manifest" value is a FAIL):
  - The manifest is a Markdown table whose header holds figure_id, output, script and
    stamp (inputs and rows are optional). Cells are comma-separated lists; "-" or empty
    means none; paths are relative to the project root. A script starting with
    "external:" marks a figure made elsewhere; it needs no stamp and is listed as INFO.
    For a figure that enters the tex by \\input (a TikZ snippet), output is its .tex file.
  - The stamp is "sha256:" and 16 hex digits over the script and every input (bytes,
    CRLF read as LF, sorted by path) and the listed rows of the results file (cells,
    sorted by id). Line endings, cell padding, the order of items and unlisted results
    rows do not change it. The checker prints the current stamp and never writes it.
    Files are opened only to hash them; nothing is parsed, imported or run. Every path
    must lie inside the project; a folder is not hashed; a file over 64 MiB is not
    stamped; after 256 MiB hashed in one run, later entries are not stamped; at most
    200 entries are checked.
  - WARNs start with "figures:": an unusable manifest (outside the project, not a
    file, not UTF-8, no table); a duplicate figure_id; no output; a script, input or
    results row that is missing, outside the project or a folder; rows listed with no
    usable results file; an entry not stamped yet (the WARN shows the current stamp);
    an entry whose files or rows changed since the stamp; and each figure in the tex
    that no entry lists as an output.
  - Figures in the tex: each \\includegraphics target (taken relative to the project
    root, to the main tex file's folder and to the including file's folder; a target
    with no extension matches an output without its extension), and each \\input or \\include whose file lies in the
    manifest's folder or below (never when the manifest is in the project root).
    Targets built from a macro are skipped; \\graphicspath is not applied; figures
    inside \\iffalse still count.

Numbers (only when "numbers" is true; every line is a WARN or INFO, never a FAIL, so the
exit code does not change, also with "strict"; any other value of "numbers" is a FAIL):
  - A tag "% [results: acc_ours]" (several ids: "[results: a, b]") in a comment covers
    the line it is on, or, in a comment-only line, the first line after the comment
    block (a blank line ends the block). Each tagged row's value must appear among the
    numbers on the covered line, as text: 81.40 does not match 81.4. A tag that covers
    no line, names an id that is not in the results file, or names a row whose value
    holds no number is a WARN; a mismatch WARN quotes the line's first 20 numbers.
  - Scientific notation (3.2e-5, \\num{3.2e-5}, 3.2\\times10^{-5}, 3.2\\cdot10^{-5}, a
    unicode x or superscript, an exponent shared by (a \\pm b)) is read on both sides and
    compared by sign, value and written digits: 3.2e-5 matches 0.32e-4 and 0.000032, not
    3.2e-4 or 3.20e-5. A power of ten alone (10^{-4}) is compared with a tagged row
    but is not listed or counted as an untagged number. A power of ten is read in full,
    alone or with the number it multiplies. One that cannot be read leaves its tag "not
    compared" (a WARN) only when it may belong to the value: it is in the value cell; or the
    matching number on the line stands in the same term (no &, relation, comma or word
    between); or the value has an exponent and nothing on the line matches it.
  - The results file is a Markdown table (or a CSV) with id and value columns, in any
    order. A file whose only table is inside <!-- --> (the untouched template) has no
    rows yet: no WARN until a tag exists. One WARN for a table with an id column but no value
    column, a duplicate id and
    an empty value. A results file that is unset, outside the project, a folder, not
    UTF-8, over 64 MiB or without an id column is one WARN; a missing file adds nothing
    to the existing "results: ... not found" WARN. Numbers are still counted.
  - Numbers are read from the code text of the tex: siunitx \\num, \\SI and \\qty, "{,}",
    thousands commas, \\% \\\\ \\pm \\times and \\, \\; \\! ~ (all separators) and minus
    signs are normalised, then each number is a token. A dash after a percent sign is a range.
    A superscript \\pm deviation keeps both numbers; +a / -b error bars and marks such as
    ^{*} or _{\\pm 0.3} are dropped and the main value stays. A math symbol may touch its
    number (\\approx81.4). Any other token touching a letter, "_" or "^"
    (H100, GPT-4, x_1), with two dots (3.13.1) or followed by a TeX length unit or a
    length macro (3pt, 0.5\\linewidth) is skipped. The preamble, verbatim, Verbatim,
    lstlisting, minted and comment environments, and the arguments of \\cite and \\ref
    commands, \\label, \\includegraphics, \\input, \\vspace, \\cmidrule and the like are skipped.
  - Untagged numbers are only listed and counted: the check cannot prove an untagged
    number is right. A number equal to a value token of some results row is counted; the
    others are listed as INFO, one line per tex line (at most 200).
  - Each file named on a "Source:" line of the results file (also bold, or a list item)
    must exist and lie under some "sources" entry. Each backticked span that names a file
    with a space is one path; otherwise it is split on spaces, and options, URLs, words
    without a path and an option's value are dropped. A wildcard path needs a match.
    "sources" entries are data, code, method, analysis; an http(s) one is ignored. A
    rooted, drive or UNC path or one that resolves outside the project is a WARN and is
    never touched on disk. Source files are only checked for existence, never opened.
  - Limits: the scan is line-based, numbers inside \\iffalse still count, numbers in
    macros the user defines are not expanded, and numbers in figures are not read.
"""
import argparse
import bisect
import collections
import csv
import fnmatch
import hashlib
import itertools
import json
import os
import posixpath
from pathlib import PurePosixPath, PureWindowsPath
import re
import sys
import unicodedata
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
TEX_GRAPHICS = re.compile(r"\\includegraphics\*?\s*(?:\[[^\]]*\]\s*)?\{([^}]*)\}")
TODO_CITE = re.compile(r"%\s*TODO\s+cite", re.I)
TODO_MARK = re.compile(r"%\s*TODO\s+([A-Za-z]\w{0,19})", re.I)
OI_ID = re.compile(r"\[\s*OI-(\d+)\s*\]", re.I)
OI_ROW = re.compile(r"OI-(\d+)", re.I)
OI_STATES = ("open", "needs-author", "needs-run", "needs-decision", "closed")
OI_DEFAULT = "open-items.md"
CB_MAX_CSV = 50
CB_MAX_ENTRIES = 5000
CB_MAX_NAMES = 20
CB_MAX_HEADER = 65536
FIG_DEFAULT = "figures/manifest.md"
FIG_MAX_ENTRIES = 200
FIG_MAX_FILE = 64 * 1024 * 1024
FIG_MAX_TOTAL = 256 * 1024 * 1024
NUM_TAG = re.compile(r"\[\s*results\s*:\s*([^\]]*)\]", re.I)
_ARG = r"\{((?:[^{}]|\{[^{}]*\})*)\}"  # one {..} argument, which may hold {..} one level deep
NUM_SIUNITX = re.compile(r"\\(?:SI|qty)\s*(?:\[[^\]]*\])?\s*" + _ARG + r"\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
NUM_NUM = re.compile(r"\\num\s*(?:\[[^\]]*\])?\s*" + _ARG)
# Separators, and math symbols that take no argument: TeX ends their name at a digit (\approx81.4).
NUM_SEP = re.compile(
    r"\\%|\\\\|\\[,;!]|~|\\(?:pm|mp|times|cdot|div|approx|sim|simeq|cong|equiv|propto|le|leq|leqslant|ge|geq|geqslant"
    r"|ll|gg|lesssim|gtrsim|ne|neq|to|rightarrow|leftarrow|Rightarrow|mapsto|uparrow|downarrow)(?![A-Za-z])")
NUM_MINUS = re.compile("(?<![0-9A-Za-z])(?:\\$-\\$|\\$\\\\text\\{-\\}\\$|\u2212|\u2013|--)(?=\\d)")
# A dash after a percent sign joins the two ends of a range (81.4\%--82.3\%). A single "-" after
# a "$" opens math (5\%$-3$) and stays a minus sign.
NUM_RANGE = re.compile("(\\d(?:\\s|~|\\$|\\\\[,;!]|[{}])*\\\\?%)(?:[${}]*(?:--+|\u2013|\u2014)|[{}]*-+)(?=\\$?\\.?\\d)")
# The last group but one is a power of ten standing alone; the last is an e-notation exponent (3.2e-5).
NUM_TOKEN = re.compile("(-)?(?:\x00(-?\\d+)|(?:(\\d{1,3}(?:,\\d{3})+(?!\\d)|\\d+)(\\.\\d+)?|(\\.\\d+))"
                       "(?:[eE]([+\\-\u2212]?\\d{1,4})(?![A-Za-z0-9_]))?)")
# Powers of ten. Each one whose exponent can be read becomes a single private-use character
# first; it is then joined to the number it multiplies, or read alone, or reported as unread.
_N = r"(?:\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.\d+)?|\.\d+"
_GAP = (r"(?:\s|~|\$|[{}()\[\]]|\\[,;:!> ]|\^\*|[\^_]\s*\{\s*(?:\\pm(?![A-Za-z])|\*|\\dagger)[^{}]*\}"
        r"|\\(?:q?quad|ensuremath|mathrm|mathbf|boldsymbol|bm|text|textbf|left|right|[Bb]igg?[lr]?)(?![A-Za-z]))*")
_SIGN = ("((?:\\$\\s*)?(?:\\\\(?:text|mathrm)\\s*\\{\\s*[-+]\\s*\\}|\\{\\s*[-+\u2212]\\s*\\}|[-+\u2212\u2013])"
         "(?:\\s*\\$)?)")
_SP = r"(?:\s|\\[,;!])*"
_TEN = (r"10\s*\}?\s*\$?\s*(?:\^\s*(?:\{" + _SP + _SIGN + "?" + _SP + r"(\d{1,4})" + _SP + r"\}|" + _SIGN +
        r"(\d{1,4})|(\d)(?!\d))|\\textsuperscript\s*\{\s*" + _SIGN + r"?\s*(\d{1,4})\s*\})")
_NOT_IN_NUMBER = r"(?<![\d.])(?<!\d,)"
NUM_TEN = re.compile(_NOT_IN_NUMBER + r"(?:\{\s*)?" + _TEN)
POWER_ZERO = 0xF0000 + 10000  # the character for 10^0; exponents run from -9999 to 9999
_P = "[\U000f0000-\U000f4e1f]"
NUM_PRODUCT = re.compile(
    _NOT_IN_NUMBER + r"(?<![\^_])(?<![\^_]\{)(" + _N + r")(?:"
    # a second number with the same exponent: a \pm b, a range, or a deviation in parentheses
    "(" + _GAP + "(?:\\\\pm(?![A-Za-z])|\u00b1|--|\u2013)" + _GAP + r"|-(?=[\d.]))(" + _N + r")"
    r"|(?:\s|~|\$|\\[,;!])*(?:_\s*\{)?(?:\s|\\left(?![A-Za-z]))*\((" + _N + r")(?:\\right(?![A-Za-z]))?\)\s*\}?"
    r")?" + _GAP +
    # "x" and "*" count only in front of a power of ten, as typed in a results cell (3.2 x 10^-5)
    "(?:\\\\times(?![A-Za-z])|\\\\cdot(?![A-Za-z])|[\u00d7\u00b7\u22c5]|[x*](?=\\s*" + _P + "))" + _GAP +
    "(" + _P + ")")
NUM_ALONE = re.compile(_P)
# A power of ten that is left has an exponent that was not read, unless its superscript is only a
# mark or a word (10^{*}, 10^\text{th}, a footnote list 10^{1,2}).
NUM_POWER_LEFT = re.compile(
    _NOT_IN_NUMBER + r"10\s*\}?\s*\$?\s*(?:\^\s*|\\textsuperscript\s*)"
    r"((?:\\[A-Za-z]+\s*)*(?:\{(?:[^{}]|\{[^{}]*\})*\}?|\\[A-Za-z]+|\S))")
# A multiplication sign right before a power of ten: what it multiplies was not joined to it.
# "x" and "*" (and, before a number that has an exponent, "\pm") count only after a number.
_GLUE = (r"(?:\s|~|\$|[{}()\[\]^_]|\\[,;:!> ]|\\(?:text|textrm|mathrm|mathbf|mathbin|boldsymbol|bm|textbf"
         r"|ensuremath|left|right|[Bb]igg?[lr]?|q?quad)(?![A-Za-z]))*")
_SIGNS = r"(?:\\(?:times|cdot|cdotp|ast|star|otimes|odot|bullet)|[\u00d7\u00b7\u22c5\u2217\u2715\u2a2f])"
NUM_TIMES = re.compile(r"(?:" + _SIGNS + r"|(?:\d|\\%)" + _GLUE + r"[xX*])" + _GLUE + "$")
NUM_TIMES_OR_PM = re.compile(r"(?:" + _SIGNS + r"|(?:\d|\\%)" + _GLUE + r"(?:[xX*\u00b1]|\\pm|\\mp))" + _GLUE + "$")
# A number right before a power of ten, with at most spacing or an unknown command between.
NUM_BESIDE = re.compile(
    r"(?:\d|\\%)(?:\s|~|\$|\\[,;:!> ]|\\(?!(?:approx|sim|simeq|le|leq|ge|geq|ll|gg|to|in|rightarrow|uparrow"
    r"|downarrow)(?![A-Za-z]))[A-Za-z]+)+$")
# What ends the term a power of ten belongs to: a table cell or row, a relation, punctuation
# outside brackets, or a word. A number in the same term as an unread power is in doubt.
NUM_APART = re.compile(r"&|\\\\|=|<|>|;|\.\s|,\s(?![^()\[\]]*[\])])|(?<![\\A-Za-z])[A-Za-z]{2,}")
NUM_OPENED = re.compile(r"(?:\s|~|\$|[{}]|\\[,;:!> ]|\\(?:left|[Bb]igg?l?|mathrm|mathbf|boldsymbol|bm|text|textbf"
                        r"|ensuremath)(?![A-Za-z]))+$")
# e-notation and signs wrapped in a font command: 3.2\mathrm{e-5}, 3.2\text{e}{-5}, 10^{\text{-5}}
_FONT = r"\\(?:text|textrm|mathrm|mbox)\s*"
NUM_ROMAN_E = re.compile(r"(\d)(?:\s|~|\\[,;!])*" + _FONT + "\\{\\s*[eE]\\s*(?:\\}\\s*\\{?)?\\s*([-+\u2212]?)\\s*"
                         r"(\d{1,4})(?:\s*\})?")
NUM_SPACED_E = re.compile("(\\d)(?:\\s|~|\\\\[,;!])+[eE](?=[-+\u2212]\\d)")
NUM_WRAPPED = re.compile("(?<![\\d.])(10\\s*\\}?\\s*\\$?\\s*\\^\\s*\\{\\s*)" + _FONT + "\\{\\s*([-+\u2212]?\\s*\\d*)\\s*\\}")
NUM_SUPER = "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207a\u207b"
NUM_UNICODE_POWER = re.compile("(?<![\\d.])10([\u207a\u207b]?[" + NUM_SUPER[:10] + "]+)")
NUM_FRAC = re.compile(r"\\(?:[tdcs]?frac|nicefrac)\s*(?:\[[^\]]*\])?\s*\{(?:\s|\{|\\[A-Za-z]+)*$")
NUM_SHOWN = 20  # numbers of a line quoted in a mismatch WARN
NUM_VERSION = re.compile(r"\d+(?:\.\d+){2,}")
NUM_LENGTHS = ("\\linewidth", "\\textwidth", "\\columnwidth", "\\textheight", "\\baselineskip")
NUM_CMD = re.compile(r"\\(?:([A-Za-z]+)(\*?)|(.))")
NUM_SKIP_ALL = frozenset((
    "label", "includegraphics", "input", "include", "usepackage", "documentclass", "begin", "end", "url",
    "hspace", "vspace", "setlength", "addtolength", "setcounter", "addtocounter", "resizebox", "scalebox",
    "rule", "cline", "cmidrule", "rowcolors", "definecolor"))
# the first argument is not printed: a link, a column count or a colour
NUM_SKIP_FIRST = frozenset(("href", "multicolumn", "multirow", "cellcolor", "rowcolor", "columncolor", "color",
                            "colorbox", "textcolor"))
NUM_VERBATIM = re.compile(r"\\begin\s*\{(verbatim\*?|Verbatim\*?|lstlisting|minted|comment)\}")
NUM_BEGIN_DOC = re.compile(r"\\begin\s*\{document\}")
NUM_END_DOC = re.compile(r"\\end\s*\{document\}")
NUM_SOURCE = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?(?:\*\*|__|\*|_)?Source\s*(?:\*\*|__|\*|_)?\s*:")
NUM_MAX_LISTED = 200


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


def network_path(name):
    """True for a path to a network share or device, such as //host/share or \\\\?\\UNC\\host.

    Checked before any filesystem call: on Windows only asking whether such a path exists contacts
    the host and may send it the user's login. The same on every OS."""
    p = name.strip().replace("\\", "/")
    return p.startswith("//") or PureWindowsPath("C:/", p).drive.startswith("\\\\")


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
    tex = cfg.get("tex") or []
    tex = [tex] if isinstance(tex, str) else list(tex)
    named = {"docs": cfg.get("docs", []), "bibs": cfg.get("bibs", []), "tex": tex, "results": [results],
             **{f"sources.{k}": v for k, v in sources.items()}}
    for k, paths in named.items():
        for p in paths:
            if network_path(p):
                raise ConfigError(f'{CONFIG_NAME}: "{k}" names a network path, which is never opened: {safe(p)}')
    open_items = cfg.get("open_items")
    if open_items is None:
        open_items = OI_DEFAULT
    elif open_items is False:
        open_items = ""
    elif not isinstance(open_items, str):
        raise ConfigError(f'{CONFIG_NAME}: "open_items" must be a string')
    figures_manifest = cfg.get("figures_manifest")
    if figures_manifest is None:
        figures_manifest = FIG_DEFAULT
    elif figures_manifest is False:
        figures_manifest = ""
    elif not isinstance(figures_manifest, str):
        raise ConfigError(f'{CONFIG_NAME}: "figures_manifest" must be a string')
    codebook = cfg.get("codebook")
    if codebook is None or codebook is False:
        codebook = ""
    elif not isinstance(codebook, str):
        raise ConfigError(f'{CONFIG_NAME}: "codebook" must be a string')
    numbers = cfg.get("numbers")
    if numbers is None or numbers is False:
        numbers = False
    elif numbers is not True:
        raise ConfigError(f'{CONFIG_NAME}: "numbers" must be true or false')
    docs = cfg.get("docs", ["plan.md", "verification.md"])
    return {
        "numbers": numbers,
        "codebook": codebook,
        "open_items": open_items,
        "figures_manifest": figures_manifest,
        "results": results,
        "sources": sources,
        "docs": docs,
        "bibs": cfg.get("bibs", ["bib/references_papers.bib", "bib/references_web.bib"]),
        "verified_claim_docs": cfg.get("verified_claim_docs", docs[:1]),
        "exempt_prefixes": tuple(cfg.get("claim_line_exempt_prefixes", ["**Legend", "**How this", "| Item"])),
        "non_citation_urls": set(cfg.get("non_citation_urls", [])),
        "tex": tex,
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


_UNIT = r"(?:\s|~|\\[,;!]|\\?%)*"
_V = _UNIT + r"(?:\d[\d.,]*|\.\d+)" + _UNIT
_B = r"\{\s*(?:\+|\$\+\$)\s*" + _V + r"\}"
_C = "\\{\\s*(?:-|\u2212|\\$-\\$|\\\\(?:text|mathrm)\\s*\\{-\\}|\\{-\\})\\s*" + _V + "\\}"
NUM_ASYM = re.compile(r"\^\s*" + _B + r"\s*_\s*" + _C + "|_\\s*" + _C + r"\s*\^\s*" + _B)
# A superscript that holds a deviation (81.4^{\pm0.3}) is read like 81.4\pm0.3.
NUM_DEV = re.compile("\\^\\s*\\{\\s*(?:\\$\\s*)?(?:\\\\(?:scriptstyle|scriptscriptstyle)\\s*)?(?:\\\\pm(?![A-Za-z])|\u00b1)"
                     "((?:[^{}]|\\{[^{}]*\\})*)\\}")
NUM_MARK = re.compile(r"\^\s*(?:\{[^{}\d]*\}|\*|\\[A-Za-z]+)|_\s*\{(?=[^{}]*[^{}\d\s])[^{}]*\}")


def exponent(sign, digits):
    """A sign as written in tex and the digits of an exponent, as an int."""
    negative = any(c in (sign or "") for c in "-\u2212\u2013")
    return -int(digits) if negative else int(digits)


def power_of(groups):
    """The exponent from the groups of _TEN (three ways to write it, one of which matched)."""
    s1, d1, s2, d2, d3, s4, d4 = groups
    if d1 is not None:
        return exponent(s1, d1)
    if d2 is not None:
        return exponent(s2, d2)
    return int(d3) if d3 is not None else exponent(s4, d4)


def is_exponent(superscript):
    """Whether what stands above a 10 is an exponent: a number, a sign or a single letter."""
    bare = re.sub(r"\\[A-Za-z]+|[{}$\s]", "", superscript)
    return "," not in bare and re.search("[-+\u2212\\d]|^[A-Za-z]$", bare) is not None


def merged_marks(text, spans):
    """text with "\x01" before and "\x02" after each span; spans that overlap become one."""
    out, done = [], 0
    for start, end in sorted(spans):
        if out and start <= done:
            if end > done:
                out[-2:] = [out[-2] + text[done:end], "\x02"]
                done = end
            continue
        out += [text[done:start], "\x01", text[start:end], "\x02"]
        done = end
    return "".join(out) + text[done:]


def product_text(m, both):
    """(3.2 \\pm 0.1) \\times 10^{-5} as "3.2e-5 0.1e-5": each number carries the exponent.

    The text is left as it is, so the power counts as unread, when the product is not read in
    full: something multiplies its first number, or a closing bracket holds more than it
    captured. both: the lower end of a range is also given without the exponent, since
    100--3\\times10^4 may mean either."""
    before = m.string[:m.start()]
    held = m.string[m.start():m.start(5)]
    brackets = sum(held.count(c) for c in ")]") - sum(held.count(c) for c in "([")
    opening = before[-300:]
    for _ in range(brackets):
        opening = NUM_OPENED.sub("", opening)
        if not opening.endswith(("(", "[")):
            return m.group(0)
        opening = opening[:-1]
    if NUM_TIMES_OR_PM.search((opening if brackets > 0 else before)[-300:]):
        return m.group(0)
    k = ord(m.group(5)) - POWER_ZERO
    out = f"{m.group(1)}e{k:+d}"
    join = m.group(2) or ""
    if m.group(3):
        if both and brackets <= 0 and re.search("-|\u2013", join) and "pm" not in join:
            out += f" {m.group(1)}"
        out += f" {m.group(3)}e{k:+d}"
    elif m.group(4):
        # (1) in 3.2(1) counts units of the last digit, so it takes no exponent
        out += f" {m.group(4)}e{k:+d}" if "." in m.group(4) else f" {m.group(4)}"
    nxt = m.string[m.end():m.end() + 1]
    return out + (" " if nxt.isalnum() else "")


def siunitx_text(m):
    """The number argument of \\num, \\SI or \\qty, with its exponent put on each of its numbers."""
    arg = m.group(1).replace("+-", "\\pm ").replace("{,}", ",")
    arg = re.sub("(^\\s*|[\\d.)]\\s*)[eEdD]\\s*(?=[+\\-\u2212]?\\s*\\d)", r"\1e", arg)
    unit = m.group(2) if m.re.groups > 1 else ""
    unit = f" \\times {unit} " if NUM_POWER_LEFT.search(unit) else ""  # \SI{3.2}{10^5\metre} is 3.2\times10^5
    e = re.fullmatch("(.*?)e\\s*([+\\-\u2212]?)\\s*(\\d{1,4})\\s*", arg, re.S)
    if not e:
        return f" {arg} {unit}"
    k = exponent(e.group(2), e.group(3))
    mantissa = e.group(1)
    if not re.search(r"\d", mantissa):
        return f" {mantissa.strip()}1e{k:+d} {unit}"  # \num{e-5} prints 10^{-5}
    # (1) in 3.2(1) counts units of the last digit, so it takes no exponent
    return " " + re.sub(r"(\(\d+\))|(" + _N + ")", lambda n: n.group(1) or f"{n.group(2)}e{k:+d}", mantissa) + f" {unit}"


def is_fraction(before, gap, words):
    """Whether two neighbouring numbers are a fraction: before is the text up to the first one,
    gap the text between them. words: "21 of 50" and "21 out of the 50" count too."""
    gap = re.sub(r"\\[A-Za-z]+(?=\s*\{)|[\x01\x02]|\\[,;:!> ]", " ", gap)
    if NUM_FRAC.search(before) and re.fullmatch(r"\s*\}[\s}]*\{[\s{]*", gap):
        return True
    between = " ".join(re.sub(r"[{}]", " ", gap).split())
    return re.fullmatch(r"\\?/|(?:out )?of(?: the)?" if words else r"\\?/", between) is not None


def read_numbers(text, both=False, fractions=None, words=False):
    """(the numbers in a piece of tex or a results cell, whether a power of ten was not read,
    the numbers that no unread power can belong to).

    The numbers are normalised strings in order, a power of ten that stands alone as "10^-5".
    The same steps are used for tex and for value cells, so numbers compare as text and are
    never rounded: 81.4 and 81.40 differ, 4,096 and 4096 are the same. Scientific notation
    becomes "3.2e-5" (see same_number). both: see product_text. A list given as fractions
    gets the (a, b) of each fraction a/b; words: see is_fraction."""
    t = NUM_UNICODE_POWER.sub(
        lambda m: "10^{" + m.group(1).translate(str.maketrans(NUM_SUPER, "0123456789+-")) + "}", text)
    t = NUM_ALONE.sub(" ", t)
    t = re.sub("[\x00-\x02]", " ", t)  # used as marks below
    t = NUM_ROMAN_E.sub(r"\1e\2\3", t)
    t = NUM_SPACED_E.sub(r"\1e", t)
    t = NUM_WRAPPED.sub(r"\1\2", t)
    t = NUM_SIUNITX.sub(siunitx_text, t)
    t = NUM_NUM.sub(siunitx_text, t)
    t = t.replace("{,}", ",")
    t = re.sub(r"(?<=\d)\\,(?=\d)", "", t)
    t = NUM_ASYM.sub(" ", t)  # 81.4^{+0.3}_{-0.2}: the main value stays, both bounds go
    t = NUM_DEV.sub(r" \\pm \1 ", t)
    t = NUM_TEN.sub(lambda m: chr(POWER_ZERO + power_of(m.groups())), t)
    t = NUM_PRODUCT.sub(lambda m: product_text(m, both), t)
    doubt = []  # the spans of the terms that hold a power of ten that was not read

    def multiplied(at):
        before = t[max(0, at - 300):at]
        return bool(NUM_TIMES.search(before) or NUM_BESIDE.search(before))

    def term_start(at):
        return max((a.end() for a in NUM_APART.finditer(t, 0, at)), default=0)

    lone = []  # for each power of ten not joined to a number: whether something multiplies it
    for m in NUM_ALONE.finditer(t):
        lone.append(multiplied(m.start()))
        if lone[-1]:
            doubt.append((term_start(m.start()), m.end()))
    for m in NUM_POWER_LEFT.finditer(t):
        if is_exponent(m.group(1)):
            doubt.append((term_start(m.start()) if multiplied(m.start()) else m.start(), m.end()))
    unread = bool(doubt)
    flags = iter(lone)
    t = NUM_ALONE.sub(lambda m: " " if next(flags) else f"\x00{ord(m.group(0)) - POWER_ZERO} ", merged_marks(t, doubt))
    t = NUM_RANGE.sub(r"\1 ", t)
    t = NUM_SEP.sub(" ", t)
    t = NUM_MINUS.sub("-", t)
    t = t.replace("$", " ")
    t = NUM_MARK.sub(" ", t)
    blocked = [m.span() for m in NUM_VERSION.finditer(t)]
    doubted = [m.span() for m in re.finditer("\x01[^\x02]*\x02", t)]
    out, sure = [], []
    last = None  # where the number kept last starts and ends

    def keep(token, at, end):
        nonlocal last
        if fractions is not None and last and is_fraction(t[max(0, last[0] - 60):last[0]], t[last[1]:at], words):
            fractions.append((out[-1], token))
        last = (at, end)
        out.append(token)
        if not any(a <= at < b for a, b in doubted):
            sure.append(token)

    for m in NUM_TOKEN.finditer(t):
        s, e = m.span()
        if any(a < e and s < b for a, b in blocked):
            continue
        if m.group(1) and s and (t[s - 1].isalnum() or t[s - 1] in "-_."):
            s += 1  # a hyphen inside a word or range, not a minus sign
        sign = "-" if m.group(1) and s == m.start() else ""
        if m.group(2) is not None:
            keep(f"{sign}10^{int(m.group(2))}", s, e)
            continue
        prev = t[s - 1] if s else ""
        nxt = t[e] if e < len(t) else ""
        if (prev.isalpha() or (prev and prev in "_^") or t[:s].endswith(("_{", "^{"))
                or (prev == "-" and s >= 2 and (t[s - 2].isalpha() or t[s - 2] == "_"))  # GPT-4
                or nxt.isalpha() or (nxt and nxt in "_^") or any(t.startswith(x, e) for x in NUM_LENGTHS)):
            continue
        digits = m.group(3).replace(",", "") + (m.group(4) or "") if m.group(3) else m.group(5)
        if m.group(6):
            digits += f"e{exponent(m.group(6), m.group(6).lstrip('+-' + chr(0x2212)))}"
        keep(sign + digits, s, e)
    return out, unread, sure


def number_tokens(text, powers=False):
    """The numbers of read_numbers; without powers, those that are a power of ten alone are left out."""
    return [x for x in read_numbers(text)[0] if powers or not x.lstrip("-").startswith("10^")]


def value_tokens(cell):
    """The numbers of a results value cell."""
    return read_numbers(cell)[0]


def line_tokens(text, fractions=None):
    """(the numbers of a tex line to list, those a tag may match, whether a power of ten was not read,
    those no unread power can belong to)."""
    pool, unread, sure = read_numbers(text, both=True, fractions=fractions, words=True)
    return number_tokens(text), pool, unread, sure


def number_parts(token):
    """(negative, significant digits, exponent of the first one, how the digits are exact).

    "exact": as written (3.2, 3.20e-5). "integer": 300000 does not say how many of its zeros
    count. "power": 10^5 states no digits."""
    negative = token.startswith("-")
    body = token[1:] if negative else token
    if body.startswith("10^"):
        return negative, "1", int(body[3:]), "power"
    mantissa, _, power = body.partition("e")
    whole, dot, fraction = mantissa.partition(".")
    digits = (whole + fraction).lstrip("0")
    first = len(whole) - 1 - (len(whole + fraction) - len(digits)) + int(power or 0)
    kind = "exact" if dot or power else "integer"
    return (negative, digits, first, kind) if digits else (negative, "0", 0, kind)


def same_number(a, b):
    """Whether two tokens are the same number.

    Plain numbers compare as text (81.4 and 81.40 differ). When one is in scientific notation,
    sign, value and written digits must agree: 3.2e-5, 0.32e-4 and 0.000032 are the same,
    3.20e-5 is not."""
    if a == b:
        return True
    if not any("e" in x or "^" in x for x in (a, b)):
        return False
    (na, da, ea, ka), (nb, db, eb, kb) = number_parts(a), number_parts(b)
    if (na, ea) != (nb, eb) or da.rstrip("0") != db.rstrip("0"):
        return False
    if "power" in (ka, kb) or da == db:
        return True
    # an integer may hold as many zeros as it shows: 3.20e5 is 320000, 1.50e1 is not 15
    return (ka == "integer" and len(db) <= len(da)) or (kb == "integer" and len(da) <= len(db))


def has_number(token, pool):
    return token in pool or any(same_number(token, x) for x in pool)


def holds_value(cell, tokens, numbers, fractions):
    """Whether a line's numbers hold a results value: each of its numbers as often as the value
    does, in any order, and each of its fractions a/b as a then b."""
    needed = []
    read_numbers(cell, fractions=needed)
    return (all(sum(same_number(x, y) for y in numbers) >= n for x, n in collections.Counter(tokens).items())
            and all(any(same_number(a, c) and same_number(b, d) for c, d in fractions) for a, b in needed))


def tex_close(line, j):
    """The index after the [..] or {..} group that starts at line[j]; the line's end if it is not closed."""
    open_c = line[j]
    close_c = "}" if open_c == "{" else "]"
    depth, k = 0, j
    while k < len(line):
        ch = line[k]
        if ch == "\\":
            k += 2
            continue
        if ch == open_c:
            depth += 1
        elif ch == close_c:
            depth -= 1
            if depth == 0:
                return k + 1
        k += 1
    return len(line)


def tex_skip_args(line, j, first_only=False, trim=False):
    """The index after the [..] and {..} groups (and a (..) trim group when trim) directly after j."""
    while j < len(line):
        ch = line[j]
        if ch == "(" and trim:
            close = line.find(")", j)
            j = len(line) if close < 0 else close + 1
        elif ch == "[":
            j = tex_close(line, j)
        elif ch == "{":
            j = tex_close(line, j)
            if first_only:
                break
        else:
            break
    return j


def strip_skipped(line):
    """A tex code line without the commands' arguments that never hold a paper number."""
    out, i = [], 0
    while True:
        m = NUM_CMD.search(line, i)
        if not m:
            out.append(line[i:])
            return "".join(out)
        out.append(line[i:m.start()])
        name, j = m.group(1), m.end()
        if name is None:
            if m.group(3) == "\\" and line.startswith("[", j):  # \\[2pt]
                j = tex_close(line, j)
                out.append(" ")
            else:
                out.append(m.group(0))
        elif name in NUM_SKIP_FIRST:
            j = tex_skip_args(line, j, first_only=True)
            out.append(" ")
        elif name in NUM_SKIP_ALL or "cite" in name.lower() or "ref" in name.lower():
            j = tex_skip_args(line, j, trim=name == "cmidrule")
            out.append(" ")
        else:
            out.append(m.group(0))
        i = j


def strip_verbatim(line, env):
    """(line without verbatim text, the environment still open at its end or None)."""
    out = []
    while True:
        if env:
            m = re.search(r"\\end\s*\{" + re.escape(env) + r"\}", line)
            if not m:
                return " ".join(out), env
            line, env = line[m.end():], None
        m = NUM_VERBATIM.search(line)
        if not m:
            out.append(line)
            return " ".join(out), None
        out.append(line[:m.start()])
        line, env = line[m.end():], m.group(1)


def collect_numbers(rel, raw, code, comments, in_pre, state):
    """Put the numbers of each code line, and the results tags with the line each covers, into state."""
    env = None
    readable = set()  # the lines whose numbers are read
    for n, c in enumerate(code, 1):
        text, env = strip_verbatim(c, env)
        if in_pre(n) or not text.strip():
            continue
        readable.add(n)
        fractions = []
        toks, pool, unread, sure = line_tokens(strip_skipped(text), fractions)
        if pool or unread:
            state["num_lines"].append({"file": rel, "line": n, "tokens": toks, "pool": pool, "unread": unread,
                                       "sure": sure, "fractions": fractions})
    for n, com in sorted(comments.items()):
        for tm in NUM_TAG.finditer(com):
            if code[n - 1].strip():
                covers = n
            else:  # a comment-only line covers the line after its comment block
                k = n
                while k < len(raw) and raw[k].lstrip().startswith("%"):
                    k += 1
                covers = k + 1 if k < len(raw) and code[k].strip() else None
            if covers is not None and covers not in readable:
                continue  # the line is in the preamble or a verbatim block: its numbers are not read
            for tag in (i.strip() for i in tm.group(1).split(",")):
                if tag:
                    state["num_tags"].append({"file": rel, "line": n, "id": tag, "covers": covers})


def scan_tex(root, path, entries, state, in_preamble=False):
    """Scan one tex file (and what it \\inputs); results go into state.

    in_preamble: the file is \\input from a preamble line, so its numbers are not read."""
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
    begin_line = end_line = None
    if state.get("numbers_on"):
        for n, c in enumerate(code, 1):
            if begin_line is None and NUM_BEGIN_DOC.search(c):
                begin_line = n
            elif begin_line is not None and NUM_END_DOC.search(c):
                end_line = n
                break

    def in_pre(n):  # a file with \\begin{document} has a preamble; one without is all body
        return begin_line is not None and (n <= begin_line or (end_line is not None and n >= end_line))

    if state.get("numbers_on") and not in_preamble:
        collect_numbers(rel, raw, code, comments, in_pre, state)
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
        network = network_path(name)
        target = None if network else next((p for p in (root / name, path.parent / name) if p.is_file()), None)
        found = name.replace("\\", "/")  # a target that is missing still counts, by its written name
        if target:
            try:
                found = target.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                found = ""
        state["figures"].append({"file": rel, "line": line_of(m.start()), "kind": "input",
                                 "target": m.group(1).strip(), "found": found})
        if target:
            scan_tex(root, target, entries, state, in_preamble or in_pre(line_of(m.start())))
        elif network:
            state["warns"].append(f"{rel}:{line_of(m.start())}: \\input of a network path refused: {safe(m.group(1).strip())}")
        else:
            state["warns"].append(f"{rel}:{line_of(m.start())}: \\input target not found: {m.group(1).strip()}")

    for m in TEX_GRAPHICS.finditer(text):
        target = m.group(1).strip()
        if escaped(m.start()) or not target or "\\" in target or "#" in target:
            continue
        state["figures"].append({"file": rel, "line": line_of(m.start()), "kind": "graphics",
                                 "target": target, "found": "", "main": state.get("main", "")})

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
    if fig_rooted(rel):
        return "unreadable", [], [f"open_items: {rel} is outside the project"]
    try:
        path = (root / rel).resolve()
        path.relative_to(root.resolve())
    except ValueError:
        return "unreadable", [], [f"open_items: {rel} is outside the project"]
    except (OSError, RuntimeError):
        return "unreadable", [], [f"open_items: {rel} cannot be read"]
    try:
        if path.exists() and not path.is_file():
            return "unreadable", [], [f"open_items: {rel} is not a file"]
        if not path.is_file():
            return "missing", [], []
        text = read_utf8(path)
    except OSError:
        return "unreadable", [], [f"open_items: {rel} cannot be read"]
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
        m = OI_ROW.fullmatch(cells[0]) if cells and col is not None else None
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

def safe(text):
    """text made safe to print: control characters become "?", more than 60 characters are cut."""
    text = "".join("?" if unicodedata.category(c).startswith("C") else c for c in text)
    return text if len(text) <= 60 else text[:57] + "..."


def cb_cells(line):
    cells = re.split(r"(?<!\\)\|", line.strip())[1:]
    if cells and not cells[-1].strip():
        cells.pop()
    return [c.replace("\\|", "|").strip() for c in cells]


def cb_files(cell):
    """The normalised file names of a File cell; an empty list means every CSV."""
    out = []
    for f in cell.replace("`", "").split(","):
        f = f.strip().replace("\\", "/")
        if f.startswith("./"):
            f = f[2:]
        if f:
            out.append(f.casefold() if os.name == "nt" else f)
    return out


def read_codebook(root, rel):
    """(ok, rows, warns) for the codebook at rel. ok is False when it cannot be used (one WARN).

    rows is a list of {"name", "defined", "files", "line"}."""
    shown = safe(rel)
    if fig_rooted(rel):
        return False, [], [f"codebook: {shown} is outside the project"]
    try:
        path = (root / rel).resolve()
        path.relative_to(root.resolve())
    except ValueError:
        return False, [], [f"codebook: {shown} is outside the project"]
    except (OSError, RuntimeError):
        return False, [], [f"codebook: {shown} cannot be read"]
    if path.exists() and not path.is_file():
        return False, [], [f"codebook: {shown} is not a file"]
    if not path.is_file():
        return False, [], [f"codebook: {shown} not found"]
    try:
        text = read_utf8(path)
    except OSError:
        return False, [], [f"codebook: {shown} cannot be read"]
    if text is None:
        return False, [], [f"codebook: {shown}: not valid UTF-8 (save the file as UTF-8)"]
    if text.startswith("\ufeff"):
        text = text[1:]
    rows, warns, head = [], [], None
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip().startswith("|"):
            if head is not None:
                break  # the table ended; later tables are ignored
            continue
        cells = cb_cells(line)
        if head is None:
            names = [c.replace("`", "").replace("*", "").strip().lower() for c in cells]
            if "column" in names and "meaning" in names:
                head = names
            continue
        if cells and all(re.fullmatch(r"[-:\s]*", c) for c in cells):
            continue  # the separator row
        cell = {h: cells[i] if i < len(cells) else "" for i, h in reversed(list(enumerate(head)))}
        name = cell.get("column", "").replace("`", "").strip()
        if not name:
            continue
        meaning = cell.get("meaning", "").strip()
        files = cb_files(cell.get("file", ""))
        dup = next((r for r in rows if r["name"] == name
                    and (not r["files"] or not files or set(r["files"]) & set(files))), None)
        if dup:
            warns.append(f"codebook: {shown}:{n}: duplicate column {safe(name)} (first on line {dup['line']})")
            continue
        rows.append({"name": name, "files": files, "line": n,
                     "defined": bool(meaning) and meaning != "?" and not meaning.upper().startswith("TODO")})
    if head is None:
        return False, [], [f"codebook: {shown}: no table with Column and Meaning columns"]
    return True, rows, warns


def walk_csvs(root, entries, warns):
    """Yield the .csv files named in, or under, the sources.data entries.

    At most CB_MAX_CSV files are yielded and at most CB_MAX_ENTRIES folder entries are
    looked at in all; a folder is read lazily, so a huge folder is never listed in full.
    Within a folder the files come by name, then the subfolders by name; when the entry cap
    cuts a folder short, which of its entries are looked at depends on the order the file
    system lists them. Symlinked folders are not followed, and a file that resolves outside
    the project, or into a symlink loop, is skipped."""
    base = root.resolve()
    seen, entry_count, csv_count = set(), 0, 0

    def take(p):
        """The resolved path if p is a .csv inside the project that was not seen yet."""
        if p.suffix.lower() != ".csv":
            return None
        try:
            r = p.resolve()
            r.relative_to(base)
        except (OSError, ValueError, RuntimeError):  # RuntimeError: a symlink loop on Python < 3.13
            return None
        if r in seen:
            return None
        seen.add(r)
        return r

    for entry in entries:
        if entry.lower().startswith(("http://", "https://")):
            continue
        try:
            top = (root / entry).resolve()
            exists = top.exists()
            if exists:
                top.relative_to(base)
        except ValueError:
            warns.append(f"codebook: sources.data {safe(entry)} is outside the project; not read")
            continue
        except (OSError, RuntimeError):
            continue
        if not exists:
            continue  # already reported as not found
        stack = [top]
        while stack:
            folder = stack.pop()
            if folder.is_dir():
                try:
                    with os.scandir(folder) as it:
                        chunk = list(itertools.islice(it, CB_MAX_ENTRIES - entry_count + 1))
                except OSError:
                    continue
                over = entry_count + len(chunk) > CB_MAX_ENTRIES
                chunk = chunk[:CB_MAX_ENTRIES - entry_count]
                entry_count += len(chunk)
                files, dirs = [], []
                for e in chunk:
                    try:
                        is_dir = e.is_dir(follow_symlinks=False)
                        is_file = not is_dir and e.is_file()
                    except OSError:
                        continue
                    if is_dir and not e.name.startswith("."):
                        dirs.append(e.name)
                    elif is_file:
                        files.append(e.name)
                found = [folder / n for n in sorted(files)]
            else:
                over, dirs, found = False, [], [folder]
            for p in found:
                r = take(p)
                if r is None:
                    continue
                if csv_count >= CB_MAX_CSV:
                    warns.append(f"codebook: more than {CB_MAX_CSV} CSV files under sources.data; "
                                 f"only the first {CB_MAX_CSV} were read")
                    return
                csv_count += 1
                yield r
            if over:
                warns.append(f"codebook: sources.data has more than {CB_MAX_ENTRIES} files and folders; "
                             f"stopped walking after {CB_MAX_ENTRIES}")
                return
            stack.extend(folder / d for d in sorted(dirs, reverse=True))


def csv_delimiter(line):
    """The delimiter that occurs most often outside quotes; a tie goes to the comma."""
    counts = {",": 0, ";": 0, "\t": 0}
    quoted = False
    for c in line:
        if c == '"':
            quoted = not quoted
        elif not quoted and c in counts:
            counts[c] += 1
    return max(counts, key=lambda d: counts[d])


def csv_header(path, shown):
    """(names, warns): the column names in the first line of the CSV at path."""
    try:
        with open(path, "rb") as f:
            data = f.read(CB_MAX_HEADER + 1)
    except OSError:
        return [], [f"codebook: {shown}: cannot be read"]
    cut = [i for i in (data.find(b"\r"), data.find(b"\n")) if i >= 0]
    if not cut and len(data) > CB_MAX_HEADER:
        return [], [f"codebook: {shown}: header line longer than 64 KiB; not read"]
    line = data[:min(cut)] if cut else data
    try:
        line = line.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], [f"codebook: {shown}: not valid UTF-8; header not read"]
    if not line.strip():
        return [], [f"codebook: {shown}: empty; no header row"]
    try:
        cells = next(csv.reader([line], delimiter=csv_delimiter(line)))
    except (csv.Error, StopIteration):
        return [], [f"codebook: {shown}: header could not be parsed"]
    cells = [c.strip() for c in cells if c.strip()]
    names = list(dict.fromkeys(cells))
    warns = [f"codebook: {shown}: duplicate column {safe(n)}" for n in names if cells.count(n) > 1]
    return names, warns


def codebook_warns(root, rel, data_paths):
    """The WARN lines for the codebook and the CSV headers under sources.data."""
    ok, rows, warns = read_codebook(root, rel)
    if not ok:
        return warns  # one WARN, and no per-column WARNs
    base = root.resolve()
    for path in walk_csvs(root, data_paths, warns):
        rel_csv = path.relative_to(base).as_posix()
        shown = safe(rel_csv)
        names, w = csv_header(path, shown)
        warns.extend(w)
        key = rel_csv.casefold() if os.name == "nt" else rel_csv
        base_name = key.rsplit("/", 1)[-1]

        def covers(r):
            return not r["files"] or any(f == key or ("/" not in f and f == base_name) for f in r["files"])
        defined = {r["name"] for r in rows if r["defined"] and covers(r)}
        missing = [n for n in names if n not in defined]
        if missing:
            more = f", and {len(missing) - CB_MAX_NAMES} more" if len(missing) > CB_MAX_NAMES else ""
            k = len(missing)
            warns.append(f"codebook: {shown}: {k} column{'s' if k != 1 else ''} not defined in {safe(rel)}: "
                         + ", ".join(safe(n) for n in missing[:CB_MAX_NAMES]) + more)
    return warns


def fig_key(path):
    return path.casefold() if os.name == "nt" else path


def fig_path(cell):
    """A manifest path cell as a normalised relative POSIX path ("" when empty)."""
    p = cell.replace("`", "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return posixpath.normpath(p) if p else ""


def fig_list(cell):
    """The items of a comma-separated cell; "-" or empty means none."""
    items = [i.replace("`", "").strip() for i in cell.split(",")]
    return [i for i in items if i and i != "-"]


def fig_rooted(rel):
    """True for an absolute path, a drive or UNC root, or one starting with a slash.

    Checked before any filesystem call, so a UNC cell never makes the checker touch a network share."""
    p = rel.replace("`", "").strip().replace("\\", "/")
    return p.startswith("/") or PureWindowsPath(p).anchor != "" or PurePosixPath(p).is_absolute()


def fig_inside(root, rel):
    """(resolved path, problem): problem is "outside", "unreadable" or None."""
    if fig_rooted(rel):
        return None, "outside"
    try:
        path = (root / rel).resolve()
        path.relative_to(root.resolve())
    except ValueError:
        return None, "outside"
    except (OSError, RuntimeError):  # RuntimeError: a symlink loop on Python < 3.13
        return None, "unreadable"
    return path, None


def read_manifest(root, rel):
    """(status, entries, warns) for the figures manifest at rel.

    Status: off, missing, unusable, ok. A missing manifest is silent. Each entry is
    {"id", "line", "output", "script", "inputs", "rows", "stamp", "external"}."""
    if not rel:
        return "off", [], []
    shown = safe(rel)
    path, problem = fig_inside(root, rel)
    try:
        exists = problem == "unreadable" or (fig_rooted(rel) or (path or (root / rel)).exists())
    except (OSError, ValueError):
        exists = False
    if not exists:
        return "missing", [], []
    if problem == "outside":
        return "unusable", [], [f"figures: {shown} is outside the project"]
    if problem or not path.is_file():
        return "unusable", [], [f"figures: {shown} is not a file"]
    try:
        if path.stat().st_size > FIG_MAX_FILE:
            return "unusable", [], [f"figures: {shown} is larger than 64 MiB; not read"]
        text = read_utf8(path)
    except OSError:
        return "unusable", [], [f"figures: {shown} cannot be read"]
    if text is None:
        return "unusable", [], [f"figures: {shown}: not valid UTF-8 (save the file as UTF-8)"]
    if text.startswith("\ufeff"):
        text = text[1:]
    entries, warns, head, first, over = [], [], None, {}, False
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip().startswith("|"):
            if head is not None:
                break  # the table ended; later tables are ignored
            continue
        cells = cb_cells(line)
        if head is None:
            names = [c.replace("`", "").replace("*", "").strip().lower() for c in cells]
            if all(k in names for k in ("figure_id", "output", "script", "stamp")):
                head = names
            continue
        if cells and all(re.fullmatch(r"[-:\s]*", c) for c in cells):
            continue  # the separator row
        cell = {h: cells[i] if i < len(cells) else "" for i, h in reversed(list(enumerate(head)))}
        fid = cell["figure_id"].replace("`", "").strip()
        if not fid:
            continue
        if fid in first:
            warns.append(f"figures: {shown}:{n}: duplicate figure_id {safe(fid)} (first on line {first[fid]})")
            continue
        if len(entries) >= FIG_MAX_ENTRIES:
            over = True
            break
        first[fid] = n
        script = cell["script"].replace("`", "").strip()
        external = script.lower().startswith("external:")
        entries.append({
            "id": fid, "line": n,
            "output": [fig_path(i) for i in fig_list(cell["output"])],
            "script": script if external else ("" if script in ("", "-") else fig_path(script)),
            "inputs": [fig_path(i) for i in fig_list(cell.get("inputs", ""))],
            "rows": fig_list(cell.get("rows", "")),
            "stamp": cell["stamp"].replace("`", "").strip().lower(),
            "external": external,
        })
    if head is None:
        return "unusable", [], [f"figures: {shown}: no table with figure_id, output, script and stamp columns"]
    if over:
        warns.append(f"figures: more than {FIG_MAX_ENTRIES} entries in {shown}; only the first {FIG_MAX_ENTRIES} were checked")
    return "ok", entries, warns


def results_text(path):
    """The text of a results file without its BOM, or None when it is too big, unreadable or not UTF-8."""
    try:
        if path.stat().st_size > FIG_MAX_FILE:
            return None
        text = read_utf8(path)
    except OSError:
        return None
    if text is not None and text.startswith("\ufeff"):
        text = text[1:]
    return text


def results_tables(text, is_csv, skip_comments=False, as_written=False):
    """The tables of a results file that have an id column.

    Each is {"names": lowercased header names, "col": index of id, "line": header line number,
    "rows": [(line number, cells)]}. A CSV has one table; a Markdown file one per table.
    skip_comments: lines inside <!-- --> of a Markdown file are not read (they stay numbered).
    as_written: a live row that starts its line keeps the comments in its cells."""
    tables = []
    if is_csv:
        lines = text.splitlines()
        try:
            reader = csv.reader(lines, delimiter=csv_delimiter(lines[0] if lines else ""))
            data = [(reader.line_num, r) for r in reader]
        except csv.Error:
            data = []
        if data:
            head = [c.strip().lower() for c in data[0][1]]
            if "id" in head:
                tables.append({"names": head, "col": head.index("id"), "line": data[0][0],
                               "rows": [(n, [c.strip() for c in r]) for n, r in data[1:] if r]})
        return tables
    cur = None
    comment_open = False  # followed also when comments are read
    after_comment = None  # the number of rows cur had when a comment line was last passed
    for n, line in enumerate(text.splitlines(), 1):
        bare = line[line.index("-->") + 3:] if comment_open and "-->" in line else "" if comment_open else line
        bare = re.sub(r"<!--.*?-->", " ", bare)
        written = None if comment_open or not line.strip().startswith("|") else line
        hidden = comment_open or "<!--" in line
        comment_open = "<!--" in bare or (comment_open and "-->" not in line)
        if skip_comments:
            line = bare.split("<!--")[0]
        if not line.strip().startswith("|"):
            # a line that is only a comment does not end the table
            if hidden and not bare.split("<!--")[0].strip() and cur is not None:
                after_comment = len(cur["rows"])
                continue
            cur = None
            continue
        cells = cb_cells(line)
        if cur is None:
            names = [c.replace("`", "").replace("*", "").strip().lower() for c in cells]
            if "id" in names:
                cur = {"names": names, "col": names.index("id"), "line": n, "rows": []}
                tables.append(cur)
                after_comment = None
            continue
        if cells and all(re.fullmatch(r"[-:\s]*", c) for c in cells):
            if after_comment is None or len(cur["rows"]) != after_comment + 1:
                continue
            # the first row after a comment has a separator under it: it heads a new table
            n, cells = cur["rows"].pop()
            names = [c.replace("`", "").replace("*", "").strip().lower() for c in cells]
            cur = {"names": names, "col": names.index("id"), "line": n, "rows": []} if "id" in names else None
            if cur:
                tables.append(cur)
            after_comment = None
            continue
        cur["rows"].append((n, cb_cells(written) if as_written and written else cells))
    return tables


def has_table_line(text):
    """Whether a Markdown file has a table line outside <!-- -->."""
    live = re.sub(r"<!--.*?(?:-->|\Z)", "\n", text, flags=re.S)
    return any(line.strip().startswith("|") for line in live.splitlines())


def only_commented_table(text, is_csv):
    """Whether a Markdown file's only table lines are inside <!-- -->, one of them with an id column."""
    return bool(not is_csv and results_tables(text, False) and not has_table_line(text))


def results_rows(root, rel):
    """(status, rows, warns): the rows of the results file at rel by their id column.

    Status: unset, outside, not a file, no id column, ok. rows maps an id to the row's stripped cells."""
    if not rel:
        return "unset", {}, []
    path, problem = fig_inside(root, rel)
    if problem == "outside":
        return "outside", {}, []
    if problem:
        return "not a file", {}, []
    try:
        if not path.is_file():
            return "not a file", {}, []
    except OSError:
        return "not a file", {}, []
    text = results_text(path)
    if text is None:
        return "not a file", {}, []
    is_csv = path.suffix.lower() == ".csv"
    tables = [(t["col"], [cells for _, cells in t["rows"]])
              for t in results_tables(text, is_csv, skip_comments=True, as_written=True)]
    if not tables and not only_commented_table(text, is_csv):
        return "no id column", {}, []
    rows, warns, seen = {}, [], set()
    for col, body in tables:
        for cells in body:
            rid = cells[col].replace("`", "").strip() if col < len(cells) else ""
            if not rid:
                continue
            if rid in rows:
                if rid not in seen:
                    seen.add(rid)
                    warns.append(f"figures: {safe(rel)}: duplicate row id {safe(rid)} (the first one is used)")
                continue
            rows[rid] = cells
    return "ok", rows, warns


def results_values(root, rel):
    """What the number check reads from the results file at rel.

    Returns {"status", "values", "sources", "warns", "dups"}. Status: unset, outside, not found,
    folder, not a file, no id column, no rows (the only table is commented out), ok. values maps an id to {"value": cell, "tokens", "line"}
    for the tables with both id and value columns (the first row of a duplicate id wins);
    sources lists {"line", "spans"} for each Source line of a Markdown file; dups lists
    (id, first line, line)."""
    out = {"status": "ok", "values": {}, "sources": [], "warns": [], "dups": [], "no_value": set()}
    if not rel:
        out["status"] = "unset"
        return out
    path, problem = fig_inside(root, rel)
    if problem == "outside":
        out["status"] = "outside"
        return out
    try:
        if problem:
            out["status"] = "not a file"
        elif not path.exists():
            out["status"] = "not found"
        elif path.is_dir():
            out["status"] = "folder"
        elif not path.is_file():
            out["status"] = "not a file"
        else:
            text = results_text(path)
            if text is None:
                out["status"] = "not a file"
    except OSError:
        out["status"] = "not a file"
    if out["status"] != "ok":
        return out
    shown = safe(rel)
    is_csv = path.suffix.lower() == ".csv"
    tables = results_tables(text, is_csv, skip_comments=True)
    if not tables:
        # a table that is only inside <!-- --> (the untouched template) is "no rows yet", not a missing table
        out["status"] = "no rows" if only_commented_table(text, is_csv) else "no id column"
        return out
    for t in tables:
        if "value" not in t["names"]:
            for _, cells in t["rows"]:
                if t["col"] < len(cells) and cells[t["col"]].replace("`", "").strip():
                    out["no_value"].add(cells[t["col"]].replace("`", "").strip())
            out["warns"].append(f"numbers: {shown}:{t['line']}: the table has an id column but no value column")
            continue
        vcol = t["names"].index("value")
        for n, cells in t["rows"]:
            rid = cells[t["col"]].replace("`", "").strip() if t["col"] < len(cells) else ""
            if not rid:
                continue
            if rid in out["values"]:
                out["dups"].append((rid, out["values"][rid]["line"], n))
                continue
            cell = cells[vcol] if vcol < len(cells) else ""
            out["values"][rid] = {"value": cell, "tokens": value_tokens(cell), "line": n}
            if not cell.strip():
                out["warns"].append(f"numbers: {shown}:{n}: row {safe(rid)} has an empty value")
    if not is_csv:
        in_comment = False
        for n, line in enumerate(text.splitlines(), 1):
            if in_comment:
                in_comment = "-->" not in line
                continue
            line = re.sub(r"<!--.*?-->", " ", line)
            if "<!--" in line:
                in_comment = True
                line = line[:line.index("<!--")]
            if NUM_SOURCE.match(line):
                out["sources"].append({"line": n, "spans": re.findall(r"`([^`]+)`", line)})
    return out


def figure_stamp(root, entry, rows, budget):
    """The current stamp of an entry, or None when a file or row could not be used.

    rows maps a results row id to its cells. budget is {"left": bytes, "hit": bool}; a file
    that would pass it is not hashed. Files are only opened to hash their bytes."""
    names = sorted({p for p in ([entry["script"]] if not entry["external"] else []) + entry["inputs"]})
    h = hashlib.sha256()
    for name in names:
        path, problem = fig_inside(root, name)
        try:
            if problem or not path.is_file():
                return None
            size = path.stat().st_size
            if size > FIG_MAX_FILE:
                return None
            if size > budget["left"]:
                budget["hit"] = True
                return None
            with open(path, "rb") as f:
                data = f.read(FIG_MAX_FILE + 1)
        except (OSError, ValueError):
            return None
        budget["left"] -= len(data)
        h.update(b"file\0" + name.encode("utf-8") + b"\0" + data.replace(b"\r\n", b"\n") + b"\0")
    for rid in sorted(set(entry["rows"])):
        h.update(b"row\0" + rid.encode("utf-8") + b"\0" + "\x1f".join(rows[rid]).encode("utf-8") + b"\0")
    return "sha256:" + h.hexdigest()[:16]


def figures_report(root, rel, figures, results_rel):
    """(warns, INFO text lines, JSON object or None) for the figures manifest at rel."""
    status, entries, warns = read_manifest(root, rel)
    if status in ("off", "missing"):
        return [], [], None
    shown = safe(rel)
    data = {"manifest": rel, "entries": [], "uncovered": []}
    if status == "unusable":
        return warns, [], data
    rstatus, rows, rwarns = ("unset", {}, [])
    if any(e["rows"] and not e["external"] for e in entries):
        rstatus, rows, rwarns = results_rows(root, results_rel)
        warns.extend(rwarns)
    budget = {"left": FIG_MAX_TOTAL, "hit": False}
    counts = {"current": 0, "changed": 0, "not stamped": 0, "external": 0, "unchecked": 0}
    for e in entries:
        where = f"figures: {shown}:{e['line']}: {safe(e['id'])}:"
        problems = []
        if not e["output"]:
            warns.append(f"{where} no output")
        current = None
        if e["external"]:
            state = "external"
        else:
            if not e["script"]:
                problems.append("no script (write external: <where it came from> if no script made it)")
            parts = ([("script", e["script"])] if e["script"] else []) + [("input", i) for i in e["inputs"]]
            for kind, p in parts:
                path, problem = fig_inside(root, p)
                try:
                    if problem == "outside":
                        problems.append(f"{kind} {safe(p)} is outside the project; not read")
                    elif problem or not path.exists():
                        problems.append(f"{kind} {safe(p)} not found")
                    elif not path.is_file():
                        problems.append(f"{kind} {safe(p)} is a folder; name the files")
                    elif path.stat().st_size > FIG_MAX_FILE:
                        problems.append(f"{kind} {safe(p)} is larger than 64 MiB; not stamped")
                except OSError:
                    problems.append(f"{kind} {safe(p)} cannot be read")
            if e["rows"]:
                if rstatus != "ok":
                    why = {"unset": 'rows are listed but "results" is not set',
                           "outside": f"rows are listed but {safe(results_rel)} is outside the project; not read",
                           "not a file": f"rows are listed but {safe(results_rel)} is not a file",
                           "no id column": f"rows are listed but {safe(results_rel)} has no id column"}[rstatus]
                    problems.append(why)
                else:
                    problems.extend(f"results row {safe(r)} not in {safe(results_rel)}"
                                    for r in sorted(set(e["rows"])) if r not in rows)
            if not problems:
                current = figure_stamp(root, e, rows, budget)
                if current is None and not budget["hit"]:
                    problems.append("a file could not be read; not stamped")
            if problems or current is None:
                state = "unchecked"
            elif not re.fullmatch(r"sha256:[0-9a-f]{16}", e["stamp"]):
                state = "not stamped"
                problems.append(f"not stamped yet; current stamp {current}")
            elif e["stamp"] == current:
                state = "current"
            else:
                state = "changed"
                problems.append(f"script, inputs or rows changed since the figure was made "
                                f"(stamp {safe(e['stamp'])}, now {current}); rebuild the figure, "
                                f"then copy the new stamp into the row")
        counts[state] += 1
        warns.extend(f"{where} {p}" for p in problems)
        data["entries"].append({"id": e["id"], "line": e["line"], "output": e["output"], "script": e["script"],
                                "inputs": e["inputs"], "rows": e["rows"], "stamp": e["stamp"],
                                "current": current, "state": state})
    if budget["hit"]:
        warns.append("figures: 256 MiB hashed; later entries were not stamped")
    # Coverage: every figure in the tex must be the output of some entry.
    outputs = set()
    for e in entries:
        for o in e["output"]:
            outputs.add(fig_key(o))
            outputs.add(fig_key(posixpath.splitext(o)[0]))
    folder = fig_key(posixpath.dirname(fig_path(rel)))
    for f in figures:
        t = f["target"].replace("\\", "/")
        if f["kind"] == "input":
            found = fig_key(f["found"])
            if not folder or not found.startswith(folder + "/"):
                continue  # an \input outside the manifest's folder is not a figure
            cands = {found, fig_key(fig_path(t))}
        else:
            here = posixpath.dirname(f["file"])
            cands = {fig_key(fig_path(t)), fig_key(fig_path(posixpath.join(here, t))),
                     fig_key(fig_path(posixpath.join(f.get("main", ""), t)))}
        if not cands & outputs:
            warns.append(f"figures: {safe(f['file'])}:{f['line']}: {safe(f['target'])} has no entry in {shown}")
            data["uncovered"].append({"file": f["file"], "line": f["line"], "target": f["target"]})
    extra = f", {counts['unchecked']} unchecked" if counts["unchecked"] else ""
    lines = [f"INFO  {len(entries)} figures in {shown}: {counts['current']} current, {counts['changed']} changed, "
             f"{counts['not stamped']} not stamped, {counts['external']} external{extra}"]
    for e in entries:
        if e["external"]:
            lines.append(f"       {safe(e['id'])}: {safe(e['script'])}")
    return warns, lines, data


SOURCE_MAX_MATCHES = 1000
SOURCE_MAX_LISTED = 20000  # folder entries looked at for one wildcard
SOURCE_OPTION_EXT = re.compile(r"\.[A-Za-z][A-Za-z0-9]*$")
SOURCE_EXT = re.compile(r"\.[A-Za-z0-9]*[A-Za-z][A-Za-z0-9]*$")


def source_exists(root, path):
    """True when path names something inside the project; a rooted path is never touched on disk."""
    if fig_rooted(path):
        return False
    try:
        real = (root / path).resolve()
        real.relative_to(root.resolve())
        return real.exists()
    except (OSError, RuntimeError, ValueError):
        return False


def source_paths(root, spans):
    """The file paths named in the backticked spans of a Source line.

    A span with a space is one path when that file is in the project (data/run 1.csv); otherwise it
    is read as a command, and its words are checked one by one, leaving out options and words
    without a "/" or a file extension (python3.11 and 0.001 have none). Any word after an option
    may be one of its values (--models org/a org/b): the one right after it is left out unless
    it has a "/", and a later one with a "/" is kept only when it has an extension that starts
    with a letter (not opt-1.3b), is in the project, or can only be a path (rooted, "./", "../",
    or ending in "/")."""
    out = []
    for span in spans:
        span = span.strip()
        whole = span.replace("\\", "/")
        if " " in span and source_exists(root, whole):
            out.append(whole)
            continue
        words = span.split()
        options = False
        for i, tok in enumerate(words):
            if tok.startswith("-") or "://" in tok:
                options = options or tok.startswith("-")
                continue
            sep = "/" in tok or "\\" in tok
            if i > 0 and words[i - 1].startswith("-") and not sep:
                continue  # an option's value
            if options and sep:
                path = tok.replace("\\", "/")
                clear = fig_rooted(path) or path.startswith(("./", "../")) or path.endswith("/")
                if not (clear or SOURCE_OPTION_EXT.search(tok) or source_exists(root, path)):
                    continue  # an option's value with a slash, such as a model name
            if not sep and not SOURCE_EXT.search(tok):
                continue
            if i == 0 and len(words) > 1 and not sep and re.match(r"(?:python|py|node|bash|sh|Rscript|julia)", tok):
                continue  # the command word
            out.append(tok.replace("\\", "/"))
    return out


def under_sources(path, sources):
    """Whether a path inside the project lies under some local sources entry."""
    key = fig_key(fig_path(path))
    for entries in sources.values():
        for e in entries:
            if e.strip().lower().startswith(("http://", "https://")):
                continue
            if e.strip().replace("\\", "/") in (".", "./"):
                return True  # the project root covers every path
            ek = fig_key(fig_path(e))
            if ek and (ek == "." or key == ek or key.startswith(ek + "/")):
                return True
    return False


def source_matches(root, pattern):
    """(the paths, relative to the root, that a wildcard Source path matches, whether the pattern
    led out of the project, whether the listing was cut short).

    A folder is resolved before it is listed, so nothing outside the project is ever listed.
    "**" stands for any number of folders; names starting with "." need a "." in the pattern."""
    base = root.resolve()
    out, left, budget = [], False, SOURCE_MAX_LISTED

    def inside(rel):
        nonlocal left
        try:
            (base / rel).resolve().relative_to(base)
            return True
        except ValueError:
            left = True
            return False

    def entries(rel, part):
        nonlocal budget
        if budget <= 0 or not (base / rel).is_dir():
            return
        with os.scandir(base / rel) as found:
            for e in found:
                budget -= 1
                if budget < 0:
                    return
                if not e.name.startswith(".") or part.startswith("."):
                    yield e.name

    frontier = [""]
    for part in pattern.split("/"):
        nxt, seen = [], set()
        if part == "**":
            stack = list(reversed(frontier))
            while stack and len(nxt) < SOURCE_MAX_MATCHES:
                rel = stack.pop()
                if not inside(rel):
                    continue
                real = (base / rel).resolve()
                if real in seen:
                    continue
                seen.add(real)
                nxt.append(rel)
                stack.extend(posixpath.join(rel, n) for n in entries(rel, part) if (base / rel / n).is_dir())
        else:
            wild = any(c in part for c in "*?[")
            for rel in frontier:
                if not inside(rel):
                    continue
                if wild:
                    nxt.extend(posixpath.join(rel, n) for n in entries(rel, part) if fnmatch.fnmatch(n, part))
                elif inside(posixpath.join(rel, part)) and (base / rel / part).exists():
                    nxt.append(posixpath.join(rel, part))
        frontier = nxt[:SOURCE_MAX_MATCHES]
    if pattern.split("/")[-1] == "**":
        out = [f for f in frontier if f]
    else:
        out = [f for f in frontier if inside(f)]
    return out, left, budget < 0


def source_problem(root, path, sources):
    """The WARN text for one Source path, or None when it is fine.

    A rooted, drive or UNC path is never touched on disk; a path that is not found gets no
    sources-folder check. A path with * ? or [ that names no file itself is a wildcard: it
    needs a match, and every match must lie under a sources folder."""
    shown = safe(path)
    if fig_rooted(path):
        return f"Source path {shown} is outside the project"
    try:
        if any(c in path for c in "*?[") and not source_exists(root, path):
            pattern = posixpath.normpath(path)
            if pattern.split("/")[0] == "..":
                return f"Source path {shown} is outside the project"
            matches, left, cut = source_matches(root, pattern)
            if not matches and left:
                return f"Source path {shown} is outside the project"
            if not matches and cut:
                return f"Source path {shown} could not be checked"
        else:
            real = (root / path).resolve()
            try:
                real.relative_to(root.resolve())
            except ValueError:
                return f"Source path {shown} is outside the project"
            matches = [path] if real.exists() else []
    except (OSError, RuntimeError, ValueError):
        return f"Source path {shown} could not be checked"
    if not matches:
        return f"Source path {shown} not found"
    if all(under_sources(m, sources) for m in matches):
        return None
    return f"Source path {shown} is not under a sources folder (data, analysis, code or method)"


def numbers_report(root, rel, sources, num_lines, num_tags, fig_warns):
    """(warns, INFO text lines, JSON object) for the number check. Never a FAIL."""
    res = results_values(root, rel)
    status, values = res["status"], res["values"]
    shown = safe(rel)
    total = sum(len(l["tokens"]) for l in num_lines)
    warns, lines = [], []
    data = {"results": {"path": rel, "status": status}, "tags": [], "unmatched": [],
            "untagged_matched": [], "sources": []}
    if status != "ok":
        if status == "not found":
            pass  # the existing "results: ... not found" WARN is the only one
        elif status == "no rows" and not num_tags:
            pass  # the untouched template: nothing to check yet, so no WARN
        else:
            why = {"unset": 'the "results" key is not set',
                   "outside": f"{shown} is outside the project",
                   "folder": f"{shown} is a folder",
                   "not a file": f"{shown} is not UTF-8 or over 64 MiB",
                   "no id column": f"{shown} has no table with an id column",
                   "no rows": f"{shown} has no rows yet (its only table is commented out)"}[status]
            warns.append(f"numbers: {why}; numbers not checked")
        for t in num_tags:
            data["tags"].append({"file": t["file"], "line": t["line"], "id": t["id"], "covers": t["covers"],
                                 "expected": None, "ok": None})
        lines.append("INFO  numbers: results file not found; tags not checked; " + f"{total} in the tex"
                     if status == "not found" else f"INFO  numbers: {total} in the tex; not compared with the results file")
        return warns, lines, data
    row_warns = list(res["warns"])
    for rid, first, n in res["dups"]:
        if f"figures: {shown}: duplicate row id {safe(rid)} (the first one is used)" not in fig_warns:
            row_warns.append(f"numbers: {shown}:{n}: duplicate row id {safe(rid)} (first on line {first})")
    warns.extend(sorted(row_warns, key=lambda w: int(re.search(r":(\d+):", w[len("numbers:"):]).group(1))))
    on_line = {(l["file"], l["line"]): l for l in num_lines}
    tagged = {}  # (file, line) -> the value tokens of the rows tagged on it
    bad = 0
    for t in num_tags:
        where = f"numbers: {safe(t['file'])}:{t['line']}:"
        row = values.get(t["id"])
        entry = {"file": t["file"], "line": t["line"], "id": t["id"], "covers": t["covers"],
                 "expected": row["value"] if row else None, "ok": False}
        data["tags"].append(entry)
        if t["covers"] is None:
            warns.append(f"{where} tag {safe(t['id'])} covers no line")
        elif row is None:
            if t["id"] not in res["no_value"]:  # a row of a table with no value column has the table's WARN
                warns.append(f"{where} tag names {safe(t['id'])}, which is not in {shown}")
        elif not row["value"].strip():
            pass  # the empty row has its own WARN
        elif read_numbers(row["value"])[1]:
            warns.append(f'{where} tag names {safe(t["id"])}, whose value "{safe(row["value"])}" has a power of ten '
                         "that could not be read; not compared")
        elif not row["tokens"]:
            warns.append(f'{where} tag names {safe(t["id"])}, whose value "{safe(row["value"])}" holds no number')
        else:
            line = on_line.get((t["file"], t["covers"]), {})
            toks = line.get("pool", [])
            tagged.setdefault((t["file"], t["covers"]), set()).update(row["tokens"])
            sure = line.get("sure", [])
            if holds_value(row["value"], row["tokens"], sure, line.get("fractions", [])):
                entry["ok"] = True
            elif line.get("unread") and any(
                    "e" in x or "^" in x or (has_number(x, toks) and not has_number(x, sure)) for x in row["tokens"]):
                # the unread power could be part of the value: it has one too, or its number stands with it
                warns.append(f"{where} tag {safe(t['id'])} not compared: the line has a power of ten that could "
                             "not be read")
            else:
                shown_toks = ", ".join(safe(x) for x in toks[:NUM_SHOWN]) + (", ..." if len(toks) > NUM_SHOWN else "")
                warns.append(f"{where} tag {safe(t['id'])} expects {safe(row['value'])}; the line has "
                             f"{shown_toks or 'no numbers'}")
        if not entry["ok"]:
            bad += 1
    known = {x for v in values.values() for x in v["tokens"]}
    known_sci = [x for x in known if "e" in x or "^" in x]  # a plain number can only equal these by value

    def in_results(x):
        return x in known or has_number(x, known if "e" in x or "^" in x else known_sci)

    n_tagged = len(num_tags)
    n_match = n_none = 0
    for l in num_lines:
        tg = tagged.get((l["file"], l["line"]), set())
        rest = [x for x in l["tokens"] if not has_number(x, tg)]
        match = [x for x in rest if in_results(x)]
        none = [x for x in rest if not in_results(x)]
        n_match += len(match)
        n_none += len(none)
        if match:
            data["untagged_matched"].append({"file": l["file"], "line": l["line"], "tokens": match})
        if none:
            data["unmatched"].append({"file": l["file"], "line": l["line"], "tokens": none})
    lines.append(f"INFO  numbers: {total} in the tex; {n_tagged} tagged ({bad} do not match), {n_match} untagged "
                 f"match a results value, {n_none} match none" + (":" if n_none else ""))
    for u in data["unmatched"][:NUM_MAX_LISTED]:
        lines.append(f"       {safe(u['file'])}:{u['line']}: " + ", ".join(safe(x) for x in u["tokens"]))
    if len(data["unmatched"]) > NUM_MAX_LISTED:
        lines.append(f"       ... and {len(data['unmatched']) - NUM_MAX_LISTED} more")
    for src in res["sources"]:
        for p in dict.fromkeys(q for q in source_paths(root, src["spans"])):
            problem = source_problem(root, p, sources)
            data["sources"].append({"line": src["line"], "path": p, "problem": problem})
            if problem:
                warns.append(f"numbers: {shown}:{src['line']}: {problem}")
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
        warns.extend(f"sources.{kind}: {p} not found" for p in paths
                     if not (kind == "code" and p.lower().startswith(("http://", "https://")))
                     and not (root / p).exists())
    if cfg["codebook"]:
        warns.extend(codebook_warns(root, cfg["codebook"], cfg["sources"].get("data", [])))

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

    tex = {"seen": set(), "files": [], "fails": fails, "warns": warns, "used": used, "no_loc": no_loc, "markers": [], "figures": [],
           "numbers_on": cfg["numbers"], "num_lines": [], "num_tags": []}
    for rel in cfg["tex"]:
        path = root / rel
        if path.is_file():
            tex["main"] = posixpath.dirname(rel.replace("\\", "/"))  # LaTeX finds graphics from the main file's folder
            scan_tex(root, path, entries, tex)
        else:
            fails.append(f"{rel}: tex missing")

    status, oi_items, oi_warns = read_register(root, cfg["open_items"])
    more_warns, oi_lines, oi_data = open_items_report(cfg["open_items"], status, oi_items, tex["markers"])
    warns.extend(oi_warns + more_warns)

    fig_warns, fig_lines, fig_data = figures_report(root, cfg["figures_manifest"], tex["figures"], cfg["results"])
    warns.extend(fig_warns)

    num_lines, num_data = [], None
    if cfg["numbers"]:
        num_warns, num_lines, num_data = numbers_report(root, cfg["results"], cfg["sources"], tex["num_lines"],
                                                        tex["num_tags"], fig_warns)
        warns.extend(num_warns)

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
            **({"figures": fig_data} if fig_data is not None else {}),
            **({"numbers": num_data} if num_data is not None else {}),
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
    for x in oi_lines + fig_lines + num_lines:
        print(x)
    for f in fails:
        print("FAIL ", f)
    print("RESULT:", "FAIL" if fails else "PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
