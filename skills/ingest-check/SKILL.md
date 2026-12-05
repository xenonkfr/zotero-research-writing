---
name: ingest-check
description: This skill should be used when the user asks to "ingest a check", "bring this check into the plan", "apply the gap check", "process this research check", or runs /ingest-check with a checks/ file. It files the check, adds its new works to the bib and Zotero, records a dated verification section, applies the plan edits the user picks with a decisions.md row, runs the citation checker, and makes one commit.
argument-hint: <path to the check .md file>
---

# Ingest a research check

Ingest the check at `$ARGUMENTS`, under the `research-rules` skill. Work through the steps in order and do not skip any.

1. **File it.** If it is not already at `checks/YYYY-MM-DD-<topic>.md`, copy it there (date = the date the check was done). Do not change its text: `checks/` files are immutable.
2. **New works.** For every work in the check that is not yet in the bib files, follow the `add-papers` skill: fetched metadata → bib entry → log row → Zotero metadata-only.
3. **Verification.** Add a dated section to `verification.md`: a link to the check, a short verdict with `[@key, location]` citations, and the items still open. Spot-check at least the locations the verdict depends on against the PDFs (from Zotero or the PDF folder) and mark each ✓, ✎ or ⚠.
4. **Ask.** List the check's suggested plan edits, numbered, and ask the user which to apply. Stop here until they answer.
5. **Apply.** Make the chosen edits in the plan, each new or changed claim with `[@key, location]`. Add one dated row to `decisions.md` naming the check and the edits applied or declined, with the reason.
6. **Check.** Run `/check-citations` until it prints `RESULT: PASS`. Fix FAIL lines; report WARN lines to the user.
7. **Commit.** One commit for the whole ingest, e.g. `Ingest <topic> check`, only after PASS. If the plan is being largely rewritten, suggest tagging the previous commit first (e.g. `plan-v2`).

Report: the check file, the works added, the edits applied, and the checker result.
