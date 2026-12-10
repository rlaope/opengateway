---
name: opengateway-decisions
description: Implement decision models through OpenGateway's Decisions API, which returns probabilities and typed answers instead of generated text. Use when replacing a prompt-and-parse LLM call, a keyword or similarity heuristic, or a human review queue with a decision model — classification, routing, moderation, rubric scoring, extraction gating, or choosing and thresholding models sionic-ai/decider-4b and sionic-ai/jev-omni.
---

# OpenGateway Decisions

A decision model reads application state and answers typed questions with probabilities. It does not write prose. The model judges; your code computes and decides.

`POST https://apis.opengateway.ai/v1/decisions`, authenticated with `Authorization: Bearer $OPENGATEWAY_API_KEY`. No streaming.

Read [references/decisions-api.md](references/decisions-api.md) for the request and response fields, [references/question-design.md](references/question-design.md) for shaping questions and state, and [references/models.md](references/models.md) when choosing a decision model.

## When to use it

| Use Decisions | Keep using chat |
| --- | --- |
| The answer is one of a set you defined | The answer must be free text |
| A probability lets code act, defer, or escalate | You need an explanation in words |
| You are replacing a keyword, regex, or similarity heuristic | You are replacing a conversation |
| You want a score on an ordered scale | Output is long-form or multi-turn |

Arithmetic, counting, date ordering, lookups, and threshold comparisons stay in code. If a value is already in a field your code can read, do not ask the model for it.

## Primitives

| Need | `type` | Answer fields |
| --- | --- | --- |
| Pick one option from a defined set | `choice` | `choice`, `probabilities`, `confidence` |
| Whether a condition holds | `noul` | `noul` (probability of yes, 0–1) |
| Degree along ordered levels | `score` | `score` (probability-weighted level), `legend`, `probabilities`, `confidence` |

`noul` has no separate `confidence`: the probability is the answer. `score` returns an expected value, so `1.19` means "between level 1 and level 2", not "level 1".

## Steps

1. **Split judgment from computation.** A step fits a decision model when its answer is bounded, needs judgment, and a probability lets your code branch. Everything deterministic — arithmetic, parsing an ID format, comparing a stored threshold — stays in code.
2. **Pick the primitive per judgment.** Mutually exclusive alternatives are one `choice`. An independently testable condition is one `noul` per label, including labels that can co-occur. Ordered levels (low to critical, 1 to 5) are one `score` whose criteria restate the levels in order.
3. **Send only what the questions read.** Put each piece of evidence in a named field of `state`, and drop flags, counts, and other values only code uses. Unrelated material reduces accuracy.
4. **Write `instructions` as a property of the thing judged.** "Is this review promotional" works; "Does the text mention promotion" invites keyword matching. Point at state fields with backticked paths such as `` `ticket.body` ``. Give every `choice` at least two options, and add a `none` option when no option may fit.
5. **Pick a model and pin it in one config value.** List the models whose catalog `endpoints` contains `decisions`, then choose. Among the Sionic AI models, `sionic-ai/decider-4b` is text-only and the fastest for text judgments, and `sionic-ai/jev-omni` is stronger and takes text, images, and video, so it is the model for image questions. Do not switch models silently mid-pipeline; a different model means different probabilities and different thresholds.
6. **Gate in code with named constants.** Before probing, a `noul` gate is `>= 0.5`, and a `choice` is its `choice` field. A `choice` paired with a presence `noul` is only read in that `noul`'s yes branch; the no branch takes the no-match outcome.
7. **Probe before trusting.** Run the real questions on clear cases, an ambiguous case, a no-match case, an off-topic input, and a negated statement. Set thresholds from those observed numbers, not from defaults. Repeat when the model or the question text changes.

## Request

```bash
curl https://apis.opengateway.ai/v1/decisions \
  -H "Authorization: Bearer $OPENGATEWAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "sionic-ai/decider-4b",
    "state": {"ticket": "I was charged twice for my subscription this month. Please refund the duplicate payment."},
    "questions": {
      "is_refund": {"type": "noul", "instructions": "Is the customer asking for a refund?"},
      "category": {
        "type": "choice",
        "instructions": "Which team should handle `ticket`?",
        "criteria": {
          "payments": "Payments, charges, and subscription issues",
          "technical": "Product problems and technical support",
          "sales": "Purchasing and sales inquiries"
        }
      },
      "urgency": {
        "type": "score",
        "instructions": "How urgent is `ticket`?",
        "criteria": ["Not urgent", "Somewhat urgent", "Very urgent"]
      }
    }
  }'
```

`model`, `state`, and `questions` are required. `state` is a string, object, or array; an object with named fields is preferred. `questions` is a map from your own IDs to question objects, 1 to 64 per request.

## Response

```json
{
  "model": "sionic-ai/decider-4b",
  "answers": {
    "is_refund": {"type": "noul", "noul": 0.98},
    "category": {"type": "choice", "choice": "payments", "probabilities": {"payments": 0.99, "technical": 0.01, "sales": 0.001}, "confidence": 0.99},
    "urgency": {"type": "score", "score": 1.19, "legend": {"0": "Not urgent", "1": "Somewhat urgent", "2": "Very urgent"}, "probabilities": {"0": 0.15, "1": 0.51, "2": 0.34}, "confidence": 0.26}
  },
  "usage": {"input_tokens": 152, "output_tokens": 0, "total_tokens": 152}
}
```

Each `answers` key matches a question ID and its shape matches the question `type`. `usage.output_tokens` is always `0` for this endpoint.

## Images and video

Use `sionic-ai/jev-omni` for media. Pass `images` as an array of base64 strings or data URLs, up to 8 images per request, 20 MiB per item and 32 MiB total.

```python
import base64, os
from pathlib import Path

import requests

image = base64.b64encode(Path("receipt.jpg").read_bytes()).decode("ascii")
payload = {
    "model": "sionic-ai/jev-omni",
    "state": {"document": "receipt"},
    "questions": {"has_total": {"type": "noul", "instructions": "Does the image show a total amount?"}},
    "images": [image],
}

response = requests.post(
    "https://apis.opengateway.ai/v1/decisions",
    headers={"Authorization": f"Bearer {os.environ['OPENGATEWAY_API_KEY']}"},
    json=payload,
    timeout=30,
)
response.raise_for_status()
print(response.json()["answers"]["has_total"]["noul"])
```

`sionic-ai/decider-4b` is text-only. Sending media to it returns `400`; pick the model by whether the request has media, and do not rely on a silent fallback between the two.

## Fallbacks

`extra.fallbacks` works here like elsewhere, and each fallback must be a Decisions-capable model that accepts the request's modalities:

```json
{"extra": {"fallbacks": ["sionic-ai/jev-omni"]}}
```

A fallback with a different probability scale invalidates thresholds set for the primary model. Either use one model per pipeline or keep separate thresholds per model.

## Errors

| Status | Cause |
| --- | --- |
| `400` | Invalid question or fields, for example a `choice` with fewer than two options, or media sent to `decider-4b` |
| `401` | Missing or invalid key |

The envelope is the OpenAI style: `{"error": {"message", "type", "param", "code"}}`.

## See also

- [opengateway-api](../opengateway-api/SKILL.md) — the rest of the data plane.
- [references/question-design.md](references/question-design.md) — wording, criteria, and state layout.
- [references/models.md](references/models.md) — choosing a decision model.
