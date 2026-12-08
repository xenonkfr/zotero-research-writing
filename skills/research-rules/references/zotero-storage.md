# Zotero storage rules

Zotero tools are named here in short form. The full tool name is `mcp__plugin_zotero-research_zotero__<name>`.

## Setup this assumes

- Zotero desktop is running (the MCP server reads through it at `localhost:23119`) and the web API key is set in the plugin's options (used for writes).
- PDFs are **linked files** in a synced folder (e.g. Google Drive), managed by a file plugin such as Attanger or ZotMoov. The folder for the current project is `zotero.pdf_folder` in `research.config.json`; files are usually named `Author - Year - Title.pdf`.
- Zotero's online file storage is not used (the free tier is 300 MB, and uploaded copies collide with the linked files after sync).

## Which collection

- A project is tied to one collection by `zotero.collection_key` in `research.config.json`. The key is the binding. `zotero.collection` is the name people see, and it can go stale if the collection is renamed in Zotero.
- Pass the key wherever a tool takes a collection: `collections=["<collection_key>"]` and `zotero_get_collection_items(collection_key=...)`. A name can match several collections; a key cannot.
- If the key is empty, or a call says the collection does not exist, stop and tell the user to run `/research-init bind`. Do not fall back to the name, and do not file items without a collection.
- `/research-init bind` verifies the binding. `/research-init bind <name>` changes it.

## Adding items

1. Check for an existing item first: `zotero_search_items` by title (it does not match DOIs), or `zotero_search_by_citation_key` if Better BibTeX is installed. `if_exists="file"` also makes the add reuse an item with the same DOI, arXiv id or URL.
2. Add with `zotero_add_item`:
   - DOI: `zotero_add_item(source="<doi>", collections=["<collection_key>"], attach_mode="none", if_exists="file")`
   - arXiv: `zotero_add_item(source="https://arxiv.org/abs/<id>", collections=["<collection_key>"], attach_mode="none", if_exists="file")`
   - Web page: `zotero_add_item(source="<url>", ...)` the same way, then link the dated snapshot (see `web-snapshots.md`).
3. Always pass `attach_mode="none"`: the default `auto` attaches an open-access PDF. At the end of a batch, call `zotero_get_item_children` once with the keys of all items the batch created. Reads go through Zotero desktop, so a new item can be missing for a minute until it syncs: if a key is not found, wait and retry. None may show an attachment, except the linked snapshot you attached to a web page; if another one does, tell the user. An attachment on an item that already existed is expected.
4. Never upload a file. Never pass a file path as `source` to `zotero_add_item`: that attaches the file. With `zotero_attach_file`, always pass `link_mode="linked"` and a `file_path` inside `zotero.pdf_folder`, because the default `link_mode` is `import`, which uploads. Never pass `url` to it.
5. Run `zotero_update_search_database` after a batch so semantic search sees the new items.
6. Tell the user: "Select the new items in Zotero desktop → right-click → Find Available PDFs." The file plugin then moves the PDFs into the linked folder.

## Reading items

- Topic search: `zotero_semantic_search` (needs the search database; check `zotero_get_search_database_status`).
- Full text: `zotero_get_item_fulltext`, or page-exact `zotero_read_pdf_pages` when you need a location for a citation.
- Collection listing: `zotero_get_collection_items(collection_key, detail="summary")`.
- If the MCP server cannot reach a PDF, read the file in `zotero.pdf_folder` directly.

## Linked-file behaviour to expect

- The file plugin renames linked files to its own pattern (adding " 2" for a second file on the same item) and fixes paths after desktop sync. Put dates in the attachment title or access date, not the file name. Re-check a path only after a sync.

## Never without asking

Deleting, merging or retitling items; moving items between collections; changing tags on items you did not add in this session.
