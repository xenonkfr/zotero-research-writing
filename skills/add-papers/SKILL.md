---
name: add-papers
description: Adds papers to the project's BibTeX files and Zotero collection from fetched metadata. Writes the bib entry and a log row, and files each work in Zotero as metadata only, with no PDF upload. Use when the user asks to "add these papers", "add to Zotero", "save this paper", "add to the bib", "import references", "find papers on X and store them", or runs /add-papers.
argument-hint: <arXiv ids, DOIs, URLs, a checks/ file, or a search query>
---

# Add papers to the bib and Zotero

Add the works in `$ARGUMENTS` to this project. Follow the `research-rules` skill, especially `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/bib-metadata.md` and `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/zotero-storage.md`. Read both first.

Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`.

## 1. Resolve the list

- **IDs, DOIs, URLs**: use them as given.
- **A `checks/` file**: take the works in its "New prior work" table. Ask the user which to add if there are more than 5.
- **A search query**: search the Zotero library first (`zotero_semantic_search`), then arXiv and Crossref with the queries in section 3 ("Search the literature") of `${CLAUDE_PLUGIN_ROOT}/skills/find-gap/SKILL.md` (read that file; `/find-gap` is user-only, so do not start it). Show the user a short candidate table (title, year, venue, one line of relevance) and add only the ones they pick.

Read `research.config.json` for the bib files, the Zotero collection (`zotero.collection`, `zotero.collection_key`) and the PDF folder.

**Check the binding before the first write.** Run `zotero_search_collections` with the configured name and confirm that a collection with the configured key is among the results.

- Key and name both match: go on.
- The key is empty, or no collection has it, or its name differs: stop. Tell the user what you found and to run `/research-init bind`. Do not add anything.
- If the user asks you to create the missing collection here instead, create it with `zotero_manage_collection(action="create", name=...)`, write its key to `zotero.collection_key`, and say so in the report.

## 2. For each work

1. **Duplicates.** Check the bib files for the DOI, arXiv id or URL, and Zotero (`zotero_search_items` by title; it does not match DOIs). If it is already in both, report it and skip it.
2. **Metadata.** Fetch it (Crossref, arXiv API, publisher BibTeX, or the page). For arXiv works, also look up a published version on Crossref by title and prefer it, keeping the `eprint` field.
3. **Bib entry.** Write it to the papers bib (papers, preprints) or the web bib (everything else), with a fresh key. These are the files in `bibs` of `research.config.json`: the papers bib is the first one, the web bib the second if there is one, unless the user says otherwise.
4. **Log row.** Append to `bib/bib_verification_log.md`: key, where the metadata came from, identifier.
5. **Zotero.** Add the item to the configured collection, metadata only:
   - DOI: `zotero_add_item(source="<doi>", collections=["<collection_key>"], attach_mode="none", if_exists="file")`
   - arXiv: `zotero_add_item(source="https://arxiv.org/abs/<id>", collections=["<collection_key>"], attach_mode="none", if_exists="file")`
   - Web source: add with `zotero_add_item(source="<url>", ...)` and the same arguments, make the dated snapshot, and link it, as in `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/web-snapshots.md`.

Never upload a PDF. Always pass `attach_mode="none"`: the default `auto` attaches an open-access PDF. `if_exists="file"` reuses an item that has the same DOI, arXiv id or URL, so nothing is duplicated.

## 3. Finish

1. Each add response should say the PDF was skipped. Then call `zotero_get_item_children` once with the keys of all items created in this batch. Reads go through Zotero desktop, so a new item can be missing for a minute until it syncs: if a key is not found, wait and retry. None may show an attachment, except the linked snapshot you attached to a web source. If another one does, tell the user which item; do not delete it. An attachment on an item that already existed is expected.
2. Run `zotero_update_search_database` once for the batch.
3. Run the checker (`/check-citations`). New entries are uncited, so they show as INFO lines; there must be no FAIL.
4. Report a table: key, title, bib file, Zotero status (added / already there / failed).
5. Tell the user: **in Zotero desktop, select the new items → right-click → Find Available PDFs**, so the PDFs are stored as linked files in `<pdf_folder>`.

Do not commit unless the user asks; additions usually go in with the next `/ingest-check`.
