# <PROJECT_TITLE>

## Research workflow

This project uses the `zotero-research` plugin. Its `research-rules` skill holds the rules (citation format, legend, source and Zotero rules); this file adds only what is specific to this project.

- Config: `research.config.json` (docs, bib files, Zotero collection "<COLLECTION>", PDF folder `<PDF_FOLDER>`).
- Commands: `/find-gap`, `/add-papers`, `/ingest-check`, `/check-citations`, `/outline`, `/draft-section`, `/figure`, `/mock-review`, `/revise`, `/format-check`.
- Paper rules (numbers, claims, anonymity, citations in LaTeX) are in the `research-rules` skill, `references/paper-writing.md`.
- Read PDFs in the Zotero collection or the PDF folder before fetching anything from the web.
- One commit per ingest, only after `/check-citations` prints `RESULT: PASS`.

## Project notes

<!-- Scope, research questions, target venues and deadlines go in plan.md. Put conventions that are specific to this project here. -->
