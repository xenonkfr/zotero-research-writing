# zotero-research: end-to-end guide

This guide takes you from an empty folder to a checked paper. It covers:

1. [One-time setup on each computer](#1-one-time-setup-on-each-computer)
2. [Start a project](#2-start-a-project)
3. [Tie the project to a Zotero collection](#3-tie-the-project-to-a-zotero-collection)
4. [Where everything lives](#4-where-everything-lives)
5. [Literature flow: gaps, papers, verified claims](#5-literature-flow)
6. [Paper flow: outline to formatted PDF](#6-paper-flow)
7. [Adopt an existing paper repo](#7-adopt-an-existing-paper-repo)
8. [The commit gate](#8-the-commit-gate)
9. [What the output looks like](#9-what-the-output-looks-like)
10. [Troubleshooting](#10-troubleshooting)

Commands are typed in Claude Code. The README has the reference tables; this file has the order to do things in.

## 1. One-time setup on each computer

1. **Zotero desktop** with a linked-file manager (Attanger or ZotMoov), set to store PDFs as linked files in a synced folder. In Zotero settings → Advanced, turn on *Allow other applications on this computer to communicate with Zotero*.
2. **Zotero MCP server**: `uv tool install "zotero-mcp-server[semantic]==0.17.5"` (or `pipx install ...`). It must be on your PATH as `zotero-mcp`. The skills use the tool names of 0.17.5; other versions may name tools differently.
3. **Python 3.9 or newer**, on your PATH as `python`.
4. **The plugin**:
   ```
   /plugin marketplace add xenonkfr/zotero-research-writing
   /plugin install zotero-research@zotero-research-writing-marketplace
   ```
5. **Plugin options.** Claude Code asks for your Zotero API key and numeric library ID, both from zotero.org/settings/keys. Change them later with `/plugin configure zotero-research@zotero-research-writing-marketplace`.
6. For paper writing only: a TeX distribution (`latexmk` or `pdflatex`), and `matplotlib` for plots.

**Verify the setup** before starting a project:

| Check | How | Good result |
| --- | --- | --- |
| MCP server is installed | `zotero-mcp version` in a terminal | `Zotero MCP v0.17.5` |
| Claude Code sees the server | `/mcp` | `zotero` is listed as connected |
| Zotero is reachable | Open Zotero desktop, then ask Claude "list my Zotero collections" | Your collections, with keys |
| Python is found | `python --version` | 3.9 or newer |

## 2. Start a project

In an empty folder (or your project folder):

```
/research-init My Project            # research project
/research-init "My Paper" --paper    # the same, plus a LaTeX paper template
```

It asks up to five things in one message: the Zotero collection name, the PDF folder, venues to watch, whether to make a git repository, and where your method notes, data, analysis scripts and experiment code are. You can skip the last three.

What it creates:

| File | What it is for |
| --- | --- |
| `research.config.json` | All project settings. Every command reads it first |
| `plan.md` | The research plan: problem, related work, questions, contributions, method, evaluation. The single source of truth |
| `decisions.md` | One dated row per decision, with the reason |
| `open-items.md` | The open-items register: one row per thing the paper still needs, with a stable id such as `OI-3` |
| `verification.md` | Dated fact-check passes on the plan |
| `checks/` | One file per gap check. Never edited after commit |
| `bib/references_papers.bib`, `bib/references_web.bib` | BibTeX, built from fetched metadata |
| `bib/bib_verification_log.md` | Where each bib entry's metadata came from |
| `CLAUDE.md` | A short pointer to the rules and a layout map of where files live, for Claude |
| `main.tex`, `references.bib`, `results.md` | Only with `--paper`: the paper, its placeholder bib, and the results file |

It never overwrites a file that exists.

## 3. Tie the project to a Zotero collection

A project belongs to exactly one Zotero collection. Three keys in `research.config.json` record it:

```json
"zotero": {
  "collection": "My Paper",
  "collection_key": "AB12CD34",
  "pdf_folder": "D:/Zotero_Library/My Paper"
}
```

| Key | Meaning |
| --- | --- |
| `collection_key` | **The binding.** Zotero's 8-character key for the collection. Every command that reads or files items uses it |
| `collection` | The collection's name, for people. It can go stale if you rename the collection in Zotero |
| `pdf_folder` | The folder on this computer where that collection's linked PDFs are |

**New collection.** `/research-init` creates one with the name you give (default: the project title) and writes its key.

**Existing collection.** Give its exact name when `/research-init` asks. It finds the collection, tells you how many items it holds, and writes its key. If several collections share the name, it lists them with their parent collection and asks which.

**Check the binding at any time:**

```
/research-init bind
```

It reports the name in the config, the name in Zotero, the key, the item count, and whether the PDF folder exists. It tells you if the collection was renamed, deleted, or never bound, and changes nothing unless you say yes.

**Point the project at another collection:**

```
/research-init bind "Other Collection"
```

It shows the old and new name and key, waits for your yes, edits only the `zotero` keys, updates the line in `CLAUDE.md`, and logs the change in `decisions.md`. It does not move any Zotero item. Drag items between collections in Zotero desktop if you want them in both.

**On a second computer** the key is the same, because it comes from your Zotero library. Only `pdf_folder` may differ. Edit that one line by hand.

`/add-papers` checks the binding before it writes anything. If the key is empty or no longer exists, it stops and sends you to `/research-init bind`, so papers are never filed in the wrong place.

## 4. Where everything lives

| What | Where | Set by | Who writes it | Who reads it |
| --- | --- | --- | --- | --- |
| Research questions, contributions | `plan.md`, sections 3 and 4 | `plan` | You | `/find-gap`, `/outline` |
| **Method** | `plan.md` section 5, plus any files in `sources.method` (design notes, a methods draft) | `plan`, `sources.method` | You | `/outline`, `/draft-section`, `/mock-review`, `/revise` |
| **Results** (every number in the paper) | `results.md` | `results` | You, from your experiments | `/outline`, `/draft-section`, `/mock-review`, `/revise` |
| Raw data, experiment logs | Your own folders, e.g. `data/` | `sources.data` | You | `/figure` (as a figure's `data_source`) |
| **Data codebook** (what each data column means) | e.g. `data/codebook.md` | `codebook` | You | The checker (header rows of the `.csv` files under `sources.data`), `/draft-section`, `/mock-review`, `/revise`, `/figure` |
| Analysis scripts (turn data into the results file and figures) | Your own folders, e.g. `code/` or `analysis/` | `sources.analysis` | You | Named in the results file's `Source:` lines. Never run by the plugin (`/figure` runs only the plotting scripts it writes under `figures/`) |
| Experiment code (the system you ran) | Your own folders, or a repo link | `sources.code` | You | Named in the results file. Never run or fetched by the plugin |
| Paper outline | `plan.md`, section "Paper outline" | fixed heading | `/outline` | `/draft-section`, `/figure`, `/mock-review` |
| Paper source | `main.tex` and what it `\input`s | `tex` | `/draft-section`, `/revise`, `/format-check`, you | the checker, `/mock-review` |
| Figures and their scripts | `figures/<figure_id>.*` | fixed | `/figure` | `/draft-section` |
| Figure manifest (what made each figure) | `figures/manifest.md` | `figures_manifest` | `/figure`, you | the checker, `/figure` |
| Reviews | `reviews/YYYY-MM-DD.md` | fixed | `/mock-review` | `/revise` |
| Citation audits | `audits/YYYY-MM-DD.md`, cached text in `audits/.cache/` (ignored by git) | `audit.section` | `/audit-citations` | you, `/revise` |
| Audit log (one line of counts per report; commit it) | `audits-log.md` | `audit.log` | `/audit-citations` | you |
| Revision log | `worklog.md` | fixed | `/revise` | `/revise` |
| Open items | `open-items.md` | `open_items` | `/revise`, `/draft-section`, `/outline`, you | the checker, `/revise` |
| Gap checks | `checks/YYYY-MM-DD-<topic>.md` | fixed | `/find-gap` | `/ingest-check`, `/add-papers` |
| Bib entries | `bib/*.bib`, `references.bib` | `bibs` | `/add-papers` | the checker, every writing command |
| Source PDFs | The Zotero collection and `zotero.pdf_folder` | `zotero` | Zotero desktop (Find Available PDFs) | every command that cites |

A paper project's config, filled in:

```json
{
  "title": "My Paper",
  "plan": "plan.md",
  "docs": ["plan.md", "verification.md"],
  "bibs": ["bib/references_papers.bib", "bib/references_web.bib", "references.bib"],
  "tex": ["main.tex"],
  "results": "results.md",
  "codebook": "data/codebook.md",
  "sources": {
    "method": ["notes/method.md"],
    "data": ["data/"],
    "analysis": ["analysis/"],
    "code": ["https://github.com/you/experiment"]
  },
  "paper": {"venue": "ExampleConf 2027", "page_limit": 8, "cutoff_date": "2026-09-01", "anonymous": true},
  "zotero": {"collection": "My Paper", "collection_key": "AB12CD34", "pdf_folder": "D:/Zotero_Library/My Paper"}
}
```

**The method has two homes** because some people keep it in the plan and some in separate notes. Use either or both. An empty section 5 is fine when `sources.method` lists the method files; you can add "Method: see notes/method.md" in section 5 as a pointer. List files, not folders, in `sources.method`. A .docx cannot be read, so convert it to Markdown or PDF; a mock review names any listed file it could not read in its header. The writing commands state only what those files state. Where the paper needs a detail they lack, the command leaves `% TODO method: ...` and tells you.

**The results file is yours to fill.** One row per number, each with a stable `id`:

```
## Accuracy on ExampleBench

Source: `data/accuracy.csv`, made by `python analysis/eval.py --split test` on 2026-01-15.

| id | method | dataset | metric | value | unit | n | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| acc_ours_eb | Ours | ExampleBench | accuracy | 81.4 | % | 5 seeds | mean; std 0.6 |
```

A number that is not in this file does not go in the paper. The command leaves `% TODO results [OI-n]: ...` instead (no id when the register is off). Full format: `skills/research-rules/references/results-format.md`.

The checker warns when `results` or a `sources` path is set but missing, so a moved folder shows up at once. A link starting with `http://` or `https://` in `sources.code` is not checked and nothing fetches it. If your analysis and experiment code share one folder, listing it under `sources.code` alone is still fine.

**The codebook says what each data column means.** It is a Markdown table (`templates/codebook.md`) with `Column | Meaning | Unit | File | Source`, and `/research-init` creates an empty one when you name a data folder. With `codebook` set, the checker reads the codebook and only the first line (the header row) of each `.csv` file named in `sources.data` or under a `sources.data` folder. It never reads data rows, sends nothing anywhere, and warns about every column that has no row with a meaning (never a FAIL, except a `codebook` value that is not a string; at most 50 CSV files and 5,000 folder entries are looked at). Parquet, Excel, JSON and TSV data are not checked. The writing commands never explain a column that has no written meaning: they leave `% TODO results [OI-n]` and add a `needs-author` item (with the register off, a `% TODO results` marker with no id).

**Tagging numbers (opt-in).** `/research-init --paper` turns this on for a new project; set `"numbers": false` to turn it off. An existing config is left as it is. With `"numbers": true` in `research.config.json`, the checker compares the numbers in your tex with the results file. Tag each number you copy from a row, on its line or on a comment line directly above it:

```
Ours reaches 81.4\% accuracy. % [results: acc_ours_eb]
```

If a revise round changes `81.4` to `82.1` in the tex but the row still says `81.4`, the checker prints `WARN  numbers: main.tex:12: tag acc_ours_eb expects 81.4; the line has 82.1`. A tag that names no row, a tag that covers no line and a `Source:` path of the results file that is missing or outside `sources` also give a WARN. Tag a number only where the text writes it as the row does: `21` for a row that holds `21/50`, or `eight` for `8`, gives a WARN too. Numbers with no tag are only listed (`INFO  numbers: 227 in the tex; 20 tagged (2 do not match), 180 untagged match a results value, 27 match none:`, then the tex lines); the check cannot prove an untagged number is right. The comparison is by text and never rounds: `81.40` does not match `81.4`. Scientific notation is the exception to comparing by text: `3.2e-5`, `\num{3.2e-5}` and `$3.2\times10^{-5}$` match each other when value and written digits agree, and a different exponent does not match. A power of ten the checker cannot read, where it may belong to the compared value, gets a WARN that the value was not compared. Nothing here is a FAIL, also with `strict`, and the exit code does not change. `/draft-section` and `/revise` write the tags; `/check-citations` only reports these lines and never edits a number, a tag or a results row to clear one.

## 5. Literature flow

```
/find-gap "our novelty claims"          # 1
/add-papers <arXiv ids, DOIs or URLs>   # 2
/ingest-check checks/<date>-<topic>.md  # 3
/check-citations                        # 4
```

1. **`/find-gap`** turns your claims into short, testable sentences and searches your Zotero libraries first: semantic and keyword search together, over every library, group libraries included. Then it searches arXiv, Crossref, Semantic Scholar and venue pages. It follows citations forward and backward from the 3–5 closest works and reads those works in full. It writes one new file in `checks/` with a verdict per claim, and each verdict says whether it rests on full text or on abstracts. It changes nothing else.
2. **`/add-papers`** fetches metadata for each work, writes the bib entry and a log row, and adds the item to your Zotero collection as metadata only. At the end of a batch it checks that no item it created has an attachment. Then **you** select the new items in Zotero desktop → right-click → **Find Available PDFs**, so your file manager stores the PDFs as linked files.
3. **`/ingest-check`** brings the check into the project: it adds the check's new works, writes a dated section in `verification.md`, asks which suggested plan edits to apply, applies them with a `decisions.md` row, runs the checker, and makes one commit. You start it yourself; Claude does not start it on its own, because it commits.
4. **`/check-citations`** runs the checker and fixes FAIL lines. Add `--fix` to also fill in missing locations by opening each source.

Every claim in the plan is written `[Name](url) [@key, location] ✓`, where the location is the section, table, figure or page that supports it.

## 6. Paper flow

Do these first, by hand. The commands depend on them and do not write them for you:

- **Write the plan.** Sections 3 (research questions), 4 (contributions) and 5 (method) of `plan.md`. `/outline` stops if the questions or contributions are missing.
- **Fill `results.md`** with the numbers you have. Without it the commands write no numbers.
- **Set the paper keys** in `research.config.json` if you know them: `paper.venue`, `paper.page_limit`, `paper.cutoff_date`, `paper.anonymous`.

Then:

```
/outline                               # 1
/add-papers <works marked missing>     # 2
/figure fig_accuracy                   # 3
/draft-section "Related Work"          # 4
/mock-review                           # 5
/audit-citations                       # 5a
/revise reviews/<date>.md              # 6
/format-check                          # 7
```

1. **`/outline`** writes the "Paper outline" section of the plan: a section plan, a plotting plan (one row per figure, with its data source), and the list of works to cite, each marked `in bib` or `missing`.
2. **`/add-papers`** for the missing works. Run Find Available PDFs afterwards.
3. **`/figure <figure_id>`** writes `figures/<id>.py`, renders the figure, checks it against the data, and offers to insert it. Its data must be the results file or a file under `sources.data`. It then records the figure in `figures/manifest.md`: the output files, the script, the data files, the results rows it plots and a content stamp (it asks before replacing an existing row). The citation checker reads the manifest and warns when a figure in the tex has no row, and when the script, a data file or a listed results row has changed since the figure was made (the stamp differs). It hashes those files without running them (a file over 64 MiB is not stamped; at most 256 MiB is hashed per run, also on each commit-gate run), ignores line endings, table padding, the order of items and results rows you did not list, never fails over a figure (only a `figures_manifest` setting that is not a string fails), and stays silent when there is no manifest. For a figure you made yourself (a drawing tool, a notebook), write the row by hand from `templates/figures-manifest.md`: leave the stamp empty, run the checker, and copy the stamp from its "not stamped yet" WARN; after a rebuild, copy the new stamp from the "changed" WARN. A figure with no script in the project is written `external: <where it came from>`; it is listed but not checked, and if its source is needed, add an open item. A figure the tex includes with `\input` (a TikZ snippet) lists its `.tex` file as `output`. If you already use DVC, a Makefile or Snakemake to rebuild figures, keep using it; the manifest only adds the results rows and the tex check. The stamp shows that named files or rows changed, not that the figure is right.
4. **`/draft-section <name>`** writes one section, inside that section only. It cites only keys in the bib, writes a `% [@key, location]` comment beside each `\cite`, and copies numbers only from the results file. Repeat per section.
5. **`/mock-review`** writes a critical review to `reviews/<date>.md`. It cannot edit the paper.
   - **`/audit-citations`** (optional, any time after drafting) checks the cites in one section against the cited PDFs. It lists the cited sentences, asks before reading (one agent per cited paper, so it uses tokens), has each agent propose a quote, checks every quote against the PDF text with a script, and writes `audits/<date>.md`: bib entry problems (missing fields; no row or no identifier in `bib/bib_verification_log.md`, checked for bib files that have at least one logged entry, with one note for a bib file that has none or a project with no log; with `/audit-citations --online`, a year, first author or title that differs from the Crossref or arXiv record for the entry's exact DOI or arXiv id; the online check sends only those ids and starts no new request after about 90 seconds; a DOI not in Crossref is listed to check that it opens, and entries it could not check are listed but not counted), then cites with no supporting quote, then cites whose paper has no text (`Zotero not running`, `Zotero local API error <code>`, `no Zotero item`, `not in the project's Zotero collection`, `no PDF`, `no full text`, `unreadable text`, or `truncated` when the quote is not in the pages Zotero indexed), then quotes found. The report also lists the section's sentences without a cite (no such section when there are none), with the keys cited just before them, and marks those with a back-reference word such as "this" or "they" in their first five words after a cite; this list is not checked and not sent to the agent, the fingerprint (`SAME`) does not cover it, `% [own]` on a line leaves every uncited sentence on that line out of later lists, pieces of fewer than three words are not listed, and a table's text is listed as raw LaTeX. Rows with no usable answer from the agent (a reply that was not valid JSON, a row it skipped, or a paper it could not read in full) are listed under `Not checked`, after the cites with no supporting quote: run the command again or check it by hand. An offered quote that is not in the text of a paper the agent read only in part stays under no supporting quote, with a note saying so. A found quote is not proof of support: read it against the sentence. One quote may back only one of several claims in the sentence; found rows where the agent named parts of the sentence the quote does not cover come first, with those parts shown as the sentence's own words (each a run of whole words of the sentence; a note says when the sentence also cites other papers and how many offered pieces were dropped; but chosen by the model and not a full list; it misses some claims and occasionally flags one the quote does back, so treat them as pointers to read, not verdicts). It does not detect a source that qualifies the quote elsewhere. Fix what it finds by hand or with `/revise`, then run it again; each run starts from scratch and writes a new report (`-2`, `-3` on the same day) and adds one line of counts to `audits-log.md` (keep that file for this log only and add nothing below the table). It looks for each paper only in the project's Zotero collection (and its subcollections), by citation key, else by the bib entry's DOI, arXiv id or title; a cited paper missing from the collection shows as `not in the project's Zotero collection`, which usually means it was added outside `/add-papers`. `unreadable text` means the indexed text is garbled, most often from a PDF font without a Unicode map; replace the PDF with a better copy or OCR it, then let Zotero index it. When an item has several PDFs, a garbled one is skipped without notice if a later PDF's text reads, and the audit uses that PDF. Only two patterns are detected: text that is mostly `(cid:N)` or `�` marks, and some English, German, French, Spanish, Italian or Dutch texts with every character moved by the same amount; not every such shift is caught, and any other text, including papers in other languages, short texts and partly garbled texts, is treated as readable. It reads `\cite`, natbib (`\citep`, `\citet`, `\citealp`) and biblatex (`\parencite`, `\textcite`, `\autocite`) commands. Set the section with `"audit": {"section": "Background"}` in `research.config.json` or `/audit-citations --section Background`.
6. **`/revise reviews/<date>.md`** answers one review with targeted edits, shows the diff, and logs every change in `worklog.md`. Requests it cannot meet (an experiment you did not run) go into `open-items.md` under a stable id, not into the paper. A point that repeats an open item is added to that item and is not logged again; a point that only resembles an item becomes a new one marked `near OI-n`. The plan table has an `OI` column that shows each match, so check it there. Claude does the matching and can be wrong; a wrong match changes only the register and the worklog, both in the diff you accept or revert.
7. **`/format-check`** compiles, checks the log, the page limit and anonymity, and fixes layout only.

Steps 5 and 6 can repeat. All of these are commands you start; Claude does not start them on its own. Each one runs the checker at the end and none of them commits unless you ask.

**Signing off an audit.** The plugin keeps no sign-off record. When you have read every row of a report and want to record that, put it in git: commit the paper with a trailer such as `Citations-audited: Related Work, 32 rows, fingerprint 3f9c0a1b2d4e, 2026-12-09` (the fingerprint is in the report header), or tag that commit. `git log --grep Citations-audited` finds it later, and `git diff <commit> -- <section file>` shows what changed since. The fingerprint changes when a cited sentence (its words, its file, its order, the keys it cites or its recorded location) or one of its bib entries changes, including fields inherited through `crossref`; editing a sentence without a cite does not change it. It shows whether those changed, not that anyone read the report; it does not cover the papers' text in Zotero. Anyone can compute it, so a report placed in `audits/` by someone else can also match. A fingerprint in a public commit reveals nothing readable, but it lets someone confirm an exact guess of the cited sentences. The audit log, `audits-log.md`, records what ran; the trailer records what was read. `/audit-citations` writes one line there for each report (date, section, fingerprint, the counts and the report name; no quotes, sentences, keys or titles), and you commit it when you choose. In a public repo those counts are public, and each line's fingerprint is public in the same way as the trailer's; `"audit": {"log": false}` turns the log off. If two co-authors both added lines, git can report a conflict at the end of the file: keep both lines.

Markers the commands leave for you:

| Marker in the `.tex` | Meaning | How to clear it |
| --- | --- | --- |
| `% TODO cite: Author (Exact Title)` | A source that is not in the bib. The checker FAILS on it | `/add-papers`, then redraft that citation |
| `% TODO results [OI-n]: ...` | A number the results file does not hold | Add the row to `results.md`, then redraft |
| `% TODO method [OI-n]: ...` | A method detail neither the plan nor `sources.method` states | Write it there, then redraft |

The `[OI-n]` names the item's row in `open-items.md`. In a project with that file the checker lists the markers and counts the open items:

```
INFO  3 open items (1 needs-author, 1 needs-run, 1 open), 2 closed; 3 TODO markers:
       main.tex:95: method [OI-1]
       main.tex:162: results [OI-2] [OI-5]
       main.tex:177: method (no id)
```

A marker that names an id missing from the register or closed there gets a WARN line. These warnings never block a commit. To give an older marker an id, add a row for it to `open-items.md` and write the id into the marker by hand (`% TODO method [OI-4]: ...`); `/revise` also adds the id when it links a review point to the marker. The checker cannot tell whether an id was reused after its row was deleted. The register is a normal tracked file that shows what the paper still lacks: if your paper repo is public, so is that list.

## 7. Adopt an existing paper repo

In a folder that already has `.tex` or `.bib` files:

```
/research-init adopt
```

It finds the main `.tex` files and the bib files they use, writes `research.config.json` to match, creates only the files that are missing, binds the Zotero collection, and runs the checker. It changes no existing file, with two exceptions: it fills an empty `zotero.collection_key` in a config that already exists, and it can add a short "Layout" section to `CLAUDE.md`.

The Layout section says where the plugin's files and folders are, with the paths your config names. If your `CLAUDE.md` has no `Layout` heading, adopt shows the section and adds it at the end only if you say yes. It also lists your other top-level folders and asks what each holds; only the ones you describe get a line. Adopt creates no `CLAUDE.md`. A project set up before 0.7.0 gets the section by running `/research-init adopt` again, or by copying it from `templates/CLAUDE.md`.

Expect a backlog of "citations have no location yet". That is normal for an adopted paper and is not a failure. Clear it over time with `/check-citations --fix`, or leave it.

If the paper's FAIL lines cannot be fixed yet, turn the commit gate off for this project (next section) so Claude can still commit.

## 8. The commit gate

The plugin installs a hook. When Claude is about to run `git commit` inside a project that has a `research.config.json`, the hook runs the citation checker first. If the checker reports FAIL, the commit is blocked and Claude is shown the FAIL lines.

- It does nothing in folders without a `research.config.json`.
- It only covers commits Claude runs. Commits you type in your own terminal are not checked.
- It needs `python` on your PATH. If only `python3` exists, the hook cannot start and commits are not gated.
- To turn it off for one project, add `"commit_gate": false` to `research.config.json`.

## 9. What the output looks like

The checker, on a project with problems:

```
bib entries: 5 (bib/references_papers.bib, bib/references_web.bib)
WARN  plan.md:10: https://example.org/other differs from the URL in lee2019agents
INFO  2 citations have no location yet (backlog):
       plan.md:6: lee2019agents
       verification.md:4: web2022doc
INFO  1 bib entries never cited: nguyen2021unused
FAIL  plan.md:7: unknown key [@ghost2000]
FAIL  plan.md:8: link without [@key]: https://docs.example.com/guide
FAIL  plan.md:9: https://arxiv.org/abs/2002.99999 does not match eprint of park2018arxiv (1801.00001)
FAIL  plan.md:11: ✓ claim with no [@key] or verification.md pointer
RESULT: FAIL
```

FAIL blocks a commit. WARN is for you to look at. INFO is backlog. For scripts and CI, `python scripts/check_citations.py --json` prints the same result as one JSON object, and the exit code is 0 for PASS, 1 for FAIL and 2 for a bad command line.

A gap check (`checks/<date>-<topic>.md`) has five parts:

1. A verdict per claim (open, partly covered, covered), which says whether it rests on full text or on abstracts.
2. The new prior work, with the location of the relevant passage and the depth read (full text or abstract).
3. Notes on works already cited.
4. Suggested plan edits (not applied).
5. The limits of the search: every query with its hit count, the works the citation search started from with how many of their citations and references were screened, close works that could not be opened in full, and a note when the Zotero search index holds metadata only.

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Zotero tools are missing in Claude Code | `zotero-mcp` is not on PATH, or the plugin is disabled | Run `zotero-mcp version`; check `/mcp` and `/plugin` |
| Reads fail, "cannot connect" | Zotero desktop is closed, or the local API is off | Open Zotero; settings → Advanced → allow other applications |
| Reads work, adding a paper fails | Wrong API key, key without write access, or wrong library ID | `/plugin configure zotero-research@zotero-research-writing-marketplace` |
| Two sets of Zotero tools | A user-level `zotero` MCP server is also set up | `claude mcp remove zotero -s user` |
| Two plugins named `zotero-research` | Another marketplace also provides one | `/plugin`, then disable one of them |
| `/add-papers` stops at "check the binding" | The collection was renamed or deleted, or the key is empty | `/research-init bind` |
| `/find-gap` says semantic search is not installed | The MCP server was installed without the `semantic` extra | Reinstall with `"zotero-mcp-server[semantic]==0.17.5"` |
| A gap check says "metadata-only index; PDF passages not searched" | The semantic index has no passage-level records | Run `zotero-mcp update-db --fulltext` in a terminal. Later checks then search PDF passages |
| A command calls a Zotero tool that does not exist | Another version of the MCP server is installed | Reinstall with `"zotero-mcp-server[semantic]==0.17.5"`; `zotero-mcp version` should print `Zotero MCP v0.17.5` |
| `WARN  numbers: ... tag ... expects ...` | A tagged number in the tex differs from its results row | Decide which is right; fix the tex or the results row yourself |
| `WARN results: ... not found` | `results` or a `sources` path points to a file that moved | Fix the path in `research.config.json` |
| `FAIL ...: not valid UTF-8` | A bib or doc was saved in another encoding | Save it as UTF-8 |
| Claude's commits are blocked | The checker reports FAIL | Run `/check-citations`; or set `"commit_gate": false` |
| `/mock-review` or `/format-check` stops at once | `tex` is empty in the config | Set `"tex": ["main.tex"]` |
