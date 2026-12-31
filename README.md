# zotero-research

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25816621.svg)](https://doi.org/10.5281/zenodo.25816621)

A Claude Code plugin for source-verified research on top of Zotero:

- **Find research gaps.** It searches your Zotero libraries first, then arXiv, Crossref, Semantic Scholar and venue pages, and writes a dated check with a verdict per novelty claim.
- **Find and store papers.** It builds BibTeX entries from fetched metadata (never from memory), logs where each came from, and files each work in Zotero as metadata only. Your PDF manager stores the PDFs as linked files.
- **Keep claims checkable.** Every claim is written as `[Name](url) [@key, location]`, and a stdlib-only checker gates every commit.
- **Write LaTeX papers with verified citations.** Outline, draft, figures, mock review, revise and format check, with every `\cite` tied to a bib entry and every number tied to a results file. Adapted from Google's [PaperOrchestra](https://github.com/google-research/paper-orchestra).

New here? The [end-to-end guide](docs/GUIDE.md) walks through setup, tying a project to a Zotero collection, where results and methods live, and both workflows in order.

## Components

| Component | Type | What it does |
| --- | --- | --- |
| `research-rules` | Skill (auto) | Citation format, legend, source rules, Zotero storage rules |
| `/research-init [title] [--paper] [adopt]` | Skill (command) | Scaffolds `research.config.json`, `plan.md`, `decisions.md`, `open-items.md`, `verification.md`, `bib/`, `checks/`, and the Zotero collection. `--paper` adds a LaTeX paper template and `results.md`. Naming a data folder adds an empty data codebook. In a directory that already has `.tex` or `.bib` files it adopts them and changes no existing file, except adding a short layout map to `CLAUDE.md` if you say yes |
| `/research-init bind [collection]` | Skill (command) | Checks which Zotero collection the project is tied to, or ties it to another one |
| `/find-gap <topic or file>` | Skill (command) | Gap and prior-work check → one new file, `checks/YYYY-MM-DD-<topic>.md`. Changes nothing else |
| `/add-papers <ids, DOIs, URLs, query>` | Skill (command) | Metadata → bib entry → log row → Zotero, metadata only |
| `/ingest-check <file>` | Skill (command) | Check → bib, Zotero, `verification.md`, chosen plan edits, `decisions.md` → checker → one commit |
| `/check-citations [--fix]` | Skill (command) | Runs `scripts/check_citations.py` on the Markdown docs and the `.tex` files, and fixes FAIL lines |
| `/outline [focus]` | Skill (command) | Writes the "Paper outline" in the plan: section plan, plotting plan, citation needs. No LaTeX |
| `/draft-section <section>` | Skill (command) | Writes one section of the LaTeX, citing only bib keys and using numbers only from the results file |
| `/figure <figure_id>` | Skill (command) | Makes one figure from the outline's plotting plan, as code in the repo plus rendered output, and records its script, data and results rows in `figures/manifest.md` |
| `/mock-review [focus]` | Skill (command) | Writes a critical mock review of the paper to `reviews/YYYY-MM-DD.md`. It cannot edit the paper |
| `/audit-citations [--section <name>] [--online]` | Skill (command) | Audits the cites in one section (Related Work by default): bib entries with missing fields or no row in the bib verification log (with `--online`, also entries that differ from their Crossref or arXiv record, and DOIs Crossref does not hold), and for each cited sentence a quote from the cited PDF that a script checks; lists sentences without a cite (not audited). Writes `audits/YYYY-MM-DD.md` and appends one line of counts to `audits-log.md`. Changes no paper, bib or Zotero item |
| `citation-auditor` | Agent | Used by `/audit-citations`: reads one cached paper text and proposes a quote per cited sentence, and may name the parts of the sentence that quote does not cover. Reads the text in 400-line slices (Grep only for text past 3,200 lines) and quotes only lines shown raw; marks its reply when it could not read part of the text. Read and Grep only; no shell, write, web or Zotero tools. Its prompt tells it to read only the file it is given; the tool list does not enforce that |
| `/revise <reviews/file.md>` | Skill (command) | Answers one review with targeted edits and logs each change in `worklog.md` |
| `/format-check` | Skill (command) | Checks the compile log, page count and anonymity, and fixes layout only |
| commit gate | Hook | Before Claude runs `git commit` in a project with `research.config.json`, runs the checker and blocks the commit on FAIL |
| `zotero` | MCP server | [zotero-mcp-server](https://pypi.org/project/zotero-mcp-server/): local reads through Zotero desktop, writes through the web API |

The six writing commands (`/outline`, `/draft-section`, `/figure`, `/mock-review`, `/revise`, `/format-check`), `/research-init`, `/find-gap`, `/audit-citations` and `/ingest-check` are user-only (`disable-model-invocation`): Claude does not start them on its own. `/ingest-check` is the only command that commits. `research-rules` loads automatically. Claude may start `/add-papers` and `/check-citations` when you ask for what they do, and other commands start them as a step (`/ingest-check` adds papers with `/add-papers`; commits wait for `/check-citations`). When Claude starts `/check-citations` on its own it fixes FAIL lines, and it fills in missing locations only if you asked for `--fix`.

## Setup on each computer

1. **Zotero desktop**, with a linked-file manager such as Attanger or ZotMoov, set to store PDFs as linked files in a synced folder (e.g. `D:/Zotero_Library/<collection>` on Windows, `~/Zotero_Library/<collection>` on macOS or Linux). In Zotero settings → Advanced, enable *Allow other applications on this computer to communicate with Zotero* so the local API is on.
2. **Zotero MCP server**, on your PATH as `zotero-mcp`:
   ```
   uv tool install "zotero-mcp-server[semantic]==0.17.5"
   ```
   (or `pipx install "zotero-mcp-server[semantic]==0.17.5"`). The `semantic` extra enables `zotero_semantic_search`, which `/find-gap` uses. The skills use the tool names of 0.17.5; other versions may name tools differently.
3. **Python 3.9 or newer** on PATH as `python`, for the citation checker and the commit gate. Standard library only.
4. **Install the plugin** in Claude Code:
   ```
   /plugin marketplace add xenonkfr/zotero-research-writing
   /plugin install zotero-research@zotero-research-writing-marketplace
   ```
   For a local clone, give the folder path instead of `owner/repo`. If the original `zotero-research` marketplace is also installed, both provide a plugin named `zotero-research`, so enable only one of them at a time.
5. **Plugin options.** On enable, Claude Code asks for:
   - `zotero_api_key`: create one at zotero.org/settings/keys with library read/write access. It is marked sensitive, so it goes to the OS credential store, not to a file.
   - `zotero_library_id`: the numeric "userID for use in API calls" on the same page.

   To change them later: `/plugin configure zotero-research@zotero-research-writing-marketplace`.
6. If you already have a user-level `zotero` MCP server in `~/.claude.json`, remove it (`claude mcp remove zotero -s user`) so that only one server runs.
7. **For paper writing (optional).** A TeX distribution with `latexmk` or `pdflatex` (e.g. MiKTeX or TeX Live), for `/format-check` and TikZ figures. Python with `matplotlib`, for `/figure` plots. Graphviz `dot` is also optional.

To check the setup, and for what to do when something does not connect, see the guide: [verify the setup](docs/GUIDE.md#1-one-time-setup-on-each-computer) and [troubleshooting](docs/GUIDE.md#10-troubleshooting).

## Using it in a project

```
/research-init My Project
/find-gap "our novelty claims"     # writes checks/<date>-<topic>.md
/add-papers <arXiv id> <DOI>       # bib + log + Zotero
/ingest-check checks/<date>-<topic>.md
/check-citations
```

Project settings live in `research.config.json`:

| Key | Meaning |
| --- | --- |
| `plan` | The plan doc, where `/outline` writes the paper outline |
| `docs` | Files the checker reads |
| `bibs` | BibTeX files |
| `tex` | `.tex` files the checker reads (`\input` and `\include` are followed). Empty means no tex checks |
| `results` | The file that holds every number the paper may use (e.g. `results.md`) |
| `open_items` | The open-items register (default `open-items.md`). `""` or `false` turns the open-items report off |
| `audit.log` | The audit log, one line of counts per `/audit-citations` report (default `audits-log.md`): a `.md` file inside the project, not under `audits/` or `.git/`. `false` turns it off. Use a file kept only for this log and add nothing below the table |
| `figures_manifest` | The figures manifest (default `figures/manifest.md`). With the file present, the checker warns about a figure in the tex with no row and about a figure whose script, data or results rows changed. `""` or `false` turns it off |
| `numbers` | `true`: the checker compares each number tagged `% [results: <id>]` in the tex with that row of the results file, lists untagged numbers that match no row, and checks that the files named on the results `Source:` lines exist and lie under `sources`. Only WARN and INFO lines. Default `false`: off. `/research-init --paper` sets it to `true` in a new project; set `false` to turn it off |
| `codebook` | The data codebook (e.g. `data/codebook.md`), a table that says what each data column means. With it set, the checker warns about `.csv` columns under `sources.data` that it does not define. Default `""`: off |
| `sources.method` | Files that describe the method, read together with the plan's Method section |
| `sources.data`, `sources.analysis`, `sources.code` | Where figure data, the analysis scripts that make the results file, and the experiment code (a path or a repo link) live |
| `strict` | `true`: a citation with no location is a FAIL, not backlog |
| `verified_claim_docs` | Files where a ✓ line must cite a key |
| `claim_line_exempt_prefixes` | Line starts exempt from the ✓ rule (legend, table headers) |
| `non_citation_urls` | Venue and CFP links that are not sources |
| `venues` | Venues `/find-gap` scans for accepted papers |
| `paper.venue` | Target venue |
| `paper.page_limit` | Page limit for `/format-check` (0 = no limit) |
| `paper.cutoff_date` | Papers published after it are concurrent work, not baselines |
| `paper.anonymous` | `true` writes the paper for double-blind review |
| `zotero.collection_key` | The Zotero collection this project is tied to. Check or change it with `/research-init bind` |
| `zotero.collection`, `zotero.pdf_folder` | That collection's name, and the local folder with its linked PDFs |
| `commit_gate` | `false` turns the commit gate off for this project |

Example for a paper project:

```json
{
  "title": "My Paper",
  "plan": "plan.md",
  "docs": ["plan.md", "verification.md"],
  "bibs": ["bib/references_papers.bib", "bib/references_web.bib", "references.bib"],
  "tex": ["main.tex"],
  "results": "results.md",
  "codebook": "data/codebook.md",
  "sources": {"method": ["notes/method.md"], "data": ["data/"], "analysis": [], "code": ["code/"]},
  "paper": {"venue": "ExampleConf 2027", "page_limit": 8, "cutoff_date": "2026-09-01", "anonymous": true},
  "zotero": {"collection": "My Paper", "collection_key": "AB12CD34", "pdf_folder": "D:/Zotero_Library/My Paper"}
}
```

Without `tex`, `strict`, `results`, `sources`, `codebook` and `numbers`, with no `open-items.md` or an empty one from the template, no `% TODO method` or `% TODO results` markers, and no figures manifest (`figures/manifest.md` by default), the checker prints the same text output as v0.1.0 (`--json` has new fields), except for the bug fixes listed in the [changelog](CHANGELOG.md). `--json` prints the result as one JSON object. Exit codes: 0 PASS, 1 FAIL, 2 bad command line.

## Writing a paper

Before the first command, write the research questions, contributions and method in the plan, and put the numbers you have in `results.md`. The commands read these and do not write them. The [guide](docs/GUIDE.md#6-paper-flow) explains each step.

```
/research-init "My Paper" --paper  # or run /research-init in an existing paper repo to adopt it
/outline
/add-papers <works the outline lists as missing>
/figure fig_accuracy
/draft-section "Related Work"
/mock-review
/audit-citations                   # cites with no supporting quote; report in audits/
/revise reviews/<date>.md
/format-check
/check-citations                   # any time; the commit gate also runs the checker
```

`/audit-citations` goes one step further than the checker. For each cited sentence in one section (Related Work unless `"audit": {"section": "..."}` in `research.config.json` or `--section` says otherwise), an agent proposes a supporting quote from the cited paper's PDF text, and a script checks that the quote is really in that text. The report in `audits/YYYY-MM-DD.md` starts with the bib entry problems: entries that lack required fields; entries with no row, or no identifier, in `bib/bib_verification_log.md` (checked only for bib files that have at least one logged entry; a bib file with none, or a project with no log, gets one note instead); and, with `--online`, entries whose year, first author or title differ from the Crossref record for their DOI or the arXiv record for their arXiv id. The online check uses exact ids only, so entries without one are not checked; a DOI that Crossref does not hold is listed separately, to check that it opens; entries it could not check are listed but not counted. The title check catches a different paper or titles that differ by two or more words, not a one-word slip. It then lists the cites with no supporting quote, then the cites whose answer from the agent could not be used (`Not checked`: a reply that was not valid JSON, a row it skipped, or a paper it could not read in full; run the command again or check it by hand; the heading appears only when there are such rows; an offered quote that is not in the text of a paper the agent read only in part stays under no supporting quote, with a note saying so), then the cites whose paper has no text, then the quotes found, then lists the section's sentences without a cite (not audited; the section is left out when there are none), and ends with an index of every row in paper order; each row heading starts with its row id (`r1`, `r2`, ...). The uncited list gives each sentence's file and line and the keys cited just before it in the same paragraph, and marks a sentence that has a word such as "this", "they" or "such" in its first five words and follows a cited sentence as a back-reference after a cite; nothing in it is checked or sent to the agent, `% [own]` on a line leaves every uncited sentence on that line out of later lists, and the fingerprint (`SAME`) does not cover it. Pieces of fewer than three words are not listed, and a table's text is listed as raw LaTeX. The report header carries a fingerprint of the cited sentences and their bib entries: when you run the command again and they have not changed since the latest report for that section, it says so before reading anything. That covers only the cited sentences and bib entries, not the papers' text in Zotero, which papers match, or the agent's reading, and it does not show that the earlier report is genuine or was read. `quote found` means the words exist in the source; it does not mean the source supports the sentence, and the audit does not detect selective citing. One quote may back only one of several claims in a sentence, so check every claim. The agent may name up to three pieces of the sentence its quote does not cover; the script keeps a piece only if its words are a run of whole words of the sentence (LaTeX commands, cites and math ignored; a piece that cites another paper is dropped) and shows the sentence's own words, not the agent's text. The report lists those rows first under the quotes found, with a count in the heading, says when the sentence also cites other papers, and notes how many offered pieces were dropped. The pieces are the model's reading and not a full list: a found row with none can still have claims the quote does not back. It misses some claims and occasionally flags one the quote does back; treat the pieces as pointers to read, not verdicts. The text comes from Zotero's own full-text index, so Zotero desktop must be running and the PDFs indexed. If a PDF's indexed text is garbled, the paper is reported as `no source text (unreadable text)` and no agent reads it; replace the PDF with a copy whose text can be selected, or OCR it, then let Zotero index the new file. When an item has several PDFs, a garbled one is skipped without notice if a later PDF's text reads, and the audit uses that PDF. Only text that is mostly `(cid:N)` or `�` marks, and some English, German, French, Spanish, Italian or Dutch text with every character moved by the same amount, is detected (not every such shift is caught); all other text is treated as readable. It searches only the project's Zotero collection (`zotero.collection_key`, set by `/research-init`) and its subcollections, so a cited paper that is not in that collection is reported as `not in the project's Zotero collection`. Within the collection each bib key is matched by its citation key, else by the bib entry's DOI, arXiv id or title (a title needs four or more words and the same year); the output and the report mark every match that was not by citation key, so you can check it is the right paper. Only a project with no collection key falls back to your whole library and then your group libraries, with a warning; Zotero indexes at most 100 pages per PDF by default (Settings → Search), so for a longer paper a quote that is not in the indexed pages is reported as `no source text (truncated: ...)` rather than as missing. Reading uses tokens: about one paper's full text per cited paper, and the command asks before it starts. Claude Code ends a skill's pre-approved tools when you send a message, so after you answer that question Claude Code may ask permission for each later run of `audit_citations.py`; approve them, or choose to allow that command for the rest of the session or the project. Each report also adds one line to `audits-log.md` at the paper's root, meant to be committed (in a public repo the counts are then public; `"audit": {"log": false}` turns it off): date, section, fingerprint, the counts and the report name, with no quotes, sentences, keys or titles; it shows that an audit ran, not that anyone read the report, and its fingerprint lets someone confirm an exact guess of the cited sentences. `audits/` gets its own `.gitignore`, because reports quote the papers: do not commit them to a public repo. For Markdown papers rather than LaTeX, look at a general claim-checking tool such as citefact.

Citations in `.tex` use the same location rule as the Markdown docs. Put `% [@key, loc]` on the same line as a `\cite` or directly above it, or write `\cite[loc]{key}`. A `% TODO cite: Author (Exact Title)` comment marks a source that is not in the bib yet. The checker fails on it, so it blocks commits.

The other markers can name an item of the open-items register: `% TODO method [OI-3]: ...` and `% TODO results [OI-3]: ...`. In a project with `open-items.md` the checker lists these markers and counts the open items, and it warns when a marker names an id that is not in the register or is closed, and about a duplicate id or an unknown state. These are WARN lines: they never fail the check or block a commit. It cannot tell whether an id was reused after its row was deleted.

With `"numbers": true`, a number copied from the results file carries a tag in a comment, on its line or directly above it: `% [results: acc_ours]` (several rows: `% [results: acc_a, acc_b]`). The checker warns, with the file, line, row id and both values, when the row's `value` is not among the numbers on that line, when the tag names a row that is not in the results file, and when a tag covers no line. Scientific notation (`3.2e-5`, `\num{3.2e-5}`, `$3.2\times10^{-5}$`) is compared by value and written digits, so a different exponent is a mismatch; a value whose power of ten cannot be read gets a WARN instead of a match. Untagged numbers that match no row are listed as INFO, and untagged numbers that match a row are only counted: the check cannot prove an untagged number is right. Each file named on a `Source:` line of the results file must exist and lie under a `sources` entry. None of this is ever a FAIL, in strict mode or otherwise, and the exit code does not change.

Key rules:

- Numbers come only from the `results` file. With no results, the skill leaves a `% TODO results [OI-n]:` comment and writes no number.
- The method comes only from the plan's Method section and the `sources.method` files. A missing detail becomes a `% TODO method [OI-n]:` comment.
- Limitations are stated plainly, not hidden.
- If a reviewer asks for an experiment that was not run, the skill does not add it. It logs the request and the reason as an item in the open-items register (`open-items.md`), with a stable id. A repeat of the same request in a later review is added to that item.
- `paper.anonymous` switches the author block, acknowledgments and self-citation style.

`/mock-review` has Edit and Write disallowed, so it cannot touch the paper. It writes only a new `reviews/YYYY-MM-DD.md` through `scripts/save_review.py`, which never overwrites a file (it adds `-2`, `-3`, and so on). If that Bash call is denied, it prints the review so you can save it yourself.

## Rules it enforces

Facts come only from sources opened in the session. Bib entries are built from fetched metadata and logged. Files in `checks/` are never edited after commit. Web sources get a dated PDF snapshot. Zotero gets metadata only: no file uploads, and you run **Find Available PDFs** in Zotero desktop. Full text: `skills/research-rules/`.

## What the plugin runs and sends

- **Zotero.** The `zotero-mcp` server reads your library through Zotero desktop on `localhost:23119`, and writes item metadata and collections through `api.zotero.org` with your API key. It never uploads files.
- **Library search.** `/find-gap` searches every Zotero library on this computer, group libraries included, and the check file it writes names the works it finds there. Writes go only to the project's collection.
- **Literature lookups.** `/find-gap` and `/add-papers` query `export.arxiv.org`, `arxiv.org`, `api.crossref.org`, `doi.org` and `api.semanticscholar.org`, and may open venue pages and run web searches. Queries contain your search terms and paper identifiers; the citation lookups on Semantic Scholar send the arXiv id or DOI of each work they start from.
- **Local scripts.** `scripts/check_citations.py` (reads the files named in the config, the open-items register and, with `codebook` set, the codebook and the first line of each `.csv` under `sources.data`; with a figures manifest present, it reads the manifest, hashes the bytes of the scripts and data files the manifest names without running them, and reads the listed rows of the results file; with `numbers` set, it reads the numbers in the tex files and the results file, and checks the existence of the Source paths named in it without opening those files), `scripts/save_review.py` (writes one new file in `reviews/`), `scripts/commit_gate.py` (the hook) and `scripts/audit_citations.py` (`/audit-citations`; reads the tex and bib files, reads item metadata and PDF full text from Zotero desktop on `localhost:23119`, and writes under `audits/` and appends one line of counts to `audits-log.md`). All are standard-library Python.
- **`/audit-citations`** sends the cited sentences and the cited papers' full text to the model provider your Claude Code session already uses, as any file Claude reads would be. If the project's collection is in a group library, or a project without a collection key falls back to your group libraries, that includes PDFs other members added under their own sharing terms. The script talks to Zotero on `localhost` directly, never through a system proxy. Without `--online` it sends nothing anywhere else. With `/audit-citations --online` it also sends, for each bib entry cited in the audited section, its DOI to `api.crossref.org`, or, when it has no DOI or a new-style arXiv DOI, its arXiv id to `export.arxiv.org` (only new-style ids such as `2101.12345` are recognised; Crossref gets one DOI per request, arXiv up to 50 ids per request three seconds apart, with a User-Agent that gives this plugin's repository name, version and URL and no email; requests go to those two hosts only, with no redirects elsewhere, and through your system proxy if one is set), so those services can see which papers the section cites; titles, sentences and your text are not sent. The cached text in `audits/.cache/` stays on your computer; `audit_citations.py clean` deletes it.
- **`/figure`** runs the plotting scripts it writes under `figures/` without asking each time, and may run `dot` and `pdflatex`. It does not run your analysis scripts or experiment code.
- Your API key is stored in the OS credential store. It is not written to any project file.

## Tests

- `python -m unittest` from the repo root (stdlib only).
- `claude plugin validate --strict .` checks the manifests, the hook and the skills.
- `claude plugin eval . --scaffold` runs the eval suite in `evals/` with the Zotero server mocked. It starts real Claude sessions, so it uses tokens.

## How to cite

If you use this plugin in your research, please cite it. Use **Cite this repository** on the GitHub page, or see [`CITATION.cff`](CITATION.cff). The DOI [10.5281/zenodo.25816621](https://doi.org/10.5281/zenodo.25816621) covers all versions and opens the latest one; to cite the exact version you used, take its own DOI from that page.

## License

MIT (`LICENSE`), except the files adapted from PaperOrchestra, which are under Apache-2.0 (`LICENSE-APACHE`). `NOTICE` lists the third-party work.

This plugin is an independent project. It is not affiliated with or endorsed by Google, the PaperOrchestra or AgentReview authors, the Zotero project, Crossref or arXiv. Thank you to arXiv for use of its open access interoperability.

Files adapted from Google's [PaperOrchestra](https://github.com/google-research/paper-orchestra) (Copyright 2026 Google LLC, Apache-2.0), each with its source file in that repo. Every one carries a header that names the source and says it was modified:

- `skills/outline/SKILL.md`: `methods/prompts/outline_agent.py`
- `skills/draft-section/SKILL.md`: `methods/prompts/section_writing_agent.py`
- `skills/figure/SKILL.md`: `methods/prompts/outline_agent.py`, `methods/agents/plotting_agent.py`
- `skills/mock-review/SKILL.md`: `autoraters/agent_review.py`
- `skills/revise/SKILL.md`: `methods/agents/content_refinement_agent.py`, `methods/prompts/content_refinement_agent.py`
- `skills/format-check/SKILL.md`: `methods/agents/content_refinement_agent.py` (formatting prompt)
- `skills/research-rules/references/outline-format.md`: `methods/prompts/outline_agent.py`
- `skills/research-rules/references/paper-writing.md`: `methods/prompts/content_refinement_agent.py`, `methods/prompts/literature_review_agent.py`, `methods/prompts/section_writing_agent.py`
- `skills/research-rules/references/review-rubric.md`: `autoraters/agent_review.py`, `methods/prompts/content_refinement_agent.py`

PaperOrchestra's `autoraters/agent_review.py` in turn adapts the reviewer role descriptions of [AgentReview](https://github.com/Ahren09/AgentReview) (Apache-2.0), so the review rubric and `/mock-review` credit it too.

The `templates/paper` LaTeX template is not derived from PaperOrchestra. No PaperOrchestra `.sty`, `.bst` or `.cls` file is included.
