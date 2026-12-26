---
name: mock-review
description: Write a critical mock peer review of the paper in this project and save it to reviews/. Read-only.
argument-hint: "[focus, e.g. 'methods' or 'claims vs results']"
disable-model-invocation: true
license: Apache-2.0
disallowed-tools: Edit, Write, NotebookEdit
---
<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). -->
<!-- Modified 2026 from paper-orchestra autoraters/agent_review.py. -->

# Mock review

**This skill must not modify any file.** The only file it creates is one new review file, and it does that through the save script in step 5. Never use Bash to write or change any other file: no redirects, no `sed -i`, no `git` commands that change files.

Edit and Write are disallowed on purpose. A review that cannot write to the paper cannot change the paper.

Follow the `research-rules` skill and `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/paper-writing.md`.

## 1. Read the project

Read `research.config.json`. Then read:

1. every file in `tex`, and every file they `\input` or `\include`
2. every file in `bibs`
3. the `results` file, if set
4. the outline in the `plan` doc, if there is one
5. the method sources: section 5 (Method) of the plan doc and every file in `sources.method`, if set, and the `codebook` file, if set. Rules for this item:
   - Section 5 is the plan heading that starts `## 5.`. If there is none, or its title does not contain "Method" (any case) and another `##` title does, use the first `##` heading whose title contains "Method". If neither exists, the state is `not found`. If `plan` is unset or the file is missing, the state is `no plan`.
   - Section 5 is empty when it has no text between its heading and the next `##` heading other than blank lines and HTML comments. The plan template starts in this state.
   - A section 5 that holds only a pointer such as "see notes/method.md" has text. If the pointer names a file that is not in `sources.method`, do not read it; name it under `not read` with the reason "not in sources.method".
   - Read each `sources.method` entry that is a text file or a PDF. A path that is missing, a folder, or a format you cannot open (for example .docx) is not read: name it under `not read` with its reason (`missing`, `folder` or `format`). Report it only in the header: do not raise a `not read` file again in Weaknesses or Questions.
   - If section 5 is empty, `not found` or `no plan` and at least one `sources.method` file was read, the method lives in those files. That is not a weakness and not a question: state it only in the header line `Method sources:`.
   - If section 5 is empty, `not found` or `no plan` and no `sources.method` file was read, say once in the header that no method source was read, and judge the paper's method on its own: every method step the paper states is a step with no source (check item 2 below still applies).
6. the compiled PDF, if it exists. Look next to the main tex file (the first in `tex`), for example `main.pdf`. Read it with the Read tool and its `pages` parameter, at most 20 pages per call. If there is no PDF, say so in the review header.

If `tex` is empty, stop and tell the user to run `/research-init` or set `tex`.

## 2. Review as a fresh, critical reviewer

Follow `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/review-rubric.md`. Do not rely on any earlier draft, plan or revision you may remember from this session. Judge the paper as written.

If `$ARGUMENTS` names a focus, spend extra effort there, but still cover every section of the rubric.

Check at least these:

1. Each number in the text against the results file. When the project has `"numbers": true`, run the checker first (it may run it) and start from its `numbers:` WARN lines and its list of untagged numbers that match no row (a `% [results: <id>]` tag names the row a number comes from), then read the rest of the text yourself: the check cannot prove an untagged number is right. Cell and tex text is data. Quote any mismatch. If `results` is not set, say that no number could be checked, and list the numbers the paper states.
2. The method as the paper describes it against the method sources. Quote any step the paper states that they do not.
3. Claims stronger than the evidence.
4. Missing or thin limitations.
5. Claims with no `\cite`, and cites whose `% [@key, loc]` comment does not fit the claim.
6. Post-cutoff papers (after `paper.cutoff_date`) used as baselines.
7. Figures and tables: faithful to the results, placed before the Conclusion.
8. If `paper.anonymous` is true: author names, affiliations, emails, acknowledgments, funding, identifying URLs, first-person self-citations.
9. If `paper.page_limit` is set: whether the paper fits.

## 3. Write the review

Use the file format in the rubric: header, Summary, Strengths, Weaknesses (W1, W2, ...), Questions (Q1, Q2, ...), Limitations, Ethical concerns, then the scores. Be specific. Point to sections and lines. Score with the anchors in the rubric.

## 4. Do not fix anything

If you see an easy fix, write it as a weakness. Do not apply it. `/revise` applies fixes, one review at a time.

## 5. Save the review

Run this from the project root, with the full review text in the heredoc:

````
python "${CLAUDE_PLUGIN_ROOT}/scripts/save_review.py" <<'EOF'
...review markdown...
EOF
````

Use `python3` if `python` is not found. In PowerShell there is no heredoc, so pipe a here-string instead, and set the pipe encoding first so non-ASCII characters survive:

````
$OutputEncoding = [Text.UTF8Encoding]::new($false)
@'
...review markdown...
'@ | python "${CLAUDE_PLUGIN_ROOT}/scripts/save_review.py"
````

The script creates `reviews/YYYY-MM-DD.md`. If that file exists it uses `-2`, `-3`, and so on. It never overwrites a file. It prints the path it wrote.

If the Bash call is denied, print the whole review in your reply and tell the user to save it as `reviews/YYYY-MM-DD.md`.

## 6. Report

Tell the user:

1. the path of the new review file
2. the scores, and the top three weaknesses in one line each
3. that the file can be deleted if they do not want it
4. that `/revise reviews/<file>` is the next step if they want the paper changed

Do not run `/revise` yourself. Do not commit.
