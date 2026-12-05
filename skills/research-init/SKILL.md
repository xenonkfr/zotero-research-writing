---
name: research-init
description: This skill should be used when the user asks to "set up a research project", "start a new research project", "initialize the research workflow", "use the Zotero workflow in this repo", or runs /research-init. It creates research.config.json, the plan, decisions, verification and bib files, and the Zotero collection, without overwriting anything that exists.
argument-hint: "[project title]"
---

# Set up a research project

Set up the current directory as a source-verified research project titled `$ARGUMENTS` (ask for a title if empty).

## 1. Ask (one message, at most these four)

1. Zotero collection name (default: the project title).
2. Local folder where that collection's PDFs are stored as linked files (e.g. `G:\My Drive\Zotero_Library\<collection>`).
3. Main venues to watch for prior work (optional, for `/find-gap`).
4. Whether this directory should be a git repository (if it is not one already).

## 2. Create the files

Copy each file from `${CLAUDE_PLUGIN_ROOT}/templates/` into the project, keeping the relative paths:

```
research.config.json  CLAUDE.md  plan.md  decisions.md  verification.md
bib/references_papers.bib  bib/references_web.bib  bib/bib_verification_log.md
```

- **Never overwrite.** If a file exists, leave it and report it. For an existing `CLAUDE.md`, append the template's "Research workflow" section only if the file does not already mention `research.config.json`.
- Fill the placeholders: `<PROJECT_TITLE>`, `<COLLECTION>`, `<PDF_FOLDER>`, `<TODAY>` (YYYY-MM-DD), and the `venues` list in `research.config.json`. Use forward slashes or escaped backslashes in JSON paths.
- Create an empty `checks/` folder with a `.gitkeep`.

## 3. Zotero

- Look up the collection: `zotero_search_collections` with the name.
- If it is missing, create it with `zotero_create_collection` (this is a write; say so before calling it).
- Put the collection key into `research.config.json` (`zotero.collection_key`).
- If the Zotero tools are not available, tell the user to open Zotero desktop and to check the plugin options with `claude plugin configure zotero-research`, then continue with the files.

## 4. Verify and report

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"`. It must print `RESULT: PASS` on the fresh scaffold.
2. If git was requested, `git init` and make one commit, `Set up research project`.
3. Report: files created, files skipped, the collection key, the checker result, and the next commands (`/find-gap`, `/add-papers`).
