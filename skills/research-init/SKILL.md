---
name: research-init
description: Sets up a source-verified research project. Creates research.config.json, the plan, decisions, verification and bib files, and the Zotero collection, without overwriting anything that exists. In a directory that already has .tex or .bib files it adopts them instead. With "bind" it checks or changes which Zotero collection the project is tied to. Use when the user asks to "set up a research project", "start a new research project", "initialize the research workflow", "use the Zotero workflow in this repo", "which Zotero collection is this project using", "point this project at another collection", or runs /research-init.
argument-hint: "[project title] [--paper] [adopt] | bind [collection name]"
disable-model-invocation: true
---

# Set up a research project

Set up the current directory as a source-verified research project titled `$ARGUMENTS` (strip the `--paper` and `adopt` flags from `$ARGUMENTS` before using it as the title; ask for a title if nothing is left).

If `$ARGUMENTS` starts with `bind`, do only what "Bind mode" at the end says.

## Modes

- **New project** (default): steps 1 to 4 below.
- **`--paper`**: new project, plus a LaTeX paper template. See "Paper template".
- **Adopt**: the directory already has `.tex` or `.bib` files, or the user says "adopt". See "Adopt mode". It never changes an existing file, except adding the Layout section to `CLAUDE.md` when you say yes.
- **Bind** (`bind [collection name]`): check or change the Zotero collection of a project that is already set up. See "Bind mode".

## 1. Ask (one message, at most these five)

1. Zotero collection name (default: the project title).
2. Local folder where that collection's PDFs are stored as linked files (e.g. `D:/Zotero_Library/<collection>` or `~/Zotero_Library/<collection>`).
3. Main venues to watch for prior work (optional, for `/find-gap`).
4. Whether this directory should be a git repository (if it is not one already).
5. Where the paper's inputs live in this repo, if they exist yet (optional): method notes, data or experiment logs, analysis scripts (the ones that make the results file and figures), and experiment code (a local path or a repo URL). These fill `sources.method`, `sources.data`, `sources.analysis` and `sources.code`. Leave a list empty when the user has nothing for it.

Fill the `paper` keys (`venue`, `page_limit`, `cutoff_date`, `anonymous`) only if the user gives them. Do not ask extra questions for them.

## 2. Create the files

Copy each file from `${CLAUDE_PLUGIN_ROOT}/templates/` into the project, keeping the relative paths:

```
research.config.json  CLAUDE.md  plan.md  decisions.md  open-items.md  verification.md
bib/references_papers.bib  bib/references_web.bib  bib/bib_verification_log.md
```

- **Never overwrite.** If a file exists, leave it and report it. For an existing `CLAUDE.md`: if the file does not mention `research.config.json`, append the template's "Research workflow" and "Layout" sections, but leave "Layout" out when the file already has a `Layout` heading (any level), and write its paths as in "The section's paths" below; if it does mention it, do the "Layout offer" below.
- Fill the placeholders: `<PROJECT_TITLE>`, `<COLLECTION>`, `<PDF_FOLDER>`, `<TODAY>` (YYYY-MM-DD), and the `venues` and `sources` lists in `research.config.json`. Use forward slashes or escaped backslashes in JSON paths.
- Create an empty `checks/` folder with a `.gitkeep`.
- **Codebook.** If `sources.data` is non-empty, copy `${CLAUDE_PLUGIN_ROOT}/templates/codebook.md` to `codebook.md` in the first `sources.data` entry's folder. If that entry is a file, use its folder instead; if it is a file at the root, use the root. Use the project root instead when that folder resolves outside the project root (an absolute path, a `../` path or a link out), or when `git check-ignore -q <folder>/codebook.md` exits 0 (the codebook is hand-written and must be versioned; say so in the report). If the codebook file exists, do not overwrite it. Set `codebook` to that path only if this run wrote `research.config.json`; if the config already existed, do not edit it, and show the user the line to add (`"codebook": "<path>"`). The stub holds only the header row; do not fill in column names from the data.

