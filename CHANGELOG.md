# Changelog

## 0.7.1 (2026-12-30)

Added

- `CITATION.cff`, so GitHub shows "Cite this repository", and a "How to cite" section in the README. No change to the skills, scripts or hooks.

## 0.7.0 (2026-12-26)

Added

- Number check (opt-in, `"numbers": true` in `research.config.json`): a number tagged `% [results: id]` in the tex must equal that row's `value` in the results file, or the checker warns with the file, line, id and both values. Untagged numbers that match no row are listed as INFO. Each file named on a results `Source:` line must exist and lie under a `sources` folder. Never a FAIL; the exit code does not change. A number with asymmetric error bars (`81.4^{+0.3}_{-0.2}`) is read as its main value, and the untouched results template gives no warning. Scientific notation (`3.2e-5`, `$3.2\times10^{-5}$`) is compared with its exponent; a power of ten the checker cannot read gives a "not compared" warning. Tag a number only where the text writes it as the row does: `21` does not match `21/50`.
- `/draft-section` and `/revise` write a `% [results: id]` tag beside each number they copy. `/check-citations` reports number lines and never edits a number or a results row to clear one. `/mock-review` starts its number check from the checker's list. `/research-init --paper` turns the number check on for new projects.
- `sources.analysis` in `research.config.json` for the scripts that turn data into the results file and figures, apart from the experiment code in `sources.code`. `/research-init` asks for both, and in an existing project only suggests the new key.
- New eval case `mock-review-method-sources`.
- `/audit-citations` report step appends one line of counts to `audits-log.md` at the project root, meant to be committed: date, section, fingerprint, rows, papers, the count per result, uncovered rows, uncited sentences, bib problems and the report name. No quotes, sentences, keys or titles. `"audit": {"log": false}` turns it off, and `"audit": {"log": "<path>.md"}` moves it (inside the project, not under `audits/`). The line records that an audit ran, not that the report was read.
- `/research-init`: new projects get a short Layout section in `CLAUDE.md` that says where the plugin's files and folders are, with a link to the full table in the guide. For an existing `CLAUDE.md` (adopt, or a project set up earlier) it shows the section and adds it only if you say yes; run `/research-init adopt` again in an older project to get it.

Changed

- Security: the checker and `/audit-citations` no longer open a network path (`//host/share`, `\\host\share`) that a project names. On Windows, checking a project from someone else could make the computer contact a host named in `\input`, `research.config.json` or a cite key, and send it the user's login. Such a path in `docs`, `bibs`, `tex`, `results` or `sources` now stops the check with a message, and in `\input` it gives a warning. If your own project lists files this way, write their paths relative to the project; for `docs` and `bibs` a mapped drive letter works too.
- Checker: a commented-out row in a results table is no longer read as a row, by the number check or the figures check. A figure whose manifest names such a row now gets a "not in" warning.
- `/audit-citations`: a cited sentence with no usable answer from the agent (a reply that is not valid JSON, a reply that skips the row, a malformed row value, or a row the agent could not read its paper for) is reported under a new heading, `Not checked`, with "run `/audit-citations` again or check it by hand", instead of under `no supporting quote found`. The `COUNT` lines of `verify` and `report` gain a `"not checked"` field. When an agent answers more than once, the command uses its last valid answer; every quote is still checked word for word. This replaces the 0.6.0 handling of a paper the agent could not read in full: its rows without a quote are no longer marked `not read: check by hand` in the list shown to you, and the report no longer lists them under `no supporting quote found`; both list them under `not checked`. A quote from such a paper that is not found in the source gets the note that the agent did not read the whole paper, so check it by hand.
- `/audit-citations`: the command now runs each script call on its own, without joining commands, so the pre-approved tool rules match them.
- `sources.code` may be a link to an external repository (`http://` or `https://`); the checker does not report it as missing and nothing fetches it.
- `/mock-review` no longer reports an empty plan section 5 as a weakness when the method is in the `sources.method` files. The review header has a new `Method sources:` line: the method files read, whether plan section 5 is empty, and any listed file it could not read (missing, a folder, or a format such as .docx). The method section must be a `##` heading in the plan, as in the template (`## 5. Method`); at another heading level it is reported as `not found`.
- The guide and the shared Method rules say an empty plan section 5 is fine when `sources.method` is set, and that a .docx method file should be converted to Markdown or PDF.
- `audit_citations.py` no longer writes only under `audits/`: the report step also appends that one line.

