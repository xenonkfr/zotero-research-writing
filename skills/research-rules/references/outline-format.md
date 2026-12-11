<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). Modified 2026 from paper-orchestra methods/prompts/outline_agent.py. -->

# Outline format

`/outline` writes this section into the plan doc (the file named by `plan` in `research.config.json`). `/figure` and `/draft-section` read it. Use the heading `## Paper outline` exactly, so the skills can find it.

## Layout

```
## Paper outline

### Section plan
### Plotting plan
### Citation needs
```

## Section plan

One entry per paper section, in paper order. Each entry has:

- **Goal**: what the section must make the reader believe, in one sentence.
- **Points**: the claims or steps to make, as short bullets. Each point that rests on a source carries a `[@key, location]` citation, as in the plan.
- **Uses**: the results, figures (by figure_id) and tables the section relies on. Name the row `id` in the results file. If a result does not exist yet, write "pending".

Keep related-work points in two tiers: broad context for the introduction, and close comparisons for Related Work.

## Plotting plan

A Markdown table, one row per figure:

| figure_id | title | plot_type | data_source | objective | aspect_ratio |
| --- | --- | --- | --- | --- | --- |
| fig_overview | System overview | diagram | n/a: the three pipeline stages and their data flow | Show how data moves from collection to evaluation | 16:9 |
| fig_accuracy | Accuracy by method | plot | results/accuracy.csv | Grouped bar chart of accuracy per method and dataset | 4:3 |

Rules:

- `figure_id` is a stable slug that starts with `fig_`, uses lowercase letters, digits and underscores, and never changes once `/figure` has used it. It names the files in `figures/` and the LaTeX label `fig:<figure_id>`.
- `plot_type` is `plot` (data drawn from a file) or `diagram` (boxes and arrows, no data).
- `data_source` is a path in the repo: the results file, or a file under a `sources.data` path such as a CSV. For a diagram write `n/a` and say what is drawn.
- `objective` says what the figure must show. For a plot, name the chart type.
- `aspect_ratio` is width:height, e.g. 16:9, 4:3, 1:1. It sets the figure size.

The plotting plan says what to draw; what was drawn (script, data files, results rows) is in `figures/manifest.md`.

## Citation needs

A list of works to cite, one per line, as `Author (Exact Title)`. Add every dataset, baseline, metric, method and foundational model the paper names, including well-known ones. Each item points to one unambiguous paper.

- Use `paper introducing '<Name>'` only when the author is not known. Never guess an author or a title.
- End each line with `in bib: <key>` or `missing`. Mark `missing` only after searching the bib files and the Zotero collection.

Example:

- Vaswani (Attention Is All You Need), in bib: vaswani2017attention
- paper introducing 'ExampleBench', missing

Works dated after `paper.cutoff_date` are concurrent work. List them under a line "Concurrent work" and never as baselines to beat.

## Changing the outline

Any change to this section needs a row in `decisions.md` in the same commit (research rule 1). `/figure` and `/draft-section` do not change the outline. They tell the user what to change.
