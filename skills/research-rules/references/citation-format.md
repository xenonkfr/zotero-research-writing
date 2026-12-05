# Citation format

## Shape

```
[Name](url) [@key, location] <symbol>
```

Example: `[TraceScope](https://arxiv.org/abs/2604.21840) [@zhang2026tracescope, §5.5] ✓`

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
| Citation with no location | INFO (backlog) |
| Bib entry never cited | INFO |

Lines starting with a prefix in `claim_line_exempt_prefixes` (legend and table header lines) are exempt from the ✓ rule.

## When drafting LaTeX

Each `[@key, location]` becomes `\cite{key}`. The location stays in the verification record, not the paper.
