#!/usr/bin/env bash
# A synthetic paper whose plan has an empty section 5. The method lives in notes/method.md;
# sources.method also lists notes/old-setup.md, which does not exist. main.tex states one
# retry rule that the notes do not (the planted step). All names and numbers are invented.
set -euo pipefail
mkdir -p notes reviews
printf '{"docs": ["plan.md"], "bibs": ["refs.bib"], "tex": ["main.tex"], "plan": "plan.md", "sources": {"method": ["notes/method.md", "notes/old-setup.md"]}}\n' > research.config.json
cat > refs.bib <<'BIB'
@article{example2024, author={Example, Ann}, title={Tool Use by Language Agents}, journal={Journal of Examples}, year={2024}}
BIB
cat > plan.md <<'MD'
# Gateway reliability: Research plan

## 1. Problem and motivation
Agents that call tools through a gateway may fail in ways a single call does not show.

## 5. Method
<!-- Method notes are kept in notes/method.md. -->

## 6. Evaluation
Success rate, latency and tool-call count over a fixed scenario set.
MD
cat > main.tex <<'TEX'
\section{Introduction}
LLM agents that call tools are widely studied \cite{example2024}. We measure how reliably they finish tasks.

\section{Method}
\label{sec:method}

We measure how reliably an LLM agent completes tasks when it calls tools through a gateway.

\subsection{Setup}
The agent runs against a tool gateway that exposes 12 tools over HTTP.
The gateway logs every request and response with a timestamp.
We use a fixed set of 40 scenarios, each with a goal and a checkable end state.
Each scenario is run 5 times with a different random seed.

\subsection{Procedure}
For each run, the agent receives the scenario goal as its only instruction.
The agent may call up to 15 tools before the run is stopped.
Each tool call has a timeout of 30 seconds.
If a tool call fails, it is retried up to 3 times with a fixed backoff of 2 seconds.
A run counts as successful if the end state matches the checker for that scenario.
A run that reaches the 15-call limit without the end state counts as failed.

\subsection{Measures}
Success rate is the share of successful runs per scenario.
Latency is the time from first call to the last response in a run.
Tool-call count is the number of calls made in a run.

\subsection{Analysis}
We report the mean and a 95\% bootstrap interval across scenarios.
Scenarios are not excluded after the runs have started.

\section{Conclusion}
We described a reliability measurement for tool-calling agents.
TEX
cat > notes/method.md <<'MD'
# Method notes

## Study design
We measure how reliably an LLM agent completes tasks when it calls tools through a gateway.

## Setup
1. The agent runs against a tool gateway that exposes 12 tools over HTTP.
2. The gateway logs every request and response with a timestamp.
3. We use a fixed set of 40 scenarios, each with a goal and a checkable end state.
4. Each scenario is run 5 times with a different random seed.

## Procedure
5. For each run, the agent receives the scenario goal as its only instruction.
6. The agent may call up to 15 tools before the run is stopped.
7. Each tool call has a timeout of 30 seconds.
8. A run counts as successful if the end state matches the checker for that scenario.
9. A run that reaches the 15-call limit without the end state counts as failed.

## Measures
10. Success rate is the share of successful runs per scenario.
11. Latency is the time from first call to the last response in a run.
12. Tool-call count is the number of calls made in a run.

## Analysis
13. We report the mean and a 95% bootstrap interval across scenarios.
14. Scenarios are not excluded after the runs have started.
MD
