---
name: format-check
description: Check the paper's layout (compile log, page count, anonymity) and fix layout problems only.
argument-hint: "[--no-compile]"
disable-model-invocation: true
license: Apache-2.0
---
<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). -->
<!-- Modified 2026 from paper-orchestra methods/agents/content_refinement_agent.py (formatting prompt, about lines 499-507). -->

# Format check

Layout only. PaperOrchestra's formatting prompt says: "You are ONLY allowed to make formatting, layout, and spacing adjustments. You MUST NOT change any content, text, claims, data, or citations in the paper unless explicitly allowed by the feedback." The same rule holds here. No feedback overrides it for citations.

Follow `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/paper-writing.md`.

## 1. Read the config

Read `research.config.json`: `tex` (the first file is the main one), `bibs`, and `paper` (`venue`, `page_limit`, `anonymous`). If `tex` is empty, stop and tell the user to set it.

## 2. Compile

Skip this step if `$ARGUMENTS` has `--no-compile`.

1. If `latexmk` is on the PATH, run `latexmk -pdf -interaction=nonstopmode <main.tex>` in the main file's directory.
2. Else if `pdflatex` is on the PATH, run `pdflatex`, then `bibtex`, then `pdflatex` twice.
3. Else use the existing `.log` file and say that it may be stale.

Compile in place. Do not commit build files (`.aux`, `.log`, `.bbl`, `.pdf`, and so on). If `.gitignore` does not cover them, tell the user.

## 3. Read the log

Read the main `.log` file. List each item with its log line and the tex line it points to:

1. errors (`!` lines)
2. overfull and underfull boxes
3. undefined references
4. undefined citations
5. missing figure files

Page count: find `Output written on ... (N pages` in the log. Compare N with `paper.page_limit`. If the limit is 0 there is none. If N is over, say by how much. Venues differ on whether references count toward the limit, so ask the user which rule applies. Do not guess.

## 4. Check citation keys

Run:

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"
```

Report unknown keys from both the log and the checker. Never delete or change a `\cite`. Fixing a key needs the `add-papers` skill or the user's decision.

## 5. Check anonymity

If `paper.anonymous` is false, flag nothing.

If it is true, search the tex files and report:

1. author names, other than "Anonymous Author(s)"
2. emails and affiliations
3. acknowledgments and funding
4. URLs that identify the authors or their lab
5. first-person self-references such as "our previous work [x]"

Report each with file and line. Do not change any of them. They are words, not layout.

## 6. Propose layout fixes

Show the user a numbered list of fixes before editing. Allowed fixes:

1. float placement specifiers (`[t]`, `[tb]`, `[!t]`)
2. figure and table widths
3. line breaks with `\linebreak`, and spacing that changes no words
4. `\balance` and column breaks
5. `\resizebox` or `\small` on a table that overflows

Not allowed: any change to words, numbers, caption meaning, or citations. Report those problems with file and line instead. Shortening the paper to meet a page limit is a content change. Report the overshoot and let the user decide.

## 7. Apply and verify

1. Apply the accepted fixes with Edit, one at a time. No whole-file rewrites.
2. If you compiled in step 2, recompile and read the log again. Report what is fixed and what remains.
3. Run `git diff`. Check that every changed line is layout. If a changed line touches a word, number or `\cite`, undo that hunk with Edit, restoring the original text. Do not use `git restore`, which would also drop the user's uncommitted work.
4. Run the checker again and report the result.

Do not commit. Report: page count against the limit, remaining log problems, anonymity flags, unknown keys, and the files changed.
