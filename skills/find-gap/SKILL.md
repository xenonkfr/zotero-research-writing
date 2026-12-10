---
name: find-gap
description: Runs a research-gap and prior-work check. Searches the project's Zotero collection first, then the literature, and writes one dated check file to checks/ with a verdict per claim. It never edits the plan, the bib files or Zotero. Use when the user asks to "find a research gap", "check prior work", "is this novel", "has anyone done X", "run a gap check", "search related work", "check novelty claims", or runs /find-gap.
argument-hint: <topic, or path to a file holding the claims>
disable-model-invocation: true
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

- Check `zotero_get_search_database_status` once.
  - Semantic search installed: run both searches. Run `zotero_semantic_search` with 3–6 phrasings per claim (run `zotero_update_search_database` first if the database is empty or stale). Run `zotero_search_items` on exact terms (tool names, acronyms, system names). Merge the results and deduplicate by item key.
  - Keyword calls use `qmode="everything"` and one term or short phrase per query. The default mode matches only title, creators and year, and every extra word narrows the match.
  - Pass `search_all_libraries=True` to both searches so group libraries are covered. Record the library of each hit. Writes elsewhere in the plugin still go only to the configured collection.
  - If the status shows passage-level records (read it again after an update), also run `zotero_semantic_search` with `level="passages"` on the same phrasings. Passage hits give a page and section; article hits do not.
  - If the status shows 0 passage-level records, write "metadata-only index; PDF passages not searched" in Limits and give the user the command `zotero-mcp update-db --fulltext`. Do not run a full-text build yourself.
  - Semantic search not installed: use `zotero_search_items` only, with the same arguments. Write in Limits: "library searched by keyword only (titles, authors, abstracts); no topic matching and no PDF passages".
- If the Zotero tools fail to connect, ask the user to open Zotero desktop; do not skip the library search silently.
- `zotero_get_collection_items` with `zotero.collection_key` from `research.config.json` for a full list. If the key is empty or the call fails, tell the user to run `/research-init bind`, and record in Limits that the collection was not listed.
- For each hit that bears on a claim, read the relevant part (`zotero_get_item_fulltext`, or `zotero_read_pdf_pages` for page-exact locations) and note the exact location. `zotero_get_item_fulltext` stops after the first 10 pages and marks the result `TRUNCATED`; read the rest with `zotero_read_pdf_pages` from the page it names.
- For leads, run `zotero_semantic_search` with the title and abstract of each of the 2–3 closest items as the query. If an item has no abstract in Zotero, take it from the first page of its PDF.

## 3. Search the literature

Plan the queries before running them: claim keywords × setting × method, 8–20 queries in all. Record each query and its hit count for the Limits section.

- **arXiv API**: `https://export.arxiv.org/api/query?search_query=...&sortBy=submittedDate&max_results=50`. Wait at least 3 s between requests; on HTTP 429, back off and retry, then fall back to `arxiv.org/list` pages.
- **Crossref** (`https://api.crossref.org/works?query=...`) for published versions and non-arXiv venues.
- **Semantic Scholar** for paper search (`https://api.semanticscholar.org/graph/v1/paper/search?query=...`) and citation chasing.
  - Seeds are the 3–5 closest works: new finds, works already in the bib, and any the user names.
  - Forward: `/graph/v1/paper/{id}/citations`. Backward: `/graph/v1/paper/{id}/references`. Use `fields=title,year,externalIds` and a `limit`. `{id}` can be `ARXIV:<id>` or `DOI:<doi>`, so no lookup is needed. Results are under `data[].citingPaper` and `data[].citedPaper`.
  - Get each seed's totals from `/graph/v1/paper/{id}?fields=title,citationCount,referenceCount`. If a seed has more citers than the `limit`, record in Limits how many were screened out of how many.
  - Screen by title, then read the abstracts of the relevant ones.
  - Without an API key, wait at least 5 s between requests. On HTTP 429, back off (10 s, 20 s, 40 s, then 60 s) and retry. If a request still fails after about 5 minutes, go on with arXiv and Crossref and record it in Limits.
- **Venue accepted-paper pages** for the main venues in the field this year and last (ask the user which venues if `research.config.json` has no `venues` list). These pages list hundreds of titles and are too long for one fetch: download the page and extract the titles, screen every title, then read the abstracts of the matches. Record in Limits the venue, year and number of titles screened.
- **Web search** for industry and vendor work when the claim concerns deployed systems. Name the products and vendors in the query; generic queries return mostly papers. Open each source before using it: a search snippet is not text read in this session.

For each candidate that might affect a claim, read at least the abstract, and the section that matters. Record the exact location. Exclude works already in the bib files.

Pick the 3–5 closest works after this search, from the library hits and the new finds together. For them, full text is required: the Zotero PDF if there is one, else `https://arxiv.org/html/<id>`, else the PDF. Abstract-only is fine for the rest. A close work whose full text cannot be opened goes in Limits.

To stay inside the context budget on large searches, delegate batches of queries to subagents that return only a table (work, link, one line of relevance, location), then read the top candidates yourself.

## 4. Write the check file

File: `checks/<today YYYY-MM-DD>-<topic-slug>.md`. Never overwrite an existing file. Use the structure in `${CLAUDE_SKILL_DIR}/references/check-template.md`:

1. Verdict per claim: open / partly covered / covered, with a one-line reason. Each line states whether it rests on full text or on abstracts only.
2. New works: work with link, what it does, difference from the project, location, and the depth read (full text or abstract).
3. Notes on works already cited (only if the search changed how one should be read).
4. Suggested plan edits, not applied.
5. Limits: every query with its hit count, the seeds with their citation and reference counts (and how many were screened), close works whose full text could not be opened, pages that could not be opened, venues not covered, and the search-index note from section 2 when it applies.

## 5. Report

Give the user the file path, the verdict table in 3–5 lines, and the next step: `/add-papers` for works worth adding, then `/ingest-check <file>`.
