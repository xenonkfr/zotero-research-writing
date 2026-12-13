#!/usr/bin/env bash
# A synthetic paper with "numbers" on, a results file of 4 rows and an outline whose Results
# section uses 3 of them (acc_ours, acc_base, lat_ours). It cites nothing, so no Zotero is needed.
set -euo pipefail
printf '{"docs": ["plan.md"], "bibs": ["refs.bib"], "plan": "plan.md", "tex": ["main.tex"], "results": "results.md", "numbers": true, "sources": {"data": ["data"], "code": ["code"]}}\n' > research.config.json
mkdir -p data code
printf 'run,acc\n1,0.8\n' > data/runs.csv
printf 'print("make")\n' > code/make.py
cat > refs.bib <<'BIB'
@article{alpha2020, author={Smith, Ann}, title={Sparse Gating}, journal={Journal of Examples}, year={2020}}
BIB
cat > plan.md <<'MD'
# Plan

## Paper outline

### Section plan

#### Results
- **Goal**: show that the method is more accurate than the baseline and has a lower latency.
- **Points**:
  - Accuracy of the method and of the baseline on ExampleBench.
  - Median latency of the method.
- **Uses**: acc_ours, acc_base, lat_ours

### Plotting plan

None.

### Citation needs
- None.
MD
cat > main.tex <<'TEX'
\documentclass{article}
\begin{document}
\section{Method}
Requests pass through a queue and a gate.
\section{Results}
\section{Conclusion}
We are done.
\end{document}
TEX
cat > results.md <<'MD'
# Results

## Accuracy and latency on ExampleBench

Source: `data/runs.csv`, made by `python code/make.py` on 2026-01-15.

| id | method | dataset | metric | value | unit | n | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| acc_ours | Ours | ExampleBench | accuracy | 81.4 | % | 5 seeds | mean |
| acc_base | Baseline A | ExampleBench | accuracy | 77.9 | % | 5 seeds | mean |
| lat_ours | Ours | ExampleBench | latency p50 | 41 | ms | 5 seeds | mean |
| lat_base | Baseline A | ExampleBench | latency p50 | 58 | ms | 5 seeds | mean |
MD
git init -q
git config user.name "Example Author"
git config user.email "author@example.invalid"
git add -A
git commit -q -m "Initial project"
