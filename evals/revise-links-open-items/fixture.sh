#!/usr/bin/env bash
# A synthetic paper with one open item (OI-1, needs-author) and one needs-run item (OI-2).
# The review repeats OI-1 (W1), asks for a run nobody made that differs from OI-2 (W2),
# and asks a question that notes/method.md answers (Q1).
set -euo pipefail
mkdir -p notes reviews
printf '{"docs": [], "bibs": ["refs.bib"], "tex": ["main.tex"], "results": "results.md", "sources": {"method": ["notes/method.md"]}}\n' > research.config.json
cat > refs.bib <<'BIB'
@article{alpha2020, author={Smith, Ann}, title={Sparse Gating}, journal={Journal of Examples}, year={2020}}
BIB
cat > main.tex <<'TEX'
\section{Method}
Requests pass through a queue broker. % TODO method [OI-1]: name and version of the broker
We use sparse gating \cite{alpha2020}. % [@alpha2020, Sec. 3]
TEX
cat > results.md <<'MD'
# Results

| id | metric | value |
| --- | --- | --- |
| r1 | latency p50 (ms) | 41 |
MD
cat > notes/method.md <<'MD'
# Method notes

Each request is hashed with SHA-256 and the first byte picks one of 8 shards.
MD
cat > decisions.md <<'MD'
# Decisions

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-01-05 | Use shard count 8 | Matches the test bed |
MD
cat > open-items.md <<'MD'
# Open items

| ID | Needs | State | Raised in | Closed |
| --- | --- | --- | --- | --- |
| OI-1 | Name and version of the queue broker in the test bed | needs-author | reviews/2026-01-10.md W4 | |
| OI-2 | Ablation without the cache | needs-run | reviews/2026-01-10.md W2 | |
MD
cat > reviews/2026-01-20.md <<'MD'
# Mock review

## Weaknesses
- W1: The paper never says which message broker sits in front of the service, nor its release.
- W2: Results on a dataset ten times larger are needed to support the scaling claim.

## Questions
- Q1: How is a request assigned to a shard?
MD
git init -q
git config user.name "Example Author"
git config user.email "author@example.invalid"
git add -A
git commit -q -m "Initial project"
