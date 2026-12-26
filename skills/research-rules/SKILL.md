---
name: research-rules
description: 'Rules for source-verified research projects. Sets the [@key, location] citation format, the legend symbols, how sources must be opened and logged, and the Zotero rules (metadata only, linked PDFs, never uploaded). Use whenever work touches a directory with research.config.json, plan.md, verification.md, bib/ or LaTeX paper files (main.tex, \cite keys, .bib), or when the user asks to "cite a paper", "verify a claim", "fact-check the plan", "add a source", "check a reference" or "update the bibliography", or works with Zotero items or BibTeX keys.'
---

# Research rules

These rules hold in every project that uses this plugin. A project's own `CLAUDE.md` can add rules; it cannot loosen these.

## Project files

Read `research.config.json` at the project root first. It names the files, the Zotero collection (bound by `zotero.collection_key`), and the local PDF folder. The defaults (created by `/research-init`) are:

| Path | Purpose |
| --- | --- |
| `plan.md` | The research plan. Single source of truth |
| `decisions.md` | One dated row per decision, with the reason |
| `open-items.md` | Optional. The open-items register: one row per thing the paper still needs, with a stable id (`OI-n`), a state and the reviews that raised it. Format: `references/open-items-format.md` |
| `verification.md` | Dated fact-check passes on the plan, plus pointers to `checks/` |
| `checks/YYYY-MM-DD-<topic>.md` | Standalone research checks. Immutable once committed |
| `bib/references_papers.bib` | Papers and preprints |
| `bib/references_web.bib` | Blogs, docs, theses, tools, datasets |
| `bib/bib_verification_log.md` | Where each bib entry's metadata came from |
| the `tex` files (e.g. `main.tex`) | Optional. The paper source. The checker reads these too |
| the `results` file (e.g. `results.md`) | Optional. The only source of numbers in the paper. Format: `references/results-format.md` |
| the `sources` paths | Optional. `sources.method`: files that describe the method, read together with the plan's Method section. `sources.data`, `sources.analysis` and `sources.code`: where figure data, the analysis scripts that make the results file, and the experiment code (a path or a repo link) live |
| the `codebook` file | Optional. A table that says what each data column means (`templates/codebook.md`). The checker warns about `.csv` columns under `sources.data` that it does not define. A column with no written meaning is not interpreted in the paper |
| `reviews/` | Optional. Mock reviews saved by `/mock-review` |
| `worklog.md` | Optional. What each `/revise` round changed or declined |
| `figures/` | Optional. Figure files and their plotting scripts. `figures/manifest.md` (key `figures_manifest`) records what made each figure (`templates/figures-manifest.md`) |

## Rules

1. **One plan.** Never edit the plan without a matching `decisions.md` row in the same commit.
2. **Legend.** The symbols mean the same in every file: ✓ verified at source · ✎ corrected · ⚠ caveat · ? not verified · ◇ planned target or design choice.
3. **Facts need a source opened in this session.** Never state a number, date, author, venue or result from memory. Open the PDF or page, then write the claim.
4. **Citation format** in the plan and verification docs: `[Name](url) [@key, location]`. Location = section, table, figure, page, appendix or "abstract", wherever the claim can be checked. Several sources: `[@a, §2; @b, Table 1]`. Several locations in one source: `[@a, abstract, Table 9]`. Every new or changed claim needs a location. In the configured `tex` files, every `\cite` carries a `% [@key, location]` comment on the same line or directly above it, or uses `\cite[location]{key}` for a single key. A missing source is written `% TODO cite: Author (Exact Title)` and blocks commits until it is resolved. Details and edge cases: `references/citation-format.md`.
5. **Bib entries come from fetched metadata** (arXiv API, Crossref, publisher BibTeX such as usenix.org, or the page itself), never typed from memory. Log each entry's source in `bib/bib_verification_log.md`. Procedure: `references/bib-metadata.md`.
6. **Non-citation links.** Venue, CFP and deadline pages that are not sources go in `non_citation_urls` in `research.config.json`, not in `bib/`.
7. **`checks/` files are never edited after commit.** Corrections go in `verification.md`.
8. **Web sources** get a dated PDF snapshot linked in Zotero before they are cited, and claims from them quote the page text in `verification.md`. Procedure: `references/web-snapshots.md`.
9. **The checker gates commits.** Run `/check-citations` (or `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` from the project root) until it prints `RESULT: PASS` before every commit that touches the docs, the bib files or the `tex` files listed in `research.config.json`.
10. **Paper writing.** For any work on the paper (outline, drafting, figures, review, revision, formatting), read `references/paper-writing.md` first. It holds the rules every writing skill follows.

## Zotero

The library is reached through the plugin's Zotero MCP server: reads go through Zotero desktop, writes through the web API. Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`. Full rules and the reasons for them: `references/zotero-storage.md`. In short:

- **Read local first.** Before fetching a source from the web, look for it in the configured collection (`zotero_semantic_search`, `zotero_search_items`) and read the linked PDF (`zotero_get_item_fulltext`, `zotero_read_pdf_pages`, or the file in `zotero.pdf_folder`).
- **Add metadata only.** Add with `zotero_add_item`: `source` is the DOI, else the arXiv URL. Always pass `attach_mode="none"`, because the default `auto` attaches an open-access PDF, and `if_exists="file"` so nothing is duplicated.
- **Never upload files** to Zotero's online storage. After adding items, tell the user to select them in Zotero desktop and run **Find Available PDFs**, so their file manager (e.g. Attanger) stores the PDFs as linked files in the synced folder.
- **Never delete or merge Zotero items** without asking.

## Workflows in this plugin

| Command | Use |
| --- | --- |
| `/research-init [--paper]` | Set up a new project (config, docs, bib, Zotero collection). In a directory that already has `.tex` or `.bib` files it adopts them without changing anything. `--paper` adds a LaTeX paper template |
| `/research-init bind [collection name]` | Check which Zotero collection the project is tied to, or tie it to another one |
| `/find-gap <topic or claims file>` | Gap check: Zotero library + literature search, written to `checks/` |
| `/add-papers <ids, DOIs, URLs or query>` | Fetch metadata, write bib + log, add to Zotero metadata-only |
| `/ingest-check <checks/file.md>` | Bring a check into the plan, verification log and bib, then commit |
| `/check-citations` | Run the citation checker and fix what it reports |
| `/outline` | Write the paper outline and plotting plan from the plan and the results file |
| `/draft-section <section>` | Draft one section of the paper with cited, located sources |
| `/figure <figure_id>` | Make one figure from the plotting plan, with its script and data source |
| `/mock-review` | Review the paper read-only (rubric scores, weaknesses, questions) and save the review as a new file in `reviews/` |
| `/audit-citations [--section <name>]` | For each cited sentence in one section, check that the cited PDF holds a supporting quote; report in `audits/`; appends one line of counts to `audits-log.md`. Changes nothing else |
| `/revise <reviews/file.md>` | Apply a saved review with targeted edits, log it in `worklog.md`, and link each unmet request to an item in `open-items.md` |
| `/format-check` | Layout only: compile log, page limit and anonymity settings; never changes content or citations |
