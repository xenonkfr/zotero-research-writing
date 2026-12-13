---
name: draft-section
description: Write or extend one section of the paper's LaTeX from the outline, with citations only from the bib files and numbers only from the results file.
argument-hint: "[section name, e.g. Related Work]"
disable-model-invocation: true
license: Apache-2.0
allowed-tools:
  - Read
  - Edit
  - Grep
  - Glob
  - 'Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - 'Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - 'PowerShell(python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - Bash(git diff *)
  - Bash(git status *)
---
<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). Modified 2026 from paper-orchestra methods/prompts/section_writing_agent.py. -->

# Draft one section

Write or extend the section named in `$ARGUMENTS`. Follow the `research-rules` skill and `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/paper-writing.md`. Read both before you write. If `$ARGUMENTS` is empty, ask which section.

The rules that matter most here:

- Numbers come only from the results file. No file, no numbers.
- Cite only keys already in the bib files. Never invent a key.
- Do not claim more than the evidence shows. Keep the limitations.
- Edit only inside this section, plus the open-items register when a marker needs a row. Creating the register the first time uses Write and shows the normal permission prompt.

## 1. Read the inputs

1. Read `research.config.json`: `plan`, `bibs`, `tex`, `results`, `sources`, `paper`, `zotero`.
2. Find the section: grep `\section` in the `tex` files and in files they `\input`. If it is not there, ask the user where it goes.
3. Read the `## Paper outline` entry for this section in the plan doc. If there is no outline, tell the user to run `/outline` first and stop.
4. Read the results file if `results` is set and the file exists. Also read the `codebook` file if `codebook` is set and the file exists, for every section (a Results or Discussion section reads data columns too). A data column the section would explain that has no meaning in the codebook or the method sources is not explained: follow the rule in `paper-writing.md` (`% TODO results [OI-n]`, a `needs-author` item).
5. If the section describes the method or the setup: read the method sources: section 5 (Method) of the plan doc, and every file in `sources.method`. These are the only description of the method. If both are empty, say so.
6. List the bib keys and the files in `figures/`.

## 2. Gather sources

Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`.

1. For each point in the outline entry, find its source in the project's Zotero collection first, the one in `zotero.collection_key` (`zotero_search_items`, `zotero_get_item_fulltext`, `zotero_read_pdf_pages`). Fetch from the web only if it is not there.
2. Open each source and read the part you cite before you cite it. A title or abstract from memory is not enough.
3. If the Zotero tools fail to connect, ask the user to open Zotero desktop.

## 3. Write

1. Use Edit for every change, inside this section only. Keep text already written unless the user asks to change it. Never rewrite the whole file.
2. Write plain academic prose. Describe the method only as the plan's Method section and the `sources.method` files state it. Use math only where they supply it. If they do not cover something the section needs, do not fill the gap: write `% TODO method [OI-n]: <what is needed>`, add a row for it to the open-items register (`open-items.md`, or the path in the `open_items` key of `research.config.json`; format in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/open-items-format.md`) with the next id, and tell the user. If `open_items` is `""` or `false`, the register is off: write the marker without an id and add no row. If the register does not exist, create it from `${CLAUDE_PLUGIN_ROOT}/templates/open-items.md` first. If it exists, run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` before the first edit to it. If the check calls it unreadable, do not edit it and write no marker with an id: tell the user to fix it first.
3. Cite with `\cite{key}` for keys in the bib files. Put the location comment `% [@key, loc]` on the same line as the `\cite` or on a comment line directly above it, where loc is the section, table or page you read. For several keys in one `\cite`, list each: `% [@a, Sec. 2; @b, Table 1]`. If you cannot open the source, do not cite it. Write `% TODO cite: Author (Exact Title)` instead, or ask the user.
4. For a work that is not in the bib, write `% TODO cite: Author (Exact Title)`. Do not write a `\cite` for it.
5. Results numbers: use only values in the results file, copied exactly, and tag each one with `% [results: <id>]` (the row's `id`) on its line or on a comment line directly above it, whether or not `numbers` is set. If `results` is empty or the file is missing, write no numbers. Write `% TODO results [OI-n]: <what is needed>` and add its row to the open-items register the same way.
6. If `paper.anonymous` is true, write no author names, affiliations, repository links or acknowledgments, and cite your own work in the third person.
7. Papers dated after `paper.cutoff_date` are concurrent work. Describe them as such. Do not call them baselines, and do not claim to beat them unless the results file includes them.
8. Figures: use only files that exist in `figures/`. Reference each with `Fig.~\ref{fig:<figure_id>}` and describe it as it is drawn, not as you wish it were. Tables and figures go before the Conclusion.
9. If the outline asks for an experiment that is not in the results file, do not write it. Record it as an item in the open-items register, and put its marker in the text. `decisions.md` gets a row only for a decision, and the row names the id if there is one.

## 4. Check and report

1. Show `git diff` for the tex file, and `git status --short` and the diff of the open-items register.
2. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` from the project root. `% TODO cite` markers FAIL on purpose. They block commits until the paper is added.
3. Report: what you wrote, the TODO cite, TODO method and TODO results markers left, with their open-item ids, any FAIL or backlog lines, and every `numbers:` WARN line (with `"numbers": true` the checker prints them; they never fail the check). Fix a `numbers:` WARN only if your own edit caused it; never change a results row to clear one.
4. Tell the user to run `/add-papers` for the TODO cite entries, then redraft those citations.

Do not commit unless the user asks.
