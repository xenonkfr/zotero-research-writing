<!-- Copyright 2026 Google LLC. Licensed under the Apache License, Version 2.0 (see LICENSE-APACHE). -->
<!-- Modified 2026 from paper-orchestra autoraters/agent_review.py and methods/prompts/content_refinement_agent.py. -->

# Review rubric and worklog format

Shared by `/mock-review` and `/revise`. The rubric is adapted from the autorater in Google's PaperOrchestra, which in turn adapts the role descriptions of the AgentReview project (both Apache-2.0; see `NOTICE` at the plugin root). The worklog structure is adapted from PaperOrchestra's content refinement agent.

## Contents

- Reviewer stance
- Review file format
- Overall score anchors (1 to 10)
- Optional decision line
- Worklog format

## Reviewer stance

Act as a knowledgeable, responsible and benign reviewer. Know the field. Read the whole paper. Check each claim against the results file. Give detailed, constructive feedback that helps the authors, and be critical of real technical flaws. Be specific to this paper. Skip generic comments.

Also check, in every review:

- numbers that do not match the results file
- claims stronger than the evidence (over-claiming)
- missing or thin limitations
- claims with no citation, and citations that do not support the claim
- post-cutoff papers presented as baselines instead of concurrent work
- identifying details, if `paper.anonymous` is true

Where the method is written (an empty plan section 5, a method kept in separate files) is a header fact, not a weakness of the paper. A method file that could not be read goes in the header too.

## Review file format

Write Markdown with these sections in this order.

```
# Mock review

- Date: YYYY-MM-DD
- Files reviewed: main.tex, ...
- PDF read: yes | no
- Method sources: <files read, or "none">; plan section 5: empty | has text | not found | no plan; not read: <file (reason), ...> | none
- Venue: <paper.venue, or "not set">

## Summary
What the paper does and claims, in 3-6 sentences.

## Strengths
- ...

## Weaknesses
W1. ...
W2. ...

## Questions
Q1. ...
Q2. ...

## Limitations
Limits the paper states, limits it should state, and possible negative impact.

## Ethical concerns
Yes or no. If yes, say what.

## Scores
- Soundness: N/4 (poor, fair, good, excellent)
- Presentation: N/4 (poor, fair, good, excellent)
- Contribution: N/4 (poor, fair, good, excellent)
- Overall: N/10
- Confidence: N/5 (low, medium, high, very high, absolute)
```

Number weaknesses W1, W2, ... and questions Q1, Q2, ... so that `/revise` can refer to them. Each weakness names the section or line it concerns. Put the most serious first.

## Overall score anchors (1 to 10)

The scale runs from "very strong reject" (1) to "award quality" (10). The source defines labels for only some values. Use these as given. For 2, 4, 7 and 9, pick the value between the two nearest anchors.

- 10: "This study is among the top 2% of all papers. It is one of the most thorough I have seen. It changed my thinking on this topic. I would fight for it to be accepted"
- 8: "This study is among the top 10% of all papers. It provides sufficient support for all of its claims/arguments. Some extra experiments are needed, but not essential. The method is highly original and generalizable to various fields. It deepens the understanding of some phenomenons or lowers the barriers to an existing research direction"
- 6: "This study provides sufficient support for its major claims/arguments, some minor points may need extra support or details. The method is moderately original and generalizable to various relevant fields. The work it describes is not particularly interesting and/or novel, so it will not be a big loss if people don't see it in this conference"
- 5: "Some of the main claims/arguments are not sufficiently supported, there are major technical/methodological problems. The proposed method is somewhat original and generalizable to various relevant fields. I am leaning towards rejection, but I can be persuaded if my co-reviewers think otherwise"
- 3: "This paper makes marginal contributions"
- 1: "This study is not yet sufficiently thorough to warrant publication or is not relevant to the conference"

## Optional decision line

The source also asks for an Accept or Reject decision. Leave it out by default. If the user asks for one, add `Mock decision: Accept | Reject (mock signal only, not a prediction)` under Scores.

## Worklog format (`worklog.md`, written by `/revise`)

Append one dated section per revision round. Never rewrite earlier sections.

```
## YYYY-MM-DD revision round N (review: reviews/YYYY-MM-DD.md)

addressed_weaknesses:
- W1: what changed, in one line
integrated_answers:
- Q2: where the answer went into the paper (section, file:line)
actions_taken:
- main.tex:120 replaced the claim "..." with a scoped claim
- main.tex:301 added a limitation sentence on dataset size
not_addressed:
- W4: asks for an ablation that was not run. OI-3 (needs-run), new. Not added to the paper.
- W6: asks again for the broker's name and version. OI-1 (needs-author), repeat. Not added to the paper.
```

Rules:

- Every W and Q in the review appears once, under one of the four lists.
- `actions_taken` lists concrete edits with file and line.
- `not_addressed` holds anything that needs an experiment, data or source the project does not have. Give the reason, and name the item's id from the open-items register for each (see `open-items-format.md`). Never drop a request silently, and never invent a result to cover it.
- Answers go into the paper text. Do not write a separate response letter.
- Keep the strengths the review praised.
