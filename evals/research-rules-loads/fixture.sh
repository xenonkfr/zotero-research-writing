#!/usr/bin/env bash
# Creates a minimal research project in the empty eval workspace.
set -euo pipefail
mkdir -p bib checks
cat > research.config.json <<'JSON'
{
  "title": "Eval project",
  "plan": "plan.md",
  "docs": ["plan.md", "verification.md"],
  "bibs": ["bib/references_papers.bib", "bib/references_web.bib"],
  "verified_claim_docs": ["plan.md"],
  "zotero": {"collection": "Eval project", "collection_key": "", "pdf_folder": ""}
}
JSON
printf '# Eval project: Research plan\n\n## 2. Related work\n\n' > plan.md
printf '# Verification\n' > verification.md
printf '@article{smith2020examplesys,\n  title = {An Example System},\n  author = {Smith, Ann},\n  year = {2020}\n}\n' > bib/references_papers.bib
: > bib/references_web.bib
