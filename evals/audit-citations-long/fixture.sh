#!/usr/bin/env bash
# A synthetic paper whose Related Work cites one invented, long paper three times (r1, r2, r3).
# texts/ holds its "full text": 3,106 lines, over 262,144 bytes, so one whole-file Read is cut or refused.
# r1: backed only by a paraphrase after line 2,500. r2: not backed at all. r3: backed in the first 100 lines.
# gold.json (next to this script, not in the workspace) says which is which. All names and numbers are invented.
set -euo pipefail
mkdir -p bib texts
printf '{"docs": [], "bibs": ["bib/refs.bib"], "tex": ["main.tex"]}\n' > research.config.json
cat > main.tex <<'TEX'
\section{Introduction}
We study job allocation on compute pools.

\section{Related Work}
Lattice scheduling cuts idle time on shared clusters \cite{omega2023}. % [@omega2023, §7]
The same scheduler also lowers energy consumption by forty percent \cite{omega2023}. % [@omega2023, §8]
Jobs are placed by a greedy heuristic \cite{omega2023}. % [@omega2023, §2]
TEX
cat > bib/refs.bib <<'BIB'
@article{omega2023, author={Okoro, Dee}, title={Pooled Job Allocation}, journal={Journal of Examples}, year={2023}}
BIB
sensors=(anchor beacon capstan dowel eyelet ferrule gimbal hasp)
logs=(ledger journal register tally docket)
states=(steady rising falling flat noisy sparse)
units=(counts ticks pulses beats marks)
{
  echo "Pooled Job Allocation"
  for ((i = 2; i <= 3100; i++)); do
    if ((i == 40)); then
      echo "The placement step uses a greedy heuristic that assigns each job to the least loaded node in the pool."
    elif ((i == 2800)); then
      cat <<'PLANT'
Across the four multi-tenant pools in our testbed, Omega's grid-ordered placement method
reduced unused machine-hours by nearly a third relative to the default first-fit policy.
The improvement held under every workload mix we replayed, including bursty traces
drawn from production logs. Because jobs from many tenants are packed onto nodes in a
fixed grid order, fewer servers sit unoccupied while waiting for work. These results
indicate that grid-ordered placement wastes far less capacity in multi-user compute pools.
PLANT
    else
      s=${sensors[i % 8]}; l=${logs[(i / 3) % 5]}; t=${states[(i / 7) % 6]}; u=${units[(i / 11) % 5]}
      echo "Note $i. In trial $((i % 97)) of series $((i / 97)) the $s probe gave a $t reading of $((i * 37 % 1000)) $u and the $l entry was kept as item $((i * 13 % 500))."
    fi
  done
} > texts/omega2023.txt
