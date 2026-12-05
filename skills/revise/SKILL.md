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

Follow the `research-rules` skill and `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/paper-writing.md`. The review and worklog formats are in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/review-rubric.md`.

## 1. Read

1. `research.config.json`.
2. The review file. Note every weakness (W1, ...) and question (Q1, ...).
3. The rubric file and `paper-writing.md`.
4. Every file in `tex`, the files in `bibs`, the `results` file, and the method sources (section 5 of the plan doc and the files in `sources.method`). If `results` is empty or the file is missing, no edit may add or change a number: mark such rows `not_addressed` with the reason "no results file".
5. `worklog.md` and `decisions.md`, if they exist.
6. Run `git status --short`. If any file this run may change (the tex files, `decisions.md`, `worklog.md`) has uncommitted changes, stop and ask the user to commit or stash first. Continue only when they are clean, or when the user explicitly says to go on.

## 2. Plan before editing

Write a plan as a table in your reply. One row per W and Q:

| Id | Action | File and section | Source of any number or citation |
|---|---|---|---|

Each row is either an edit, or `not_addressed` with a reason. Use `not_addressed` when the review asks for an experiment, data or a source that the project does not have. Do not skip a row.

Ask the user to confirm the plan before step 3 if any row is a large edit (more than one paragraph) or a change of claim.

## 3. Apply targeted edits

Rules:

1. Use Edit on the tex files. Never rewrite a whole file. Never remove `\documentclass` or the preamble.
2. Numbers come only from the results file. Do not add a number that is not there. Method details come only from the plan's Method section and the `sources.method` files.
3. Cite only keys in the bibs, as `% [@key, loc]`. Write a missing work as `% TODO cite: Author (Exact Title)`. Do not invent an entry.
4. Do not fabricate results, and do not promise new experiments in the paper.
5. Keep the limitations. If a weakness shows a real limit, state it in the paper.
6. Answer questions inside the paper text. Do not write a response letter.
7. Keep the strengths the review praised.
8. If `paper.anonymous` is true, add nothing that identifies the authors.
9. Keep LaTeX valid. Close every environment you open. Keep figures before the Conclusion.

For each `not_addressed` row that needs work the project has not done, add a row to `decisions.md` in that file's existing format. State the request, why it was not done, and what would settle it.

## 4. Write the worklog

Append one dated section to `worklog.md` at the project root, in the structure from the rubric file: `addressed_weaknesses`, `integrated_answers`, `actions_taken` (with file:line), `not_addressed`. Create the file if it does not exist. Do not change earlier sections.

## 5. Show the diff

Run `git diff --stat`, `git diff` and `git status --short`. The status output shows new untracked files (for example a new `worklog.md`), which `git diff` does not show. Summarize the change in a few lines. Then ask the user to accept it or revert it.

Revert only if the user says so. Then run `git restore <files>` on the tracked files this run changed, and no others. This is safe because they were clean at the start. Delete files this run created only on the user's explicit revert. Do not use `git checkout .` or `git reset --hard`.

If the user chose to go on with uncommitted changes in step 1, do not use `git restore`. Undo this run's hunks with Edit instead.

## 6. Check citations

Run from the project root:

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"
```

Report the result. Fix any FAIL your edits caused, except `TODO cite` markers, which FAIL on purpose. List those and point the user to `/add-papers`.

## 7. Report and stop

Report the files changed, the counts per worklog list, and the checker result. Do not commit unless the user asks.

Optional, manual: to test the revision, the user can run `/mock-review` again and compare the scores. PaperOrchestra does this in a loop and keeps a revision only if the Overall score goes up. This plugin has no automatic loop. Do not start one, and do not run `/mock-review` yourself.
