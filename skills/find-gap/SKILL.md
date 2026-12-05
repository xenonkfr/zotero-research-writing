---
name: find-gap
description: Runs a research-gap and prior-work check. Searches the project's Zotero collection first, then the literature, and writes one dated check file to checks/ with a verdict per claim. It never edits the plan, the bib files or Zotero. Use when the user asks to "find a research gap", "check prior work", "is this novel", "has anyone done X", "run a gap check", "search related work", "check novelty claims", or runs /find-gap.
argument-hint: <topic, or path to a file holding the claims>
---

# Find a research gap

Write a gap check for `$ARGUMENTS`. Follow the `research-rules` skill throughout; above all, every statement about a paper comes from text opened in this session, with its location.

**Read-only.** Do not edit the plan, `verification.md`, bib files or Zotero, and do not commit. The output is one new file that the user brings in with `/ingest-check`.

## 1. Pin down the claims

- If `$ARGUMENTS` is a file, read it. Otherwise read the plan named in `research.config.json` and find the parts on `$ARGUMENTS` (novelty claims, research questions, contributions).
- Write the claims to test as a numbered list of short, falsifiable sentences, e.g. "No prior work attacks X with Y in setting Z." If there are none, propose 1–3 and confirm them with the user before searching.
- List the keys already in the configured bib files. Works already cited are background, not new findings.

## 2. Search the Zotero library first

The user's library is the cheapest and most trusted source. Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`.

- Check `zotero_get_search_database_status`. If semantic search is installed, run `zotero_semantic_search` with 3–6 phrasings per claim (run `zotero_update_search_database` first if the database is empty or stale). If it is not installed, use `zotero_search_items` with keyword phrasings instead and record that in Limits.
- If the Zotero tools fail to connect, ask the user to open Zotero desktop; do not skip the library search silently.
- `zotero_get_collection_items` with `zotero.collection_key` from `research.config.json` for a full list. If the key is empty or the call fails, tell the user to run `/research-init bind`, and record in Limits that the collection was not listed.
- For each hit that bears on a claim, read the relevant part (`zotero_get_item_fulltext`, or `zotero_read_pdf_pages` for page-exact locations) and note the exact location.
- Look at `zotero_find_related_papers` on the 2–3 closest items for leads.

## 3. Search the literature

Plan the queries before running them: claim keywords × setting × method, 8–20 queries in all. Record each query and its hit count for the Limits section.

- **arXiv API**: `https://export.arxiv.org/api/query?search_query=...&sortBy=submittedDate&max_results=50`. Wait at least 3 s between requests; on HTTP 429, back off and retry, then fall back to `arxiv.org/list` pages.
- **Crossref** (`https://api.crossref.org/works?query=...`) for published versions and non-arXiv venues.
- **Semantic Scholar** (`https://api.semanticscholar.org/graph/v1/paper/search?query=...`) for citation chasing: who cites the closest works.
- **Venue accepted-paper pages** for the main venues in the field this year and last (ask the user which venues if `research.config.json` has no `venues` list).
- **Web search** for industry and vendor work when the claim concerns deployed systems.

For each candidate that might affect a claim, read at least the abstract, and the section that matters. Record the exact location. Exclude works already in the bib files.

To stay inside the context budget on large searches, delegate batches of queries to subagents that return only a table (work, link, one line of relevance, location), then read the top candidates yourself.

## 4. Write the check file

File: `checks/<today YYYY-MM-DD>-<topic-slug>.md`. Never overwrite an existing file. Use the structure in `${CLAUDE_SKILL_DIR}/references/check-template.md`:

1. Verdict per claim: open / partly covered / covered, with a one-line reason.
2. New works: work with link, what it does, difference from the project, location.
3. Notes on works already cited (only if the search changed how one should be read).
4. Suggested plan edits, not applied.
5. Limits: every query with its hit count, pages that could not be opened, venues not covered.

## 5. Report

Give the user the file path, the verdict table in 3–5 lines, and the next step: `/add-papers` for works worth adding, then `/ingest-check <file>`.