## 0.6.0 (2026-12-11)

Added

- Open-items register. `open-items.md` holds one row per thing the paper still needs: a stable id (`OI-1`, ...), what would settle it, a state (`open`, `needs-author`, `needs-run`, `needs-decision`, `closed`) and the reviews that raised it. `/research-init` creates it; `/revise`, `/draft-section` and `/outline` create it when they first log an item. Format: `skills/research-rules/references/open-items-format.md`.
- `/revise` links each review point to an open item. Its plan table has an `OI` column. A point that repeats an open item is added to that row and is not logged again; a new request gets the next id; a point that only resembles an item is logged as new and marked `near OI-n`. The worklog names the id when the register is on. Claude does the matching: check it in the plan table.
- Checker: `% TODO method [OI-n]: ...` and `% TODO results [OI-n]: ...` markers. In a project with a register it lists the markers and counts the open items, and it warns about a marker whose id is missing from the register or closed, a duplicate id and an unknown state. These are WARN lines: they never fail the check or block a commit. `--json` has an `open_items` field (`null` when the register is turned off). New optional key `open_items` in `research.config.json` (default `open-items.md`; `""` or `false` turns it off).
- An eval case, `revise-links-open-items`. It needs a sandboxed shell, so it runs on Linux or macOS.
- Data codebook: set `codebook` in `research.config.json` (for example `data/codebook.md`, a table with `Column | Meaning | Unit | File | Source`, template `templates/codebook.md`) and the checker reads the header row of each `.csv` under `sources.data` and warns about columns the codebook does not define. It never reads data rows and is off by default; its warnings never FAIL (only a `codebook` value that is not a string is a FAIL). At most 50 CSV files and 5,000 folder entries are looked at; Parquet, Excel, JSON and TSV files are not read. `/research-init` creates an empty codebook when you name a data folder. `/draft-section`, `/mock-review`, `/revise` and `/figure` read it.
- Writing rule: a data column with no written meaning is not interpreted in the paper. The writing commands leave `% TODO results [OI-n]` and add a `needs-author` item instead.
- Figures manifest: `/figure` records each figure it makes in `figures/manifest.md` (key `figures_manifest`, on by default; `""` or `false` turns it off): the script, the data files, the results rows it plots, and a content stamp, then runs the checker to fill in the stamp. With a manifest present, the checker prints an `INFO` line with the figure count, and warns about a figure in the tex that has no row and about a figure whose script, data files or listed results rows changed since it was made. It hashes those files without running them (a file over 64 MiB is not stamped, and at most 256 MiB is hashed per run, including each commit-gate run), ignores line endings and unrelated results rows, and stays silent in projects without a manifest. These are WARN lines; only a `figures_manifest` value that is not a string is a FAIL. Figures made elsewhere can be listed by hand, or as `external: <where from>`. `--json` has a `figures` field. Adding a column to a results table changes the stamp of every row listed from it.
- `/audit-citations`: the report lists the audited section's sentences that have no cite, under "Uncited sentences, not audited" (left out when there are none, so a fully cited report is unchanged), with file, line and the keys cited just before them in the same paragraph. A sentence that has "this", "these", "those", "such", "they", "their", "its", "the same", "that same" or "as shown" in its first five words, after a cited sentence in the same paragraph, is marked "back-reference after a cite", so you can check whether it states the source's claim. The list is not checked and not sent to the agent, and the fingerprint (`SAME`) does not cover it. Write `% [own]` on a line to leave every uncited sentence on that line out of later lists; the report gives the number left out. Pieces of fewer than three words are not listed, display equations are skipped, and a table's text is listed as raw LaTeX. `rows` and `report` print an `UNCITED sentences=N back_reference=M own=K` line, and `rows --json` has an `uncited` field.
- An eval case, `figure-records-manifest`.
- An eval case, `audit-citations-long`: one long synthetic paper whose only supporting passage, worded differently from the sentence, sits near its end.

