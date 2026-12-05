# Citation format

## Shape

```
[Name](url) [@key, location] <symbol>
```

Example: `[ExampleSys](https://arxiv.org/abs/0000.00000) [@smith2020examplesys, §5.5] ✓`

- `Name`: short work name readers recognize (tool, system or first-author name).
- `url`: canonical link. For arXiv use `https://arxiv.org/abs/<id>` with no version suffix. The checker fails if the arXiv id differs from the entry's `eprint` field.
- `@key`: a key that exists in one of the configured bib files.
- `location`: where the claim can be checked. One of: `§<n>`, `Table <n>`, `Fig. <n>`, `p. <n>`, `App. <x>`, `abstract`, or for web pages a section heading in quotes.
- `symbol`: one legend symbol (✓ ✎ ⚠ ? ◇) for the claim's status.

## Several sources and locations

- Several sources: semicolons. `[@a, §2; @b, Table 1]`
- Several locations in one source: commas. `[@a, abstract, Table 9]`

## Rules the checker enforces

| Check | Result |
| --- | --- |
| `[@key]` not in any bib file | FAIL |
| Link with no `[@key]` right after it (unless the URL is in `non_citation_urls`) | FAIL |
| arXiv link whose id differs from the key's `eprint` | FAIL |
| Other link differing from the key's `url`/`howpublished` | WARN |
| Line with ✓ in a `verified_claim_docs` file and no `[@key]` or `verification.md` pointer | FAIL |
| Duplicate bib key, unbalanced braces | FAIL |
| Citation with no location | INFO (backlog), FAIL with `strict: true` |
| `\cite` key in a `tex` file not in any bib file | FAIL |
| `% TODO cite: ...` comment in a `tex` file | FAIL |
| Configured `tex` file missing | FAIL |
| `\input` or `\include` target not found | WARN |
| `\nocite{*}` | Counts as citing every entry |
| Commented-out `\cite` | Ignored |
| Bib entry never cited | INFO |

Lines starting with a prefix in `claim_line_exempt_prefixes` (legend and table header lines) are exempt from the ✓ rule.

## LaTeX

This section applies to the files listed in `tex` in `research.config.json`. Each `\cite` needs a location, written in one of these ways.

A comment directly above the `\cite` (a block of comment lines is fine):

```
% [@smith2020examplesys, Sec. 5.5]
Prior work measures this effect~\cite{smith2020examplesys}.
```

A comment on the same line:

```
Prior work measures this effect~\cite{smith2020examplesys}. % [@smith2020examplesys, Sec. 5.5]
```

The optional argument of `\cite` (standard LaTeX; with natbib, the second of two optional arguments), for one key only. The text in `[...]` is the location:

```
\cite[Sec. 3]{smith2020examplesys}
```

Several keys: one comment that gives a location for every key.

```
% [@a, Sec. 2; @b, Table 1]
Both report this~\cite{a,b}.
```

A source that is not in the bib yet:

```
% TODO cite: Smith (Exact Title of the Paper)
```

- The checker reads `\cite`, `\citep`, `\citet`, `\citeauthor` and `\nocite`, follows `\input` and `\include`, and handles a command that wraps over several lines.
- A cite counts as located only if every key in it has a location.
- A `TODO cite` marker is a FAIL until you replace it with a `\cite` and its location comment.
- `\nocite{*}` counts as citing every bib entry.
- A cite inside a comment (after an unescaped `%`) is ignored.
- Keys cited in the tex files count as cited, so they do not show as uncited.
