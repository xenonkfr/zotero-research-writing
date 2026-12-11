#!/usr/bin/env bash
# A synthetic paper with one planned diagram, fig_flow (TikZ), and no figure manifest yet.
set -euo pipefail
mkdir -p figures
printf '{"docs": ["plan.md"], "bibs": ["refs.bib"], "plan": "plan.md", "tex": ["main.tex"], "results": "results.md"}\n' > research.config.json
cat > refs.bib <<'BIB'
@article{alpha2020, author={Smith, Ann}, title={Sparse Gating}, journal={Journal of Examples}, year={2020}}
BIB
cat > plan.md <<'MD'
# Plan

## Paper outline

### Section plan
- Method: requests pass through a queue, a gate and a worker pool.

### Plotting plan

| figure_id | title | plot_type | data_source | objective | aspect_ratio |
| --- | --- | --- | --- | --- | --- |
| fig_flow | Request flow | diagram | n/a: a client, a queue, a gate and a worker pool, joined by arrows left to right | Show how a request moves from the client to a worker | 16:9 |

### Citation needs
- Sparse gating [@alpha2020]: in bib
MD
cat > main.tex <<'TEX'
\documentclass{article}
\usepackage{graphicx}
\begin{document}
\section{Method}
Requests pass through a queue and a gate. % [@alpha2020, Sec. 3]
\section{Conclusion}
We are done.
\end{document}
TEX
cat > results.md <<'MD'
# Results

| id | metric | value |
| --- | --- | --- |
| r1 | latency p50 (ms) | 41 |
MD
git init -q
git config user.name "Example Author"
git config user.email "author@example.invalid"
git add -A
git commit -q -m "Initial project"
