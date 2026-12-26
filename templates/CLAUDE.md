# <PROJECT_TITLE>

## Research workflow

This project uses the `zotero-research` plugin. Its `research-rules` skill holds the rules (citation format, legend, source and Zotero rules); this file adds only what is specific to this project.

- Config: `research.config.json` (docs, bib files, Zotero collection "<COLLECTION>", PDF folder `<PDF_FOLDER>`). Check or change the collection with `/research-init bind`.
- Paper inputs: numbers come only from the `results` file; the method is section 5 of the plan plus the files in `sources.method`; data, analysis-script and experiment-code paths are in `sources.data`, `sources.analysis` and `sources.code`.
- Data columns: what each CSV column means is in the codebook (`codebook` in the config, if set). A column with no written meaning is not explained in the paper by guessing: leave a `% TODO results [OI-n]` and add a `needs-author` item (with the register off, a `% TODO results` marker with no id).
- Commands: `/find-gap`, `/add-papers`, `/ingest-check`, `/check-citations`, `/outline`, `/draft-section`, `/figure`, `/mock-review`, `/revise`, `/format-check`.
- Paper rules (numbers, claims, anonymity, citations in LaTeX) are in the `research-rules` skill, `references/paper-writing.md`.
- Read PDFs in the Zotero collection or the PDF folder before fetching anything from the web.
- One commit per ingest, only after `/check-citations` prints `RESULT: PASS`.

## Layout

Where this plugin keeps things. Folders appear when their command first runs. Full table: https://github.com/xenonkfr/zotero-research-writing/blob/main/docs/GUIDE.md#4-where-everything-lives

- `research.config.json`: every path the commands use (plan, docs, bibs, tex, results, sources).
- `plan.md` (method in section 5, "Paper outline"), `decisions.md`, `verification.md`, `open-items.md`.
- `bib/`: bib files and `bib_verification_log.md`. `checks/`: gap checks from `/find-gap`.
- `reviews/`: `/mock-review` reports. `worklog.md`: `/revise` log. `figures/`: `/figure` writes its outputs and scripts here.
- `audits/`: `/audit-citations` reports and cached paper text; git-ignored, local only, never commit.
- `audits-log.md`: one line of counts per `/audit-citations` report; commit it with the paper.
<!-- Your own folders, one line each: - folder/: what it holds -->

## Project notes

<!-- Scope, research questions, target venues and deadlines go in plan.md. Put conventions that are specific to this project here. -->
