# Decisions API reference

`POST https://apis.opengateway.ai/v1/decisions` with `Authorization: Bearer $OPENGATEWAY_API_KEY` and `Content-Type: application/json`. It returns typed answers for named questions, never generated text, and never streams.

## Request

```json
{
  "model": "sionic-ai/decider-4b",
  "state": {
    "customer_tier": "enterprise",
    "ticket": "My checkout page shows a blank screen after I click Pay. I have tried two browsers."
  },
  "questions": {
    "is_bug": {
      "type": "noul",
      "instructions": "Is the customer reporting a software defect?",
      "criteria": {
        "true": "The customer describes broken or unexpected product behavior.",
        "false": "The customer is asking a question or requesting a feature."
      }
    },
    "team": {
      "type": "choice",
      "instructions": "Which team should own `ticket`?",
      "criteria": {
        "payments": "Checkout, charges, or payment processing issues.",
        "frontend": "Rendering, layout, or browser compatibility issues.",
        "account": "Login, permissions, or profile issues.",
        "none": "None of the teams above."
      }
    },
    "urgency": {
      "type": "score",
      "instructions": "How urgent is `ticket`?",
      "criteria": ["Can wait for the next release", "Should be fixed this week", "Blocking revenue right now"]
    }
  }
}
```

### Top-level fields

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `model` | string | Yes | A model ID that supports the `decisions` endpoint. `sionic-ai/decider-4b` or `sionic-ai/jev-omni`. |
| `state` | string, object, array | Yes | Not `null`. Object fields let questions point at specific evidence. |
| `questions` | object | Yes | Map from question ID to question object. 1 to 64 entries. |
| `images` | string[] | No | Base64 or data-URL images. `jev-omni` only. Up to 8 items, 20 MiB each, 32 MiB total. |
| `extra.fallbacks` | string[] | No | Ordered fallback model IDs that support `decisions`. |
| `extra.debug` | string[] | No | `normalizations`, `deprecations`, `routing`. |

### Question object

| Field | Type | Notes |
| --- | --- | --- |
| `type` | `noul` \| `choice` \| `score` | Required. |
| `instructions` | string, object, or array | What to judge. Required for every type in practice; for `noul` you may instead rely on criteria. |
| `criteria` | varies | `choice`: map of option to description, at least two options. `noul`: optional map with exactly `true` and `false`. `score`: ordered array, lowest level first, at least two levels. |

Field references in `instructions` use backticked paths into `state`, such as `` `ticket` `` or `` `support.tickets[0].message` ``.

## Response

```json
{
  "model": "sionic-ai/decider-4b",
  "answers": {
    "is_bug": {"type": "noul", "noul": 0.96},
    "team": {
      "type": "choice",
      "choice": "payments",
      "probabilities": {"payments": 0.78, "frontend": 0.22, "account": 0, "none": 0},
      "confidence": 0.67
    },
    "urgency": {
      "type": "score",
      "score": 1.99,
      "legend": {"0": "Can wait for the next release", "1": "Should be fixed this week", "2": "Blocking revenue right now"},
      "probabilities": {"0": 0, "1": 0, "2": 1},
      "confidence": 0.99
    }
  },
  "usage": {"input_tokens": 214, "output_tokens": 0, "total_tokens": 214}
}
```

| Answer type | Fields | Meaning |
| --- | --- | --- |
| `noul` | `noul` | Probability of yes, 0 to 1. No separate confidence. |
| `choice` | `choice`, `probabilities`, `confidence` | `choice` is the argmax option; `probabilities` covers every defined option. |
| `score` | `score`, `legend`, `probabilities`, `confidence` | `score` is the probability-weighted level and may be fractional; `legend` maps level index strings to criteria text. |

`usage.output_tokens` is always `0`. The response carries no price field; check the model page for the current price.

## Gating in code

Read answers through named constants and compare in the direction the question was asked:

```python
REFUND_GATE = 0.7        # observed, not a default
TEAM_FALLBACK = "support"

refund = resp["answers"]["is_refund"]["noul"]
if refund >= REFUND_GATE:
    team = resp["answers"]["team"]["choice"]
elif refund <= 0.3:
    team = TEAM_FALLBACK
else:
    team = TEAM_FALLBACK   # uncertain band; route to a human queue if you have one
```

A `choice` that is only meaningful when a presence `noul` is yes must be read in that `noul`'s yes branch. The no branch takes the no-match outcome; the uncertain band, when you define one, takes a named fallback. Name all three actions in the code.

## Errors

| Status | Cause | Example |
| --- | --- | --- |
| `400` | Invalid question or request fields | `{"error":{"message":"choice criteria must define at least 2 options","type":"invalid_request_error","param":"questions[q].hasAtLeastTwoOptions"}}` |
| `400` | Media sent to a model that does not accept it | `Model 'sionic-ai/decider-4b' does not accept images, audio or videos on /v1/decisions.` |
| `401` | Missing or invalid key | `{"error":{"message":"Invalid or missing API key.","type":"invalid_request_error","code":"invalid_api_key"}}` |

`param` and `code` appear only when they apply. There is no retryable class in normal use except a transient `500` or `503`; honor `Retry-After` when present.