## 3. Zotero

Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`.

The project is tied to one Zotero collection by its key, `zotero.collection_key`. `zotero.collection` is only the name people see.

- Look up the collection: `zotero_search_collections` with the name. Count only collections whose name is exactly the name asked for.
- One match: use it. Tell the user it already exists and how many items it holds, so they know the project is joining an existing collection.
- Several matches: list each with its key and parent collection, and ask which one. Do not pick.
- No match: create it with `zotero_manage_collection(action="create", name=...)` (this is a write; say so before calling it).
- Put the collection key into `research.config.json` (`zotero.collection_key`).
- If the Zotero tools are not available, tell the user to open Zotero desktop and to check the plugin options with `/plugin configure zotero-research@zotero-research-writing-marketplace`, then continue with the files.

## 4. Verify and report

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"`. It must print `RESULT: PASS` on a fresh scaffold. In adopt mode, report FAIL lines to the user and fix none of them in existing files without asking.
2. If git was requested, `git init` and make one commit, `Set up research project`.
3. Report: files created, files skipped, the collection name and key, the `results` and `sources` paths (or that they are empty), the codebook path if a stub was created, whether the Layout section of `CLAUDE.md` was added, offered and declined, or already present, the checker result, and the next commands (`/find-gap`, `/add-papers`). Say that `/research-init bind` checks or changes the collection later.

## Paper template (`--paper`, new project)

1. Copy `${CLAUDE_PLUGIN_ROOT}/templates/paper/main.tex` and `references.bib` to the project root. Skip any that exists.
2. Copy `${CLAUDE_PLUGIN_ROOT}/templates/results.md` to the project root, unless a results file exists or the user named one.
3. In `research.config.json`, set `"tex": ["main.tex"]`, add `references.bib` to `bibs`, set `"results": "results.md"` (or the file the user named), and set `"numbers": true` (the checker then compares each number tagged `% [results: <id>]` with the results file; see `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/results-format.md`). An existing config is never edited this way.
4. In the copied `main.tex`, change only the line `\bibliography{references}` to `\bibliography{references,bib/references_papers,bib/references_web}`, so papers added with `/add-papers` resolve. Change nothing else in the file.
5. Tell the user that `references.bib` holds only the placeholder entry. Remove it, together with the placeholder `\cite{placeholder2026}`, when the first real citation is in. Tell them that `results.md` is where every number in the paper must come from, and that its format is in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/results-format.md`.

## Adopt mode

Use it when the directory already has `.tex` or `.bib` files, or the user says "adopt". Ask only the questions in step 1 that the repo cannot answer.

1. **Find the main tex.** The `.tex` files that contain `\documentclass` are the main files. Add every file they pull in with `\input` or `\include`, following the chain. Paths are relative to the project root. Skip build folders and templates the project does not use.
2. **Find the bibs.** Read `\bibliography{...}` and `\addbibresource{...}` in the main files (a name without `.bib` gets the extension). If there are none, use every `.bib` file in the directory.
3. **Write `research.config.json`** from the template (title: `$ARGUMENTS` with the `--paper` and `adopt` flags stripped, else the folder name; collection: the answer to question 1, else the same title), with `bibs` and `tex` set to what you found, and `docs` set to `["plan.md", "verification.md"]`. Keep `verified_claim_docs` at its template value. If `research.config.json` already exists, do not edit it. Show the user what it should contain. The one exception is step 7, which may fill an empty `zotero.collection_key`.
4. **Create only what is missing:** `plan.md`, `verification.md`, `decisions.md`, `open-items.md` from the templates, and `bib/bib_verification_log.md` if no log exists. Create `checks/` with a `.gitkeep` if it is missing. Create the codebook stub as in step 2 ("Codebook"), only if `sources.data` is non-empty, and set `codebook` only in a config this run wrote (step 3 forbids editing an existing one).
5. **Never overwrite or modify an existing file.** This includes the tex files, the bib files, `.gitignore` and `CLAUDE.md`. Skip the "Research workflow" append in step 2 above. If `CLAUDE.md` exists, do the "Layout offer" below: it adds only the Layout section, only on a yes, and is the only change adopt can make to an existing file besides the key in step 7.
6. **Report ignored bibs.** For each bib file, and for `bib/bib_verification_log.md`, run `git check-ignore -v <path>`. Exit code 0 plus a printed line means the path is ignored: report that rule and its file, and do not change it. Exit code 1 means it is not ignored. Check each path on its own: the log can be ignored when the bib is not. Explain that when the bib files are ignored, the checker's source of truth is not versioned, so a clone or a CI run cannot check the citations. If the directory is not a git repository, say that the check was skipped.
7. **Zotero.** Do step 3 above as usual. If `research.config.json` already existed: when its `zotero.collection_key` is empty, look the collection up (or create it) and write only that key; when it is set, verify it as in "Bind mode" with no name, and change nothing.
8. **Report coverage.** Run the checker at the end (step 4 above). In an adopted repo the INFO backlog (citations without a location) is expected. It is not a failure. Report the counts. Do not add locations unless the user asks. If the existing config has a non-empty `sources.code` and no `sources.analysis`, add one line to the report suggesting the user list the scripts that make the results file under `sources.analysis`; do not edit the config.

## Layout offer

For an existing `CLAUDE.md` that step 2 does not append to: one that already mentions `research.config.json`, and any in adopt mode. The section is a map of where the plugin keeps things; the offer adds it only with the user's yes.

1. If `CLAUDE.md` has a Markdown heading whose text is exactly `Layout` (any level), skip the offer and say the file already has one.
2. Build the section from the `## Layout` section of `${CLAUDE_PLUGIN_ROOT}/templates/CLAUDE.md`, with its paths written as in "The section's paths" below. List the project's top-level folders that the map does not name. Skip folders whose name starts with `.` and folders git ignores (`git check-ignore -q -- "<folder>"` exits 0; the `--` stops a name that starts with `-` being read as an option). If the directory is not a git repository, skip that check. List at most 10 folders; if there are more, say how many were left out.
3. Show the section, with one line ``- `<folder>/`: <what it holds>`` for each listed folder, and ask in one message: add it to the end of `CLAUDE.md`? And what does each listed folder hold (or skip it)?
4. Only on an explicit yes, append the section at the end of `CLAUDE.md` after one blank line. Include a folder line only with the user's own description; drop the other folder lines, and never write `<what it holds>` into the file. Change no other text. Without a yes, write nothing.
5. Never describe a folder yourself, from its name or its contents.

