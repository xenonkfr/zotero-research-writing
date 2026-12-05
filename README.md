# zotero-research

A Claude Code plugin for source-verified research on top of Zotero:

- **Find research gaps.** It searches your Zotero collection first, then arXiv, Crossref, Semantic Scholar and venue pages, and writes a dated check with a verdict per novelty claim.
- **Find and store papers.** It builds BibTeX entries from fetched metadata (never from memory), logs where each came from, and files each work in Zotero as metadata only. Your PDF manager stores the PDFs as linked files.
- **Keep claims checkable.** Every claim is written as `[Name](url) [@key, location]`, and a stdlib-only checker gates every commit.

## Components

| Component | Type | What it does |
| --- | --- | --- |
| `research-rules` | Skill (auto) | Citation format, legend, source rules, Zotero storage rules |
| `/research-init [title]` | Skill (command) | Scaffolds `research.config.json`, `plan.md`, `decisions.md`, `verification.md`, `bib/`, `checks/`, and the Zotero collection |
| `/find-gap <topic or file>` | Skill (command) | Gap and prior-work check → `checks/YYYY-MM-DD-<topic>.md` (read-only) |
| `/add-papers <ids, DOIs, URLs, query>` | Skill (command) | Metadata → bib entry → log row → Zotero, metadata only |
| `/ingest-check <file>` | Skill (command) | Check → bib, Zotero, `verification.md`, chosen plan edits, `decisions.md` → checker → one commit |
| `/check-citations [--fix]` | Skill (command) | Runs `scripts/check_citations.py` and fixes FAIL lines |
| `zotero` | MCP server | [zotero-mcp-server](https://pypi.org/project/zotero-mcp-server/): local reads through Zotero desktop, writes through the web API |

## Setup on each computer

1. **Zotero desktop**, with a linked-file manager such as Attanger or ZotMoov, set to store PDFs as linked files in a synced folder (e.g. `G:\My Drive\Zotero_Library\<collection>`). In Zotero settings → Advanced, enable *Allow other applications on this computer to communicate with Zotero* so the local API is on.
2. **Zotero MCP server**, on your PATH as `zotero-mcp`:
   ```
   uv tool install "zotero-mcp-server[semantic]"
   ```
   (or `pipx install "zotero-mcp-server[semantic]"`). The `semantic` extra enables `zotero_semantic_search`, which `/find-gap` uses.
3. **Python 3** on PATH, for the citation checker.
4. **Install the plugin** in Claude Code:
   ```
   /plugin marketplace add <github-owner>/zotero-research-plugin
   /plugin install zotero-research@zotero-research-marketplace
   ```
   For a local clone, give the folder path instead of `owner/repo`.
5. **Plugin options.** On enable, Claude Code asks for:
   - `zotero_api_key`: create one at zotero.org/settings/keys with library read/write access. It is marked sensitive, so it goes to the OS credential store, not to a file.
   - `zotero_library_id`: the numeric "userID for use in API calls" on the same page.

   To change them later: `claude plugin configure zotero-research`.
6. If you already have a user-level `zotero` MCP server in `~/.claude.json`, remove it (`claude mcp remove zotero -s user`) so that only one server runs.

## Using it in a project

```
/research-init My Project
/find-gap "our novelty claims"     # writes checks/<date>-<topic>.md
/add-papers 2604.21840 10.1145/...  # bib + log + Zotero
/ingest-check checks/<date>-<topic>.md
/check-citations
```

Project settings live in `research.config.json`:

| Key | Meaning |
| --- | --- |
| `docs` | Files the checker reads |
| `bibs` | BibTeX files |
| `verified_claim_docs` | Files where a ✓ line must cite a key |
| `claim_line_exempt_prefixes` | Line starts exempt from the ✓ rule (legend, table headers) |
| `non_citation_urls` | Venue and CFP links that are not sources |
| `venues` | Venues `/find-gap` scans for accepted papers |
| `zotero.collection`, `zotero.collection_key`, `zotero.pdf_folder` | Where this project's items and PDFs live |

## Rules it enforces

Facts come only from sources opened in the session. Bib entries are built from fetched metadata and logged. Files in `checks/` are never edited after commit. Web sources get a dated PDF snapshot. Zotero gets metadata only: no file uploads, and you run **Find Available PDFs** in Zotero desktop. Full text: `skills/research-rules/`.

## License

MIT
