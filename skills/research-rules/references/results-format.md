# Results file

The `results` key in `research.config.json` names one file. Every number the paper states comes from it (see `paper-writing.md`, "Numbers"). The writing skills read it. No skill writes it: the user fills it from their own experiments.

## Format

Markdown, with one table per experiment. `/research-init --paper` creates `results.md` from a template.

```
## Accuracy on ExampleBench

Source: `data/accuracy.csv`, made by `python analysis/eval.py --split test` on 2026-01-15.

| id | method | dataset | metric | value | unit | n | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| acc_ours_eb | Ours | ExampleBench | accuracy | 81.4 | % | 5 seeds | mean; std 0.6 |
| acc_base_eb | Baseline A | ExampleBench | accuracy | 77.9 | % | 5 seeds | mean; std 0.8 |
```

Rules:

- **One row per number.** A mean and its standard deviation may share a row, with the deviation in `note`.
- **`id`** is a short, stable slug, unique in the file. The outline's "Uses" lines and the `% TODO results` comments refer to rows by `id`. Do not rename an `id` once the outline uses it.
- **`value`** is written exactly as it should appear in the paper. The skills copy it. They do not round it or change its unit.
- **`Source`** line under each heading: the data file and the command or script that produced the table, with the date. The script path should lie under `sources.analysis` (or `sources.code` when the two are not split; `sources.method` is accepted too) and the data file under `sources.data`. With `"numbers": true` the checker looks for each backticked path on a `Source:` line: it must exist and lie under one of those `sources` entries, or it gets a WARN. The line may be bold (`**Source**:`) or a list item (`- Source:`). A wildcard such as `data/run*.csv` needs at least one match, and every match must lie under `sources`. In a command, a word with a `/` after an option (`--model org/name`, `--models org/a org/b`) is read as a path only when it has a file extension that starts with a letter, is in the project, or can only be a path (it starts with `/`, `./` or `../`, or ends in `/`).
- Add columns if an experiment needs them. Keep `id` and `value`.

A CSV file with the same columns also works, if `results` points to it. Use one file. If the numbers are spread over several CSVs, list those under `sources.data` and copy the values the paper states into the results file. What each data column means belongs in the codebook (the `codebook` key), not in the results file; the results format does not change.

## Tagging numbers in the tex

With `"numbers": true`, the checker compares the numbers in the tex files with this file. A number copied from a row carries a tag in a comment, on its line or on a comment line directly above it:

```
Ours reaches 81.4\% accuracy. % [results: acc_ours_eb]
```

The row's `value` must appear among the numbers on the tagged line, compared as text and never rounded (`81.40` does not match `81.4`; `4,096`, `4096` and `4\,096` do). A value with several numbers (`81.4 ± 0.3`, `[0.1, 0.4]`) needs each of them on the line, a repeated one as often as the value repeats it, in any order and with anything between them. Each tag is checked on its own, so two tags on one line can match the same number: with several tags on a line, check by hand which number belongs to which row. A fraction `a/b` in a value also needs `a` then `b` written as a fraction: `21/50`, `\frac{21}{50}`, `21 of 50` or `21 out of the 50`. Tag a number only where the text writes it as the row does: `21` does not match a row that holds `21/50`, and `eight` does not match `8`; both give a WARN. Scientific notation is read in the row and in the tex (`3.2e-5`, `\num{3.2e-5}`, `$3.2\times10^{-5}$`, `\cdot`, an exponent shared by `(a \pm b)`) and matches the same value with the same digits in any of these forms: `3.2e-5` matches `0.32e-4` and `0.000032`, but not `3.2e-4` or `3.20e-5`. A power of ten alone, such as `$10^{-4}$`, is compared when its line is tagged and is not listed as an untagged number. When the checker cannot read a power of ten (a symbol as exponent, or an unusual mark between the number and `\times`) that may belong to the compared value, the tag gets a WARN that it was not compared (a plain value such as `81.4` still matches beside a power in another table cell): check that number by hand, or write it as `3.2\times10^{-5}` or `3.2e-5`. The checker warns with the file, line, row id and both values when it does not, and when a tag names a row that is not here or whose value holds no number. Numbers with no tag are only listed when they match no row: the check cannot prove an untagged number is right. It never fails the check or changes the exit code. A minus or range dash next to a formatting command such as `\textbf` may be read with the wrong sign, so write the sign inside the command (`\textbf{-0.52}`, `\textbf{81.4--82.3}`).

If you would rather generate the numbers than tag them, `\newcommand` macros written by a script, or `pythontex`, keep the paper and the data from drifting apart. The checker does not expand macros and does not treat them as tagged, so such a number is neither checked nor listed.

## What is not in the file

- A number that is not in the file does not go in the paper. The skill leaves `% TODO results [OI-n]: <what is needed>` instead (no id when the register is off; see `open-items-format.md`).
- A method that has no row is not compared against. It can be described, not ranked.
- Planned experiments do not get placeholder rows. Add the row when the number exists.