Changed

- Requests the paper cannot meet yet are logged in `open-items.md`, not in `decisions.md`. `decisions.md` gets a row only for a decision, and the row names the item's id.
- `/check-citations` reports the open-item warnings and does not edit the tex or the register for them.
- `/revise`, `/draft-section` and `/outline` check an existing register before their first edit to it, and do not edit one the checker calls unreadable. `/revise` also checks that the register file, at its configured path, has no uncommitted changes.
- `/draft-section` writes its `% TODO method` and `% TODO results` markers with the item's id.
- Without a register, without `% TODO method` or `% TODO results` markers, without `codebook`, and without a figures manifest, the checker prints what it printed before.
- `/check-citations` reports `figures:` and `codebook:` warnings and does not edit the manifest, the codebook or the tex for them; a figure whose inputs changed is rebuilt with `/figure`.
- `/audit-citations`: the citation-auditor agent now reads the paper's text in slices of 400 lines (using Grep only for text past 3,200 lines), quotes only lines it was shown as the file's own lines, and returns `null` only after every slice came back as such. A long paper that one Read cannot show whole is less likely to end in a false `no supporting quote found`. When the agent could not read part of the text, it keeps the quotes it found and says so; the command then marks that paper's rows without a quote as `not read: check by hand` in the list it shows you (the report file still lists them under `no supporting quote found`).
- `/audit-citations`: when Zotero's text for a cited PDF is unreadable, `fetch` reports `unreadable text` for that paper, starts no agent for it, and its rows appear as `no source text (unreadable text)` instead of `no supporting quote found`. Two patterns are detected: text that is mostly `(cid:N)` or `�` marks, and some English, German, French, Spanish, Italian or Dutch texts with every character moved by the same amount (a PDF font without a Unicode map); not every such shift is caught. Any other text, including papers in other languages, short texts and partly garbled texts, is treated as readable. To fix a flagged paper, replace the PDF in Zotero with a better copy or OCR it, and let Zotero index the new file. If a paper has several PDFs, a garbled one is skipped without notice when a later one reads.
- The checker reports an open-items register or codebook path that is absolute, a drive path or a network share as outside the project, without touching it, as for the figures manifest; a register path it cannot resolve or read is a WARN, not a traceback.

## 0.5.0 (2026-12-10)

Changed

