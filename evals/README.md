# Eval suite

Three smoke cases check that the model-invocable skills start on the requests they are meant for. A fourth, `audit-citations-runs`, runs `/audit-citations` on a synthetic paper with source texts from a folder (`--text-dir`), and checks that the report is written and that no Zotero tool is called. The Zotero MCP server is mocked (`mocks/zotero/`), so no Zotero and no API key are needed. `mocks/zotero/_tools.json` holds the tool schemas as [zotero-mcp-server](https://github.com/54yyyu/zotero-mcp) 0.17.5 lists them (MIT; see `NOTICE`).

Run from the plugin root:

```
claude plugin eval . --scaffold
claude plugin eval . --scaffold --case add-papers-fires --ablation none   # one case, quick
```

`--scaffold` lets `research-rules-loads/fixture.sh` create its small project. Each run starts a real Claude session on your account, so it uses tokens. Results are written to `evals/results/`, which is ignored by git.

The six writing commands, `/audit-citations` and `/ingest-check` are user-only, so the model cannot start them and they have no trigger case. That case needs Bash and Write, which only `--allow-tools` can grant, so it fails in a plain run of the whole suite. The eval runner grants a shell only inside its sandbox, so the case runs on Linux or macOS with the sandbox installed (on Ubuntu: `bubblewrap` and `socat`), not on Windows. Run it on its own with a cost ceiling:

```
claude plugin eval . --scaffold --case audit-citations-runs --ablation none --allow-tools "Bash(python *)" Write --max-cost-usd 1
```
