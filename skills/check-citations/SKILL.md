---
name: check-citations
description: This skill should be used when the user asks to "check citations", "run the citation check", "validate the bib", "is the plan citation-clean", runs /check-citations, or before any commit that changes plan, verification or bib files in a project with research.config.json. It runs the plugin's citation checker and fixes what it reports.
argument-hint: "[--fix]"
allowed-tools: Bash(python:*), Bash(python3:*), Read, Edit, Grep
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
- `WARN` lines (a URL differs from the bib URL): report them; fix only if the link is wrong.
- `INFO` backlog (citations without a location): fix only if `$ARGUMENTS` contains `--fix`, by opening each source and adding the location.

Never edit files in `checks/`. Rerun until PASS, then report.