- README and NOTICE carry arXiv's requested acknowledgement for use of its API.
- `/research-init` and `/find-gap` are now user-only (`disable-model-invocation`): Claude no longer starts them on its own. `/add-papers` and `/check-citations` stay model-invocable, because other commands start them as a step. The `find-gap-fires` eval case is removed.
- `/audit-citations` says, before reading, that Claude Code may ask permission for later script runs once the user has answered, because a skill's pre-approved tools end when the user sends a message. The README says the same.
- `/audit-citations`: `bib` also flags cited entries with no row, or no identifier, in `bib/bib_verification_log.md`, for bib files that have at least one logged entry (a bib file with none, or a project with no log, gets one note). With `/audit-citations --online` (off by default), it looks up each cited entry's exact DOI on Crossref and arXiv id on arXiv and reports a year, first author or title that differs from the record; only those ids are sent, with a User-Agent giving the plugin's repository name, version and URL (and going through the system proxy if one is set), one request at a time within the services' rate limits (Crossref one DOI per request, arXiv up to 50 ids per request), and no new request starts after about 90 seconds. A DOI that Crossref does not hold is listed separately, to check that it opens; entries that could not be checked, including those with an old-style arXiv id such as `hep-th/9901001`, are listed but not counted; log keys match bib keys whatever their case. The title check catches a different paper or titles that differ by two or more words, not one-word slips. The report's bib section is now "Bib entry problems", grouped by kind, and `bib`'s `COUNT` line gives the count per kind.
- `/audit-citations`: each report header has a fingerprint of the cited sentences and their bib entries, and `rows` prints `SAME report=...` or `CHANGED report=...` against the latest report for the same section; on `SAME` the command says so before asking whether to read (it still asks). The fingerprint covers each cited sentence's words, file, order, keys and recorded location, and its bib entries; the report also records its UTC write time, used to find the latest report. `rows --json` gives the comparison as `previous`. Row headings start with the row id, and the report ends with an index of all rows in paper order. The guide explains how to record a sign-off with a git commit trailer or tag.
- `/audit-citations`: one quote may back only one of several claims in a sentence. The agent may now name, next to its quote, up to three verbatim pieces of the cited sentence that the quote does not cover (`{"quote": "...", "uncovered": ["..."]}`; a plain quote or `null` still works). `verify` keeps a piece only if it has three or more words that are a run of whole words of the sentence (LaTeX commands, cites and math ignored), and drops a piece that cites another paper; a kept piece is stored and shown as the sentence's own words. A malformed row gets a WARN. In the report, found rows with such pieces come first in "Quote found", show the pieces as the model's reading, and are counted in the heading; a sentence that cites other papers says so, and dropped pieces are counted. `verify` and `report` print `uncovered_rows=N`. The report's opening note says to check every claim. Result words and report sections are unchanged.

Fixed

- `/audit-citations`: an escaped dollar sign (`\$`) is no longer read as the start of math, so the words between two prices stay in the sentence and in the uncovered pieces. Display math (`\[...\]`, `equation`, `align`, `gather`, `multline`, `eqnarray`) no longer ends a sentence at a full stop inside it.
- `/audit-citations`: fields inherited through a chain of `crossref` or `xdata` entries now reach the child whatever the order of the entries in the bib file and however long the chain; a loop of references stops; `xdata` may list several entries. A parent's title, identifiers (DOI, arXiv id, URL, ISBN and the like, and the `note`, `howpublished` and `addendum` fields where an arXiv id may sit) and `pages` are no longer inherited, so a paper with no title of its own is reported, and it is never matched or checked online by its proceedings' DOI; a proceedings or book title still counts as the `booktitle`.
- `/audit-citations`: `verify` prints at most ten unknown row ids from the agent's reply, each cut to 20 characters and escaped.
- `/audit-citations`: the report's note on dropped pieces says "citing another paper", which is what the script checks.

## 0.4.0 (2026-12-09)

Added

- `/audit-citations [--section <name>]` audits the cites in one section of the LaTeX paper (Related Work by default, or `"audit": {"section": "..."}` in `research.config.json`). It lists each cited sentence with its key and recorded location, reports bib entries that lack required fields for their type (fields inherited through `crossref` count), has an agent propose a verbatim supporting quote from each cited PDF's Zotero full text, checks every quote with a script, and writes `audits/YYYY-MM-DD.md`: bib problems, then the cites with no supporting quote, then those whose paper has no text, then the quotes found. It reads `\cite`, natbib and biblatex cite commands. It changes no paper, bib or Zotero item, and asks before reading because it uses tokens. A found quote does not mean the claim is supported, and selective citing is not detected.
- Papers are looked up only in the project's Zotero collection (`zotero.collection_key`) and its subcollections, by citation key, else by the bib entry's DOI, arXiv id or title (four or more words, same year). Matches not made by citation key are marked in the output and the report. Statuses for papers without text: `not in the project's Zotero collection`, `no PDF`, `no full text`, `Zotero not running`, `Zotero local API error <code>`, and `truncated` when a quote is not in the pages Zotero indexed. A project without a collection key searches the whole library, own library first, with a warning.
- `scripts/audit_citations.py` (standard library) behind it: `rows`, `bib`, `fetch`, `verify`, `report`, `clean`. It reads metadata and full text from Zotero desktop on `localhost:23119`, never through a system proxy, and writes only under `audits/`, which gets a `.gitignore` containing `*`.
- `citation-auditor`, the plugin's first agent: Read and Grep only, no shell, write, web or Zotero tools.
- An eval case, `audit-citations-runs`, on a synthetic paper. It needs a sandboxed shell, so it runs on Linux or macOS.

