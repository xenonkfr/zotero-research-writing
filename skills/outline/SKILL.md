---
name: outline
description: Write or update the "Paper outline" section of the plan doc, with a section plan, a plotting plan and citation needs. Does not write LaTeX.
argument-hint: "[focus, e.g. a section or a figure]"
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
---
<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). Modified 2026 from paper-orchestra methods/prompts/outline_agent.py. -->

# Outline the paper

Plan the paper in the plan doc. `$ARGUMENTS` is an optional focus; with none, cover the whole paper. Follow the `research-rules` skill and the format in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/outline-format.md`. The shared writing rules are in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/paper-writing.md`; read them first.

Do not write LaTeX. Do not edit any plan section except `## Paper outline`.

## 1. Read the inputs

1. Read `research.config.json`: `plan`, `bibs`, `tex`, `results`, `sources`, `paper`, `zotero`.
2. Read the plan doc. If it has no research question or contributions yet, stop and tell the user to write them first.
3. Read the method sources: section 5 (Method) of the plan doc, and every file in `sources.method`. These are the only description of the method. If both are empty, say so. Plan the Method section as "pending" and tell the user where to write it.
4. Read the results file if `results` is set and the file exists. If not, note that no results exist; plan results sections as "pending".
5. List the keys in the bib files.
6. Read the existing tex files, so the outline matches sections already written.

## 2. Plan the sections

1. Write one entry per section as the format file describes: goal, points, uses.
2. Base every point on the plan doc, the results file or a cited source. Do not add claims the plan does not support.
3. If `paper.page_limit` is set, size the plan to fit it.
4. Keep the plan's limitations. Give them a place, usually the Discussion.
5. If the plan or the user asks for experiments that do not exist, do not plan results for them. Log them as items in the open-items register (`open-items.md`, or the path in the `open_items` key of `research.config.json`; format in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/open-items-format.md`), creating it from `${CLAUDE_PLUGIN_ROOT}/templates/open-items.md` if it does not exist. If `open_items` is `""` or `false`, the register is off: do not read, create or write it; list the items for the user instead. If it exists, run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` before the first edit to it; if the check calls it unreadable, do not edit it: tell the user to fix it first. `decisions.md` gets a row only for a decision, and the row names the id if there is one.

## 3. Plan the figures

1. Add a plotting-plan row per figure. Use a `plot` only when its data exists: the results file, or a file under a `sources.data` path. Otherwise plan a `diagram`, or mark the plot pending.
2. Give each figure a stable `figure_id`. Keep existing ids unchanged.

## 4. List the citation needs

Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`.

1. List every dataset, baseline, metric, method and foundational model the paper will name, as `Author (Exact Title)`.
2. Check each against the bib keys. Mark matches `in bib: <key>`.
3. For the rest, search the project's Zotero collection, the one in `zotero.collection_key` (`zotero_search_items`, then `zotero_semantic_search`). If found there but not in the bib, open the item and mark it `missing` with a note to run `/add-papers`. Do not invent a key.
4. If the Zotero tools fail to connect, ask the user to open Zotero desktop. Do not mark items missing from the bib alone.
5. Open the source before you write its title and author. Never guess either.
6. Put works dated after `paper.cutoff_date` under "Concurrent work".

## 5. Write the outline

1. If `## Paper outline` exists, use Edit to change only the parts that need it. If not, add it at the end of the plan doc. Never rewrite other sections.
2. Add one row to `decisions.md`: date, what changed in the outline, why.
3. Show `git diff` for the plan doc and `decisions.md`, and the diff of the open-items register. If this run created the register (that needs Write, so it shows the normal permission prompt), say so in the report and show its content.

## 6. Check and report

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` from the project root. Fix FAIL lines in the outline.
2. Report the sections planned, the figures planned and the number of missing citations.
3. Tell the user the next steps: `/add-papers` for the missing works, `/figure <figure_id>` per figure, and `/draft-section <name>` per section.

Do not commit unless the user asks.
