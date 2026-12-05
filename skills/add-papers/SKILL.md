---
name: add-papers
description: This skill should be used when the user asks to "add these papers", "add to Zotero", "save this paper", "add to the bib", "import references", "find papers on X and store them", or runs /add-papers. It fetches real metadata, writes BibTeX entries and log rows, and files each work in the project's Zotero collection as metadata only, with no PDF upload.
argument-hint: <arXiv ids, DOIs, URLs, a checks/ file, or a search query>
---

# Add papers to the bib and Zotero

Add the works in `$ARGUMENTS` to this project. Follow the `research-rules` skill, especially `references/bib-metadata.md` and `references/zotero-storage.md` in it.

## 1. Resolve the list

- **IDs, DOIs, URLs**: use them as given.
- **A `checks/` file**: take the works in its "New prior work" table. Ask the user which to add if there are more than 5.
- **A search query**: search the Zotero library first (`zotero_semantic_search`), then arXiv/Crossref as in the `find-gap` skill. Show the user a short candidate table (title, year, venue, one line of relevance) and add only the ones they pick.

Read `research.config.json` for the bib files, the Zotero collection and the PDF folder.

## 2. For each work

1. **Duplicates.** Check the bib files for the DOI, arXiv id or URL, and Zotero (`zotero_search_items` by title or DOI). If it is already in both, report it and skip it.
2. **Metadata.** Fetch it (Crossref, arXiv API, publisher BibTeX, or the page). For arXiv works, also look up a published version on Crossref by title and prefer it, keeping the `eprint` field.
3. **Bib entry.** Write it to the papers bib (papers, preprints) or the web bib (everything else), with a fresh key. These are the files in `bibs` of `research.config.json`: the papers bib is the first one, the web bib the second if there is one, unless the user says otherwise.
4. **Log row.** Append to `bib/bib_verification_log.md`: key, where the metadata came from, identifier.
5. **Zotero.** Add the item to the configured collection, metadata only:
   - DOI: `zotero_add_by_doi(doi, collections=[<collection>], attach_mode="none", if_exists="file")`
   - arXiv: `zotero_add_by_url(url="https://arxiv.org/abs/<id>", ..., attach_mode="none", if_exists="file")`
   - Web source: add with `zotero_add_by_url`, make the dated snapshot, and link it, as in `references/web-snapshots.md` of the `research-rules` skill.
   If the configured collection does not exist yet, ask before creating it.

Never upload a PDF. Never use `zotero_add_by_bibtex`; it has attached PDFs despite `attach_mode="none"`.

## 3. Finish

1. Run `zotero_update_search_database` once for the batch.
2. Run the checker (`/check-citations`). New entries are uncited, so they show as INFO lines; there must be no FAIL.
3. Report a table: key, title, bib file, Zotero status (added / already there / failed).
4. Tell the user: **in Zotero desktop, select the new items → right-click → Find Available PDFs**, so the PDFs are stored as linked files in `<pdf_folder>`.

Do not commit unless the user asks; additions usually go in with the next `/ingest-check`.
