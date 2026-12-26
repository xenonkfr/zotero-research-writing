---
name: revise
description: Revise the paper with targeted edits that answer one review file from reviews/. Logs every change in worklog.md.
argument-hint: "[reviews/<file>.md]"
disable-model-invocation: true
license: Apache-2.0
---
<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). -->
<!-- Modified 2026 from paper-orchestra methods/agents/content_refinement_agent.py and methods/prompts/content_refinement_agent.py. -->

# Revise

Answer the review in `$ARGUMENTS` with targeted edits. If no file is given, list `reviews/` and ask which one.

Follow the `research-rules` skill and `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/paper-writing.md`. The review and worklog formats are in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/review-rubric.md`. The open-items register and its matching rules are in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/open-items-format.md`.

## 1. Read

1. `research.config.json`.
2. The review file. Note every weakness (W1, ...) and question (Q1, ...).
3. The rubric file and `paper-writing.md`.
4. Every file in `tex`, the files in `bibs`, the `results` file, the method sources (section 5 of the plan doc and the files in `sources.method`) and the `codebook` file, if set. If `results` is empty or the file is missing, no edit may add or change a number: mark such rows `not_addressed` with the reason "no results file".
5. `worklog.md`, `decisions.md` and the open-items register (`open-items.md`, or the path in `open_items`), if they exist, and the open-items format file. If `open_items` is `""` or `false`, the register is off: skip it here and in items 6 and 7, and leave it out of the rest of this run.
6. Run `git status --short`. If any file this run may change (the tex files, `decisions.md`, `worklog.md`, the open-items register at `open-items.md` or the path in `open_items`) has uncommitted changes, stop and ask the user to commit or stash first. Continue only when they are clean, or when the user explicitly says to go on.
7. If the register exists, run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` from the project root now, before any edit, and read its open-item lines. If it calls the register unreadable (not valid UTF-8, no table with ID and State columns, path outside the project, path is not a file), report that and stop before step 2: make no edit to the register, the tex or the worklog until the user has fixed it.

## 2. Plan before editing

Write a plan as a table in your reply. One row per W and Q:

| Id | Action | File and section | Source of any number or citation | OI |
|---|---|---|---|---|

Each row is either an edit, or `not_addressed` with a reason. Use `not_addressed` when the review asks for an experiment, data or a source that the project does not have. Do not skip a row.

The `OI` cell links the row to the register: `OI-n` (the point asks for the same missing thing as an open row), `OI-n (reopened)` (the row is closed), `new` (a `not_addressed` row, or a row that leaves a `% TODO` marker, with no matching row), `new (near OI-n)` (it only resembles a row), or `-` (an edit settles the point and no row matches). With the register off, every `OI` cell is `-`. Two points are the same item only if one action by the authors (one record looked up, one run made, one choice taken) would settle both. The same topic or section is not enough. When in doubt, `new`.

Under the table, list one line per match (point, id, the row's Needs text), then the count of new points and of repeats, new points first. Do not stop to confirm matches: the user checks them here and in the diff in step 5.

Ask the user to confirm the plan before step 3 if any row is a large edit (more than one paragraph) or a change of claim.

## 3. Apply targeted edits

Rules:

1. Use Edit on the tex files. Never rewrite a whole file. Never remove `\documentclass` or the preamble.
2. Numbers come only from the results file. Do not add a number that is not there. An edit that adds or changes a number writes or updates its `% [results: <id>]` tag (on the line or on a comment line directly above it). Never edit a results row. Method details come only from the plan's Method section and the `sources.method` files.
3. Cite only keys in the bibs, as `% [@key, loc]`. Write a missing work as `% TODO cite: Author (Exact Title)`. Do not invent an entry.
4. Do not fabricate results, and do not promise new experiments in the paper.
5. Keep the limitations. If a weakness shows a real limit, state it in the paper.
6. Answer questions inside the paper text. Do not write a response letter.
7. Keep the strengths the review praised.
8. If `paper.anonymous` is true, add nothing that identifies the authors.
9. Keep LaTeX valid. Close every environment you open. Keep figures before the Conclusion.

Keep the register as the format file says. For every plan row whose `OI` cell is `OI-n` or `OI-n (reopened)` (not `new (near OI-n)`, which is a new item):

- Add `reviews/<file> <point id>` to that row's `Raised in` cell. If the item is closed and this run does not settle it, reopen it.
- An item an edit in this run settles is set to `closed` with today's date, and its markers are removed.

For each row whose `OI` cell is `new` or `new (near OI-n)` and that is either a `not_addressed` row that needs work the project has not done, or an edit that leaves a `% TODO method` or `% TODO results` marker (not `% TODO cite`, which is not an item):

- Add a row with the next id (highest number plus one), in the register's existing format. State what would settle it in `Needs`.

For all rows:

- A marker this run writes carries the id (`% TODO method [OI-n]: ...`). Add the id to a marker already in the tex for a linked item.
- Add a row to `decisions.md` only for a decision the user makes about an item, and name the id in it if there is one.

If `open_items` in `research.config.json` is `""` or `false`, the register is off: do not read, create or write it, and write markers without an id. Otherwise, if there is no register, create it from `${CLAUDE_PLUGIN_ROOT}/templates/open-items.md` when the first item is logged. The register was checked in step 1; never edit or rewrite one the check called unreadable. Write the register only at a path inside the project root; if `open_items` points outside it, report that and stop.

## 4. Write the worklog

Append one dated section to `worklog.md` at the project root, in the structure from the rubric file: `addressed_weaknesses`, `integrated_answers`, `actions_taken` (with file:line), `not_addressed` (each line names its open-item id when the register is on). Create the file if it does not exist. Do not change earlier sections.

## 5. Show the diff

Run `git diff --stat`, `git diff` and `git status --short`. The status output shows new untracked files (for example a new `worklog.md`), which `git diff` does not show. Summarize the change in a few lines. Then ask the user to accept it or revert it.

Revert only if the user says so. Then run `git restore <files>` on the tracked files this run changed, and no others. This is safe because they were clean at the start. Delete files this run created only on the user's explicit revert. Do not use `git checkout .` or `git reset --hard`.

If the user chose to go on with uncommitted changes in step 1, do not use `git restore`. Undo this run's hunks with Edit instead.

## 6. Check citations

Run from the project root:

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"
```

Report the result. Fix any FAIL your edits caused, except `TODO cite` markers, which FAIL on purpose. List those and point the user to `/add-papers`. Open-item WARN lines never fail the check: report them, fix any that this run caused, and list the markers the checker shows as `(no id)` for the user. List every `figures:` WARN that says a figure changed since the figure was made: the figure's script, data or results rows changed, so tell the user the figure may need rebuilding. Do not rebuild it or edit its manifest row. Report every `numbers:` WARN line (with `"numbers": true`): fix only the ones your own edits caused, by correcting the tag or the number you wrote. Never edit a results row, and never edit a tag or number that you did not touch, to clear one: show both values and tell the user which row and line to decide on.

## 7. Report and stop

Report the files changed, the counts per worklog list, the open items opened, matched, reopened and closed (when the register is on), and the checker result. Do not commit unless the user asks.

Optional, manual: to test the revision, the user can run `/mock-review` again and compare the scores. PaperOrchestra does this in a loop and keeps a revision only if the Overall score goes up. This plugin has no automatic loop. Do not start one, and do not run `/mock-review` yourself.
