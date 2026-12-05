# Building bib entries from fetched metadata

Never type a field from memory. Fetch, then copy.

## Sources, in order of preference

| Work | Fetch | Notes |
| --- | --- | --- |
| Has a DOI | `https://api.crossref.org/works/<doi>` (JSON) or `https://doi.org/<doi>` with header `Accept: application/x-bibtex` | Use Crossref title, authors, venue, year, pages |
| arXiv preprint | `https://export.arxiv.org/api/query?id_list=<id>` or `https://arxiv.org/bibtex/<id>` | Wait ≥3 s between calls; back off on HTTP 429. Then search Crossref by title for a published version and prefer it, keeping `eprint` |
| USENIX paper | The BibTeX link on the paper's usenix.org presentation page | Official entry |
| Web page, blog, docs | The page itself: title, author or organization, date shown on the page | Add `howpublished = {\url{...}}`, `urldate`, and `note` with the snapshot date |

## Entry conventions

- Key: `<firstauthorlastname><year><shortword>`, lowercase, e.g. `smith2020examplesys`. Check that the key is unused in every configured bib file.
- Papers and preprints go in the papers bib; everything else in the web bib (see `bibs` in `research.config.json`).
- arXiv entries carry `eprint = {<id>}` (no version) and `archivePrefix = {arXiv}`. The checker matches arXiv links against `eprint`.
- Keep braces balanced; the checker fails otherwise.

## Log row

Add one row per entry to `bib/bib_verification_log.md` in the right table:

```
| <key> | <source, e.g. "Crossref DOI + arXiv author match" or "arXiv API" or "usenix.org official BibTeX" or "page opened YYYY-MM-DD"> | <identifier: DOI, arXiv id, or URL> |
```

If two sources disagree (e.g. author count on arXiv vs. Crossref), say which one you used, and why, in the log row.
