---
name: figure
description: Make one figure from the outline's plotting plan as code in the repo plus rendered output, then check it against the data.
argument-hint: "[figure_id, e.g. fig_accuracy]"
disable-model-invocation: true
license: Apache-2.0
allowed-tools:
  - Read
  - Edit
  - Grep
  - Glob
  - 'Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - 'Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - 'PowerShell(python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" *)'
  - Bash(python figures/*)
  - PowerShell(python figures/*)
  - Bash(dot *)
  - Bash(git diff *)
---
<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). Modified 2026 from paper-orchestra methods/prompts/outline_agent.py, methods/agents/plotting_agent.py. -->

# Make a figure

Build the figure named in `$ARGUMENTS`. Follow the `research-rules` skill and `${CLAUDE_PLUGIN_ROOT}/skills/research-rules/references/paper-writing.md`. Never use image-generation models. Never invent, round off or smooth data.

## 1. Read the plan

1. Read `research.config.json` and the `### Plotting plan` table under `## Paper outline` in the plan doc. Find the row for the figure_id. If there is none, tell the user to add it with `/outline` and stop.
2. For a `plot`, check that `data_source` exists, and that it is the `results` file or lies under a path in `sources.data`. If it does not exist, stop and tell the user. If it is somewhere else, ask the user to add its folder to `sources.data` first. Do not make up values.
3. For a plot, check matplotlib: `python -c "import matplotlib"`. If it fails, tell the user to run `pip install matplotlib` and stop. Check `pandas` only if the script needs it.
4. Read the data. Note the columns, units and row count. If `codebook` is set, take each plotted column's meaning and unit from it. For a column it leaves undefined, ask the user before writing an axis label.

## 2. Write the code

Save the code in the repo, so the figure can be rebuilt. Before writing `figures/<figure_id>.*`, if the file exists, ask before overwriting it.

- **Plot**: `figures/<figure_id>.py`. It reads `data_source`, writes `figures/<figure_id>.pdf` and `figures/<figure_id>.png`. Use the plan's aspect ratio for the figure size. Use a colour-blind-safe palette, and fonts that stay readable at column width.
- **Diagram**: `figures/<figure_id>.tex` (TikZ, standalone class), compiled with `pdflatex -interaction=nonstopmode -output-directory figures figures/<figure_id>.tex` if pdflatex exists, so the output lands in `figures/` (never use `-shell-escape`), or `figures/<figure_id>.dot` rendered with `dot` if installed. If neither tool exists, save the source and tell the user what to install.
- Label axes with names and units from the data. Add a legend when there is more than one series.
- Put no caption text inside the image.

Run the script from the project root. Convert the PDF to a PNG preview if the tool did not write one.

## 3. Check the figure (up to 3 rounds)

1. Open the PNG with the Read tool.
2. Check it against the data and the plan row:
   - Every plotted value matches `data_source`. Spot-check by printing the values the script plotted.
   - Axis labels, units and legend are right and nothing overlaps.
   - The aspect ratio matches the plan.
   - It is readable at column width and the colours are distinguishable.
   - For a diagram, every box and arrow matches the plan's objective.
3. If anything fails, fix the code, re-render and check again. Stop after 3 rounds. If problems remain, list them for the user.
4. Record the result in a comment at the top of the code file: date, rounds used, open problems, and the results row ids the script reads (if any).

## 4. Record it

Record what made the figure in the figures manifest, so the checker can warn when the figure goes stale.

1. Read `figures_manifest` from `research.config.json` (default `figures/manifest.md`). If it is `""` or `false`, skip this section.
2. Only if a figure was rendered in section 2. Never record a figure whose render failed.
3. If the manifest does not exist, create it from `${CLAUDE_PLUGIN_ROOT}/templates/figures-manifest.md`, only at a path inside the project root.
4. If a row for this figure_id exists, show it and ask before replacing it. Do not change any other row.
5. Write the row with Edit. `output`: the rendered files the tex will include (for a TikZ or dot diagram, the compiled `.pdf` or image in `figures/`, not its source; the tex includes it with `\includegraphics`). `script`: the code file written in section 2. `inputs`: `data_source` when it names a file and is not the results file, else `-` (a diagram's `n/a: ...` is not a file). `rows`: the results row ids the script reads when `data_source` is the results file, else `-`. `stamp`: empty.
6. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py" --json` from the project root, take this entry's `current` from `figures.entries`, and write it into the stamp cell with Edit. Run the checker again: the entry's state must be `current`. Copy only the stamp the checker printed.

## 5. Insert it

1. Offer to insert a figure environment before the Conclusion in the tex file, with `\label{fig:<figure_id>}` and a caption that describes only what the figure shows. Use `figure*` only with a matching `\end{figure*}`.
2. If the user agrees, use Edit for that insert only, and add a sentence that refers to `Fig.~\ref{fig:<figure_id>}` in the text, near its first use.
3. Show `git diff`.

## 6. Report

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_citations.py"` from the project root and report any FAIL.
2. List the files created, the manifest row written or left alone, the rounds used and any open problem.

Do not commit unless the user asks.
