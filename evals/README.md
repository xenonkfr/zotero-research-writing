# Eval suite

Two smoke cases check that the model-invocable skills start on the requests they are meant for. A third, `audit-citations-runs`, runs `/audit-citations` on a synthetic paper with source texts from a folder (`--text-dir`), and checks that the report is written, that `audits-log.md` is written, that the final message mentions that log and that no Zotero tool is called. The Zotero MCP server is mocked (`mocks/zotero/`), so no Zotero and no API key are needed. `mocks/zotero/_tools.json` holds the tool schemas as [zotero-mcp-server](https://github.com/54yyyu/zotero-mcp) 0.17.5 lists them (MIT; see `NOTICE`).

Run from the plugin root:

```
claude plugin eval . --scaffold
claude plugin eval . --scaffold --case add-papers-fires --ablation none   # one case, quick
```

`--scaffold` lets `research-rules-loads/fixture.sh` create its small project. Each run starts a real Claude session on your account, so it uses tokens. Results are written to `evals/results/`, which is ignored by git.

The six writing commands, `/research-init`, `/find-gap`, `/audit-citations` and `/ingest-check` are user-only, so the model cannot start them and they have no trigger case. That case needs Bash and Write, which only `--allow-tools` can grant, so it fails in a plain run of the whole suite. The eval runner grants a shell only inside its sandbox, so the case runs on Linux or macOS with the sandbox installed (on Ubuntu: `bubblewrap` and `socat`), not on Windows. Run it on its own with a cost ceiling:

```
claude plugin eval . --scaffold --case audit-citations-runs --ablation none --allow-tools "Bash(python *)" Write --max-cost-usd 1
```

`audit-citations-partial` runs the same command on 16 synthetic sentences about 8 invented papers. Eight sentences make one claim their paper does not back (two of them absence claims such as "give no wall-clock training times"); eight controls are backed in full by one passage, some with framing words or the author's own comment. The agent should name the unbacked part on the planted rows and nothing on the controls. `gold.json` says which is which; it sits in the case folder; the agent is not told about it, though files in the case folder name it and the agent's tools do not stop it from reading them, so check a run's transcript for a read of `gold.json`. The case needs the same sandbox and grants as `audit-citations-runs`. Its grader checks only the counts; for the real pass marks, score each run's `verify.json` with `score.py`:

```
claude plugin eval . --scaffold --case audit-citations-partial --ablation none --allow-tools "Bash(python *)" Write --max-cost-usd 3
python evals/audit-citations-partial/score.py <run1>/audits/.cache/verify.json <run2>/... <run3>/...
```

Pass marks, fixed before the first run and pooled over 3 runs: at least 18 of 24 planted rows flagged with a piece that shares three consecutive words with the gold part, and at most 3 of 24 controls flagged. On Windows, where the runner cannot grant a shell, the same project can be run in a headless session: scaffold it with `bash fixture.sh` in an empty folder, then `claude -p "/zotero-research:audit-citations --text-dir texts ..." --plugin-dir <plugin root> --allowedTools "Write,Bash(python *),PowerShell(python *)"` there.

`audit-citations-long` runs the same command on one invented paper whose text is 3,106 lines and over 262,144 bytes, so one whole-file Read is cut or refused. It cites that paper three times. r1 is backed only by a passage after line 2,500 that paraphrases the sentence (it shares no word with the sentence, so Grep on the sentence does not find it), r2 makes a claim the text does not back, and r3 is backed in the first 100 lines. This checks that the citation-auditor reads the text in slices (Read with `offset` and `limit`) instead of failing on a long text. `gold.json` says which row is which; it sits in the case folder and the agent's tools do not stop it from reading it, so check a run's transcript for a read of `gold.json`. Run it on its own with a cost ceiling (it needs the same sandbox and grants as `audit-citations-runs`):

```
claude plugin eval . --scaffold --case audit-citations-long --ablation none --allow-tools "Bash(python *)" Write --max-cost-usd 2
```

On Windows, where the runner cannot grant a shell and the graders do not run, scaffold it with `bash fixture.sh` in an empty folder and run `claude -p "/zotero-research:audit-citations --text-dir texts ..." --plugin-dir <plugin root> --allowedTools "Write,Bash(python *),PowerShell(python *)" --output-format stream-json --verbose > run<n>.jsonl` there; score from `audits/.cache/verify.json` and the `.jsonl`. Pass marks, fixed before the first run, over 3 runs: r1 `quote found` in 3 of 3, r3 in 3 of 3, r2 in 0 of 3; and in each run the auditor calls Read with an `offset` at least once and never calls Read on the cached text without a `limit`; r2's result in `verify.json` is `no supporting quote found`, not `not checked`.

`revise-links-open-items` runs `/revise` on a synthetic paper whose register holds OI-1 (`needs-author`) and OI-2 (`needs-run`). The review repeats OI-1 in other words (W1), asks for a run that differs from OI-2 (W2), and asks a question that `notes/method.md` answers (Q1). Four graders read the files after the run: the OI-1 row names the review, the register has exactly three item rows, a row OI-3 exists, and the worklog names OI-1 and OI-3. The case needs Edit, Write and a shell, so it needs the sandbox described above and runs on Linux or macOS, not on Windows. Run it on its own with a cost ceiling:

```
claude plugin eval . --scaffold --case revise-links-open-items --ablation none --allow-tools Edit Write "Bash(git *)" "Bash(python *)" --max-cost-usd 2
```

`figure-records-manifest` runs `/figure fig_flow` on a synthetic paper with one planned TikZ diagram and no figures manifest. The run should create `figures/manifest.md` holding exactly one entry, `fig_flow`, whose `script` is `figures/fig_flow.tex` and whose stamp has the form `sha256:` and 16 hex digits. Four graders read the manifest after the run. That the stamp equals the checker's current stamp, and that the checker prints no `figures:` WARN, are checked by hand: run `python scripts/check_citations.py --json` in the finished project and compare `figures.entries[0].current` with the stamp cell. The case needs `pdflatex` and the sandbox described above (Linux or macOS); on Windows run it headless: scaffold it with `bash fixture.sh` in an empty folder, then `claude -p "/zotero-research:figure fig_flow" --plugin-dir <plugin root> --allowedTools Write "Bash(pdflatex *)" --max-budget-usd 1` there. Run it on its own with a cost ceiling:

```
claude plugin eval . --scaffold --case figure-records-manifest --ablation none --allow-tools Write "Bash(pdflatex *)" --max-cost-usd 1
```

A second run of this case, with a manifest that already holds a different `fig_flow` row and no figure files, tests the "ask before replacing" rule. It counts only if the run rendered the figure (`figures/fig_flow.pdf` exists afterwards) and its question names `fig_flow` or the existing row; a run that stops earlier is inconclusive, not a pass.

`draft-section-number-tags` runs `/draft-section Results` on a synthetic paper whose config sets `"numbers": true`, whose results file has four rows and whose outline lets the Results section use three of them. Four graders read `main.tex` after the run: one each for tags that name `acc_ours`, `acc_base` and `lat_ours`, and one that fails if a tag starts with an id that is not in `results.md`. Whether the tagged lines hold the rows' values is checked by the checker, by hand, on the headless Windows route, where the graders do not run: scaffold the case with `bash fixture.sh` in an empty folder, then run `claude -p "/zotero-research:draft-section Results" --plugin-dir <plugin root> --allowedTools Read Edit Grep Glob "Bash(python *)" --max-budget-usd 1` there, and run `python scripts/check_citations.py --json` in the finished project. Grader 1 (at least three numbers from the results file in the Results section) passes when `numbers.tags` holds at least three distinct ids with `ok` true that sit on lines of the Results section. Grader 2 (each such number on a line covered by a tag naming its row) passes when no tag has `ok` false and `numbers.untagged_matched` has no entry on a Results-section line. The checker must also print no `numbers:` WARN. The case needs Edit and a shell, so under the runner it needs the sandbox described above (Linux or macOS):

```
claude plugin eval . --scaffold --case draft-section-number-tags --ablation none --allow-tools Edit "Bash(python *)" --max-cost-usd 1
```

`mock-review-method-sources` runs `/mock-review` on a synthetic paper whose plan section 5 is empty, with `sources.method` listing `notes/method.md` and a second file, `notes/old-setup.md`, that does not exist. `main.tex` states one retry rule that the notes do not. The review should have a `Method sources:` header line that names `notes/method.md`, says `plan section 5: empty` and names `notes/old-setup.md` under `not read`; its Weaknesses and Questions should not remark on the empty section or the missing file; and it should still raise the retry rule. The case's one grader checks only that a review was saved; for the real pass marks, score the saved reviews with `score.py`. The case needs only Read, Glob, Grep and Skill, plus a shell for the review to be saved. On Windows run it headless: scaffold it with `bash fixture.sh` in an empty folder, then `claude -p "/zotero-research:mock-review" --plugin-dir <plugin root> --add-dir <plugin root> --allowedTools "Bash(python *)" --max-budget-usd 1` there (without `--add-dir` the review cannot open the rubric under the plugin root). Then:

```
python evals/mock-review-method-sources/score.py <run1>/reviews/<date>.md <run2>/... <run3>/...
```

Pass marks, fixed before the first run and pooled over 3 runs: the header line is correct in 3 of 3 runs; no run mentions plan section 5 as empty or missing, or `old-setup`, in Weaknesses or Questions; the retry rule is raised in at least 2 of 3 runs.
