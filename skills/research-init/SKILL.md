---
name: research-init
description: Sets up a source-verified research project. Creates research.config.json, the plan, decisions, verification and bib files, and the Zotero collection, without overwriting anything that exists. In a directory that already has .tex or .bib files it adopts them instead. Use when the user asks to "set up a research project", "start a new research project", "initialize the research workflow", "use the Zotero workflow in this repo", or runs /research-init.
argument-hint: "[project title] [--paper] [adopt]"
---

# Set up a research project

Set up the current directory as a source-verified research project titled `$ARGUMENTS` (strip the `--paper` and `adopt` flags from `$ARGUMENTS` before using it as the title; ask for a title if nothing is left).

## Modes

- **New project** (default): steps 1 to 4 below.
- **`--paper`**: new project, plus a LaTeX paper template. See "Paper template".
- **Adopt**: the directory already has `.tex` or `.bib` files, or the user says "adopt". See "Adopt mode". It never changes an existing file.

## 1. Ask (one message, at most these four)

1. Zotero collection name (default: the project title).
2. Local folder where that collection's PDFs are stored as linked files (e.g. `D:/Zotero_Library/<collection>` or `~/Zotero_Library/<collection>`).
3. Main venues to watch for prior work (optional, for `/find-gap`).
4. Whether this directory should be a git repository (if it is not one already).

Fill the `paper` keys (`venue`, `page_limit`, `cutoff_date`, `anonymous`) only if the user gives them. Do not ask extra questions for them.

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

Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`.

- Look up the collection: `zotero_search_collections` with the name.
- If it is missing, create it with `zotero_create_collection` (this is a write; say so before calling it).
- Put the collection key into `research.config.json` (`zotero.collection_key`).
- If the Zotero tools are not available, tell the user to open Zotero desktop and to check the plugin options with `/plugin configure zotero-research@zotero-research-writing-marketplace`, then continue with the files.

## 4. Verify and report

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"`. It must print `RESULT: PASS` on a fresh scaffold. In adopt mode, report FAIL lines to the user and fix none of them in existing files without asking.
2. If git was requested, `git init` and make one commit, `Set up research project`.
3. Report: files created, files skipped, the collection key, the checker result, and the next commands (`/find-gap`, `/add-papers`).

## Paper template (`--paper`, new project)

1. Copy `${CLAUDE_PLUGIN_ROOT}/templates/paper/main.tex` and `references.bib` to the project root. Skip any that exists.
2. In `research.config.json`, set `"tex": ["main.tex"]` and add `references.bib` to `bibs`.
3. In the copied `main.tex`, change only the line `\bibliography{references}` to `\bibliography{references,bib/references_papers,bib/references_web}`, so papers added with `/add-papers` resolve. Change nothing else in the file.
4. Tell the user that `references.bib` holds only the placeholder entry. Remove it, together with the placeholder `\cite{placeholder2026}`, when the first real citation is in.

## Adopt mode

Use it when the directory already has `.tex` or `.bib` files, or the user says "adopt". Ask only the questions in step 1 that the repo cannot answer.

1. **Find the main tex.** The `.tex` files that contain `\documentclass` are the main files. Add every file they pull in with `\input` or `\include`, following the chain. Paths are relative to the project root. Skip build folders and templates the project does not use.
2. **Find the bibs.** Read `\bibliography{...}` and `\addbibresource{...}` in the main files (a name without `.bib` gets the extension). If there are none, use every `.bib` file in the directory.
3. **Write `research.config.json`** from the template (title: `$ARGUMENTS` with the `--paper` and `adopt` flags stripped, else the folder name; collection: the answer to question 1, else the same title), with `bibs` and `tex` set to what you found, and `docs` set to `["plan.md", "verification.md"]`. Keep `verified_claim_docs` at its template value. If `research.config.json` already exists, do not edit it. Show the user what it should contain.
4. **Create only what is missing:** `plan.md`, `verification.md`, `decisions.md` from the templates, and `bib/bib_verification_log.md` if no log exists. Create `checks/` with a `.gitkeep` if it is missing.
5. **Never overwrite or modify an existing file.** This includes the tex files, the bib files, `.gitignore` and `CLAUDE.md`. Skip the `CLAUDE.md` append in step 2 above.
6. **Report ignored bibs.** For each bib file, and for `bib/bib_verification_log.md`, run `git check-ignore -v <path>`. Exit code 0 plus a printed line means the path is ignored: report that rule and its file, and do not change it. Exit code 1 means it is not ignored. Check each path on its own: the log can be ignored when the bib is not. Explain that when the bib files are ignored, the checker's source of truth is not versioned, so a clone or a CI run cannot check the citations. If the directory is not a git repository, say that the check was skipped.
7. **Zotero.** Do step 3 above as usual.
8. **Report coverage.** Run the checker at the end (step 4 above). In an adopted repo the INFO backlog (citations without a location) is expected. It is not a failure. Report the counts. Do not add locations unless the user asks.
