# Open items

One row per thing the paper still needs: an author record, a new run, a decision. A row gets an id (`OI-1`, `OI-2`, ...) when it is added. The next id is the highest number in this file plus one, closed rows included. An id is never reused or renumbered, and a row is never deleted: it is closed, with the date in the `Closed` column. Keep each cell on one line, with no `|` inside it and no names or emails of people.

States: `open` (not sorted yet), `needs-author` (the authors' records or knowledge), `needs-run` (a new experiment, run or data), `needs-decision` (the authors must choose), `closed`.

In the tex, mark the place with the id: `% TODO method [OI-3]: what is needed`. The citation checker lists these markers and warns when a marker names an id that is not in this table or is closed. The warnings never block a commit.

| ID | Needs | State | Raised in | Closed |
| --- | --- | --- | --- | --- |
