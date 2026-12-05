---
name: check-citations
description: 'Runs the plugin''s citation checker on the Markdown docs and the LaTeX paper, and fixes what it reports. Use when the user asks to "check citations", "run the citation check", "validate the bib", "is the plan citation-clean", "check the \cite keys in the paper", runs /check-citations, or before any commit that changes plan, verification, bib or configured .tex files in a project with research.config.json.'
argument-hint: "[--fix]"
allowed-tools:
  - Read
  - Edit
  - Grep
  - 'Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - 'Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - 'PowerShell(python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
---

# Check citations

From the project root (the directory with `research.config.json`), run:

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"
```

Use `python3` if `python` is not found. The script needs only the standard library.

## Read the result

- `RESULT: PASS`: report the counts (bib entries, citations without a location, uncited entries) in one line.
- `FAIL` lines must be fixed before any commit:
  - **unknown key**: the key is misspelled, or the work needs a bib entry (use the `add-papers` skill; never invent the entry).
  - **link without [@key]**: add the citation, or, if the URL is a venue/CFP page and not a source, add it to `non_citation_urls` in `research.config.json`.
  - **does not match eprint**: the arXiv link points to a different paper than the key. Open both and fix whichever is wrong.
  - **✓ claim with no [@key]**: cite the source with a location, or point to the `verification.md` section that verified it.
  - **duplicate key / unbalanced braces**: fix the bib file.
  - **`<file>:<line>: unknown key \cite{<key>}`** (tex): check the spelling against the bib files, or add the paper with the `add-papers` skill. Never delete a `\cite` to make the checker pass without asking the user.
  - **`<file>:<line>: TODO cite marker: <text>`** (tex): add the paper (with the `add-papers` skill, from fetched metadata), then replace the marker with a `\cite` and a `% [@key, location]` comment after opening the source.
  - **`<rel>: tex missing`**: a file in `tex` does not exist. Fix the path in `research.config.json`, or create the file if it is meant to exist.
  - **`<entry>: citation has no location (strict)`**: `strict` is true, so the backlog is a FAIL. Open each source and add the location (Markdown `[@key, loc]`, or a tex comment or `\cite[loc]{key}`).
- `WARN` lines: report them. A URL that differs from the bib URL needs a fix only if the link is wrong. `\input target not found: x` means a file named in `\input` or `\include` is missing; check the path.
- `INFO` backlog (citations without a location, in Markdown or tex): fix only if `$ARGUMENTS` contains `--fix`, by opening each source and adding the location.

Never edit files in `checks/`. Rerun until PASS, then report.
