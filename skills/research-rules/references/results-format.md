# Results file

The `results` key in `research.config.json` names one file. Every number the paper states comes from it (see `paper-writing.md`, "Numbers"). The writing skills read it. No skill writes it: the user fills it from their own experiments.

## Format

Markdown, with one table per experiment. `/research-init --paper` creates `results.md` from a template.

```
## Accuracy on ExampleBench

Source: `data/accuracy.csv`, made by `python code/eval.py --split test` on 2026-01-15.

| id | method | dataset | metric | value | unit | n | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| acc_ours_eb | Ours | ExampleBench | accuracy | 81.4 | % | 5 seeds | mean; std 0.6 |
| acc_base_eb | Baseline A | ExampleBench | accuracy | 77.9 | % | 5 seeds | mean; std 0.8 |
```

Rules:

- **One row per number.** A mean and its standard deviation may share a row, with the deviation in `note`.
- **`id`** is a short, stable slug, unique in the file. The outline's "Uses" lines and the `% TODO results` comments refer to rows by `id`. Do not rename an `id` once the outline uses it.
- **`value`** is written exactly as it should appear in the paper. The skills copy it. They do not round it or change its unit.
- **`Source`** line under each heading: the data file and the command or script that produced the table, with the date. A path here should lie under `sources.data` or `sources.code`.
- Add columns if an experiment needs them. Keep `id` and `value`.

A CSV file with the same columns also works, if `results` points to it. Use one file. If the numbers are spread over several CSVs, list those under `sources.data` and copy the values the paper states into the results file. What each data column means belongs in the codebook (the `codebook` key), not in the results file; the results format does not change.

## What is not in the file

- A number that is not in the file does not go in the paper. The skill leaves `% TODO results [OI-n]: <what is needed>` instead (no id when the register is off; see `open-items-format.md`).
- A method that has no row is not compared against. It can be described, not ranked.
- Planned experiments do not get placeholder rows. Add the row when the number exists.
