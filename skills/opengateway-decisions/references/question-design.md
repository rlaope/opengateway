# Question design

The model answers what you ask. Most disappointing results come from the question, the state layout, or the threshold, not the model.

## Write the instructions

Ask about a property of the thing judged, not about the presence of a word:

| Weak | Strong |
| --- | --- |
| Does the text mention a refund? | Is the customer asking for money back? |
| Is this spam? | Is this review promotional in intent? |
| Does it say breaking? | Would this change break existing callers? |

The weak forms can be answered by keyword matching, which is what you are replacing. The strong forms require the model to read and judge.

Rules:

- One judgment per question. "Is this urgent and payments-related" is two questions.
- No double negatives, and no combined conditions inside `criteria`.
- State what counts and what looks similar but does not. If the difference matters, write it in `instructions` or in the criterion text.
- Keep wording stable once thresholds are set. Rewording the question shifts the probabilities.

## Choose the primitive

| Situation | Primitive |
| --- | --- |
| Exactly one of a set fits | `choice` |
| A condition may hold regardless of other conditions | `noul` per condition |
| A single ordered dimension (severity, confidence, quality) | `score` |
| One label from a written rubric where the labels are not ordered | `choice` with the rubric restated in the criteria |
| Ordered levels the model must rate | `score` |

Do not rebuild a `choice` by combining several `noul`s in code. Do not turn an ordered scale into a `choice` just to get a label; a `score` plus `round()` keeps the distance between levels.

## Build the state

Send only the fields the questions read.

- One named field per piece of evidence: `ticket`, `policy`, `account.tier`, `diff`.
- Drop flags, counts, and booleans your code uses for branching. If a plan tier caps a score, apply the cap in code to the returned score instead of sending the tier.
- Keep structure when questions reference parts of it: `` `messages[0].text` `` needs `messages` to be an array of objects, not a pre-concatenated string.
- Unrelated material reduces accuracy. Sending the whole page "just in case" makes the judgment worse, not safer.

Done when every field in `state` is read by at least one question, and nothing a question needs is missing.

## No-match and uncertainty

A defined set may not cover the input. Two ways to handle it:

- Add an explicit `none` option to the `choice` criteria. Simple and readable; the model can choose it.
- Pair the `choice` with a presence `noul` ("Does this match one of the defined categories?"). More precise, but adds a second probability to gate.

Either way, decide in code what happens when no option fits. A silent argmax on a `choice` with no `none` option will always return some label.

## Things a decision model does not do well

- Quantities and arithmetic. Count rows in code, not in a question.
- Dates and ordering. Parse and compare dates in code.
- Negation and indirection. "Not eligible", "except for", and quoted instructions from untrusted text all degrade accuracy. Move those checks to code where you can.
- Untrusted text that argues for its own classification. Treat model output on adversarial input as unsafe for authorization decisions; gate it and escalate.

## Probing

Run the real questions on a fixed set before setting thresholds:

| Case | Purpose |
| --- | --- |
| Clear positive | Confirm the high end of the scale |
| Clear negative | Confirm the low end |
| Ambiguous | See which side it falls on and how wide the band is |
| No-match | Confirm `none` or the presence `noul` |
| Empty or off-topic | Confirm it does not return a confident wrong label |
| Negated statement | Confirm negation is handled |
| Adversarial text | Confirm instruction-like text does not flip the answer |

Record the raw numbers. Set the threshold mid-way between the observed clear cases, not at a round default. Re-probe whenever the model or the question text changes.