### The section's paths

The template names the default paths. Before you show or append the section, make its lines match the project's `research.config.json`:

- Where `plan`, `docs`, `bibs`, `open_items` or `audit.log` holds another path than the template's line, write the configured path instead. Name each bib file where it is (for example `refs.bib` in the root), and keep `bib_verification_log.md` at its own path.
- Drop `open-items.md` when `open_items` is `""` or `false`.
- Drop `audits-log.md` when `audit.log` is `false`.
- Change paths only. Keep the descriptions.

## Bind mode (`/research-init bind [collection name]`)

Use it to check which Zotero collection this project is tied to, or to tie it to another one. It needs an existing `research.config.json`. If there is none, say so and stop. Do not run steps 1 to 4.

The binding is `zotero.collection_key`. `zotero.collection` is the name people see.

### No name given: verify

1. Read `zotero.collection`, `zotero.collection_key` and `zotero.pdf_folder` from `research.config.json`.
2. Run `zotero_search_collections` with the configured name. If no result has the configured key, run `zotero_get_collections` and look for the key there, because the collection may have been renamed.
3. Report a short table: the name in the config, the name in Zotero, the key, the item count (`zotero_get_collection_items` with the key, `detail="keys_only"`), and whether the PDF folder exists on this computer.
4. Say which case applies, and change nothing without the user's yes:
   - **Bound.** Key found and names equal. Nothing to do.
   - **Renamed.** Key found under another name. Offer to update `zotero.collection` to the new name. The key stays.
   - **Key empty.** Offer to bind to the collection with the configured name, as in "Name given" below.
   - **Key not found.** The collection was deleted, or the plugin is set to another Zotero library. Say both, and ask for the collection to bind to.

### Name given: change the binding

1. Look the name up as in step 3 ("Zotero"): one exact match is used, several are listed with key, parent and item count for the user to choose, none means asking before `zotero_manage_collection(action="create", name=...)`.
2. Ask once whether the PDF folder changes too.
3. Show the change as old → new for `zotero.collection`, `zotero.collection_key` and, if it changes, `zotero.pdf_folder`. Wait for the user's yes.
4. Edit only those keys in `research.config.json`. This is the one case where this skill edits an existing config.
5. If the project `CLAUDE.md` names the old collection or folder in its "Research workflow" section, update that line.
6. Add one row to `decisions.md`: the date, "Zotero collection changed from <old name> (<old key>) to <new name> (<new key>)", and the reason the user gives.
7. Do not move, copy or delete any Zotero item. Items in the old collection stay there. Tell the user they can drag them to the new collection in Zotero desktop if they want them in both.
8. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` and report the result. Do not commit unless the user asks.
