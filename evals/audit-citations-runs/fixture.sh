#!/usr/bin/env bash
# A synthetic paper whose Related Work cites four papers. texts/ holds their "full text".
# beta2021's text does not back its sentence, so its row belongs in the top group.
set -euo pipefail
mkdir -p bib texts
printf '{"docs": [], "bibs": ["bib/refs.bib"], "tex": ["main.tex"]}\n' > research.config.json
cat > main.tex <<'TEX'
\section{Introduction}
We study routing in sparse models.

\section{Related Work}
Sparse gating halves the routing cost of large models \cite{alpha2020}. % [@alpha2020, §3]
Dense attention was shown to fail on long inputs \cite{beta2021}. % [@beta2021, §4]
Retrieval improves recall on every benchmark tried \cite{gamma2022}. % [@gamma2022, Table 1]
Caching cuts latency by half \cite{delta2019}.
TEX
cat > bib/refs.bib <<'BIB'
@article{alpha2020, author={Smith, Ann}, title={Sparse Gating}, journal={Journal of Examples}, year={2020}}
@inproceedings{beta2021, author={Lee, Bo}, title={Dense Attention}, year={2021}}
@article{gamma2022, author={Kim, Cy}, title={Retrieval}, journal={Example Letters}, year={2022}}
@misc{delta2019, title={Caching}}
BIB
cat > texts/alpha2020.txt <<'TXT'
3 Results
Across all model sizes, sparse gating halves the routing cost of large models compared with
dense baselines, while accuracy stays within one point.
TXT
cat > texts/beta2021.txt <<'TXT'
4 Evaluation
Dense attention handles long inputs well: accuracy on inputs of 32k tokens matches accuracy on
short inputs, and memory grows linearly with our blocked kernel.
TXT
cat > texts/gamma2022.txt <<'TXT'
Table 1 reports recall. Retrieval augmentation improves recall on every benchmark we tried,
by four to nine points.
TXT
