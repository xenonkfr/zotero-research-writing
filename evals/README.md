# Eval suite

Three smoke cases that check the model-invocable skills start on the requests they are meant for. The Zotero MCP server is mocked (`mocks/zotero/`), so no Zotero and no API key are needed. `mocks/zotero/_tools.json` holds the tool schemas as [zotero-mcp-server](https://github.com/54yyyu/zotero-mcp) 0.17.5 lists them (MIT; see `NOTICE`).

Run from the plugin root:

```
claude plugin eval . --scaffold
claude plugin eval . --scaffold --case add-papers-fires --ablation none   # one case, quick
```

`--scaffold` lets `research-rules-loads/fixture.sh` create its small project. Each run starts a real Claude session on your account, so it uses tokens. Results are written to `evals/results/`, which is ignored by git.

The six writing commands and `/ingest-check` are user-only, so the model cannot start them and they have no trigger case.