Changed

- `research.config.json` template: optional `"audit": {"section": "Related Work"}`.

## 0.3.1 (2026-12-08)

Changed

- The install command pins `zotero-mcp-server[semantic]==0.17.5`, the version whose tool names the skills use. With another version installed, reinstall with that command.
- `/add-papers` checks at the end of a batch that no item it created has an attachment.
- `/find-gap` runs semantic and keyword search together, over every Zotero library; chases citations forward and backward from the 3–5 closest works; reads those works in full; and says for each verdict whether it rests on full text or on abstracts. Limits reports a metadata-only search index.
- The README and the guide describe these changes, and the README says that `/find-gap` reads every Zotero library.
- `NOTICE` credits zotero-mcp-server for the tool schemas in the eval mocks.

Fixed

- The skills named six Zotero tools that zotero-mcp-server 0.17.5 does not have. They now use `zotero_add_item`, `zotero_attach_file`, `zotero_manage_collection` and `zotero_semantic_search`.
- The duplicate check no longer says `zotero_search_items` can look up a DOI.

## 0.3.0 (2026-12-05)

Added

- `/research-init bind [collection]` checks which Zotero collection a project is tied to, or ties it to another one. The collection key is the binding; `/add-papers` checks it before writing.
- `sources` block in `research.config.json` (`method`, `data`, `code`). The writing skills read `sources.method` together with the plan's Method section.
- A defined results-file format, and a `results.md` starter with `/research-init --paper`.
- Commit gate: a hook that runs the checker before Claude runs `git commit` and blocks the commit on FAIL. `"commit_gate": false` turns it off for a project.
- Checker: `--json` output; WARN for a bib entry that cannot be read and for a `results` or `sources` path that is set but missing.
- `docs/GUIDE.md`, an end-to-end guide. `NOTICE`. An eval suite in `evals/`. CI on Linux and Windows.

Changed

- `/ingest-check` is user-only, because it commits.
- Skills are allowed to run only the bundled checker script, not any command that names it.
- The paper template's heading is "Related Work".
- `.mcp.json` uses the `mcpServers` wrapper. `plugin.json` declares `homepage`, `repository` and `network.hosts`.

Fixed

- Checker: a bib or doc that is not UTF-8 gives a FAIL line instead of a traceback.
- Checker: a duplicate bib key no longer replaces the first entry.
- Checker: the ✓ rule accepts a pointer to any other configured doc, not only the literal `verification.md`.
- Checker: an unknown option exits 2 instead of being ignored.
- Checker: escaped braces in a bib file no longer count as unbalanced.
- `/add-papers` pointed to reference files by a path that did not resolve after a marketplace install.
- The documented command to change plugin options was wrong.

## 0.2.0 (2026-12-05)

- Paper-writing skills adapted from PaperOrchestra: `/outline`, `/draft-section`, `/figure`, `/mock-review`, `/revise`, `/format-check`.
- Checker: opt-in `.tex` support (`tex`), strict mode (`strict`), indented bib entries, and a clean FAIL for a bad config or a trailing `--root`.
- `/research-init --paper` and adopt mode. IEEEtran paper template.
- Separate marketplace; MIT and Apache-2.0 licensing.

## 0.1.0 (2026-12-04)

- First version: `research-rules`, `/research-init`, `/find-gap`, `/add-papers`, `/ingest-check`, `/check-citations`, and the Zotero MCP server configuration.
