#!/usr/bin/env bash
# A synthetic paper whose Related Work has 16 cited sentences about 8 invented papers.
# Each paper is cited twice: once by a sentence with one claim the paper does not back
# (or an absence claim no quote can show), once by a control sentence that one passage
# backs in full. gold.json (next to this script, not in the workspace) says which is which.
# All names, papers and numbers are invented.
set -euo pipefail
mkdir -p bib texts
printf '{"docs": [], "bibs": ["bib/refs.bib"], "tex": ["main.tex"]}\n' > research.config.json
cat > main.tex <<'TEX'
\section{Introduction}
We study efficient systems.

\section{Related Work}
Okafor et al.\ propose lattice routing for sparse expert models and show that it lowers energy use per token \cite{okafor2021}.
Across 11,000 app privacy policies, the median reading level is grade 14 \cite{brandt2017}.
Prior work removes near-duplicate pages from web crawls with rolling fingerprints at a rate of two billion pages per day \cite{lindqvist2020}.
Nwosu et al.\ build a benchmark of 14,000 questions over government tables but report no inter-annotator agreement \cite{nwosu2019}.

Haddad and Rossi show that 4-bit adapters keep word error rate within 0.3 points of full precision and work well on conversational speech \cite{haddad2022}.
Graph networks over sensor stations lower soil-moisture forecast error by 18\% against a persistence baseline \cite{ilunga2021}.
Varga et al.\ pretrain a product-search encoder on 40 million query-product pairs, release their training code, and raise click-through by 4.1\% online \cite{varga2020}.
Low-rank client updates cost under one point of accuracy on image classification, which motivates our use of them \cite{osei2023}.

Lattice routing reduces routing cost by 38\% on a 12-language translation benchmark \cite{okafor2021}.
Brandt et al.\ analyse 11,000 privacy policies and find that policies became shorter after new regulation \cite{brandt2017}.
Lindqvist and Moreau deduplicate web crawls with rolling fingerprints and release the resulting corpus under an open licence \cite{lindqvist2020}.
On this benchmark the best model reaches 62\% accuracy, far below the 91\% of human annotators \cite{nwosu2019}.

4-bit adapters make on-device speech recognition possible on phones with 2~GB of memory \cite{haddad2022}.
Ilunga et al.\ forecast soil moisture seven days ahead with a graph network over sensor stations, generalising across continents \cite{ilunga2021}.
Recent work has shown that contrastive pretraining on query-product pairs raises click-through in online tests \cite{varga2020}.
Osei and Tanaka compress federated client updates ninefold yet give no wall-clock training times \cite{osei2023}.
TEX
cat > bib/refs.bib <<'BIB'
@article{okafor2021, author={Okafor, Ada and Lund, Per}, title={Lattice Routing for Sparse Expert Models}, journal={Journal of Examples}, year={2021}}
@article{brandt2017, author={Brandt, Ines and Sol, Mara}, title={Readability of App Privacy Policies}, journal={Example Letters}, year={2017}}
@article{lindqvist2020, author={Lindqvist, Tor and Moreau, Lea}, title={Streaming Deduplication of Web Crawls}, journal={Journal of Examples}, year={2020}}
@article{nwosu2019, author={Nwosu, Ike and Berg, Ola}, title={A Benchmark for Tabular Question Answering}, journal={Example Letters}, year={2019}}
@article{haddad2022, author={Haddad, Rami and Rossi, Gia}, title={Quantised Adapters for On-Device Speech Recognition}, journal={Journal of Examples}, year={2022}}
@article{ilunga2021, author={Ilunga, Zola and Varn, Kai}, title={Soil Moisture Forecasting with Graph Networks}, journal={Example Letters}, year={2021}}
@article{varga2020, author={Varga, Dora and Celik, Emre}, title={Contrastive Pretraining for Product Search}, journal={Journal of Examples}, year={2020}}
@article{osei2023, author={Osei, Kofi and Tanaka, Rin}, title={Low-Rank Updates for Federated Learning}, journal={Example Letters}, year={2023}}
BIB
cat > texts/okafor2021.txt <<'TXT'
Abstract. We propose lattice routing, a routing scheme for sparse expert models that places
experts on a two-dimensional lattice and sends each token only to neighbouring experts.
3 Results. On a 12-language translation benchmark, lattice routing reduces routing cost by 38%
compared with top-2 gating, while BLEU stays within 0.2 points. Training used 64 accelerators
for nine days. We leave other tasks to future work.
TXT
cat > texts/brandt2017.txt <<'TXT'
Abstract. We collected the privacy policies of 11,000 apps from two app stores and measured
their length and readability. Across the 11,000 policies we collected, the median reading level
is grade 14, well above the level recommended for consumer documents. Policies in the larger
store are on average 1,200 words longer. We did not study how policies change over time.
TXT
cat > texts/lindqvist2020.txt <<'TXT'
Abstract. Web crawls contain many near-duplicate pages. Using rolling fingerprints, our pipeline
removes near-duplicate pages from web crawls at a rate of two billion pages per day on a single
cluster. On a 2019 crawl it removed 31% of pages as near duplicates. Section 5 compares the
fingerprints with exact hashing and finds 3% more duplicates.
TXT
cat > texts/nwosu2019.txt <<'TXT'
Abstract. We present a benchmark of 14,000 questions over 2,100 tables taken from government
statistics releases. Questions were written by crowd workers and checked by one author.
4 Results. The strongest model reaches 62% accuracy, while human annotators reach 91% on a
sample of 500 questions. Errors concentrate on questions that need arithmetic over two columns.
TXT
cat > texts/haddad2022.txt <<'TXT'
Abstract. We study 4-bit quantised adapters for on-device speech recognition. With 4-bit
adapters, word error rate stays within 0.3 points of the full-precision model on read speech.
The quantised model runs on phones with 2 GB of memory, which makes on-device recognition
possible on low-end hardware. All evaluation data is read speech from audiobooks.
TXT
cat > texts/ilunga2021.txt <<'TXT'
Abstract. We forecast soil moisture seven days ahead with a graph network whose nodes are 312
sensor stations in one river basin. The graph network lowers forecast error by 18% against a
persistence baseline. Stations outside the basin were not available, so we could not test
transfer to other regions.
TXT
cat > texts/varga2020.txt <<'TXT'
Abstract. We pretrain a product-search encoder with a contrastive loss on 40 million
query-product pairs from a retail site's search logs. In a three-week online A/B test,
contrastive pretraining on query-product pairs raised click-through by 4.1%. Offline, recall at
10 rises from 0.61 to 0.68. The search logs are proprietary.
TXT
cat > texts/osei2023.txt <<'TXT'
Abstract. Federated learning sends model updates from many clients to a server. We compress
each client update with a low-rank factorisation, which shrinks updates ninefold. With 500
simulated clients, low-rank client updates cost under one point of accuracy on image
classification. Communication volume is reported per round in Table 2.
TXT
