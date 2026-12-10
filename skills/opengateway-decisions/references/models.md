# Choosing a decision model

Several models serve `/v1/decisions`, and the set changes. Enumerate it from the catalog rather than from a hardcoded list:

```bash
curl https://apis.opengateway.ai/v1/models \
  | python3 -c "import json,sys; [print(m['id']) for m in json.load(sys.stdin)['data'] if 'decisions' in (m.get('endpoints') or [])]"
```

At the time of writing the catalog returned `sionic-ai/decider-4b`, `sionic-ai/jev-omni`, and `openai/gpt-6-luna`. Treat that as an observation to re-check, not a fixed list.

The two Sionic AI models differ in modality support, judgment strength, and speed:

| | `sionic-ai/decider-4b` | `sionic-ai/jev-omni` |
| --- | --- | --- |
| Input | Text | Text, images, video |
| Audio | No | No |
| Speed | Faster of the two | Slower |
| Text judgment quality | Good for well-scoped questions | Stronger |
| Use for | High-volume text classification, routing, gating | Image and video questions; harder text judgments |

Check `GET /v1/models` for current availability, `modalities`, and `decisions` in `endpoints`; a key restricted to an allowlist may not see both.

## How to choose

1. **Does the request carry media?** If yes, it must be `jev-omni`. `decider-4b` rejects media with `400`.
2. **Is the judgment hard for a small text model?** Nuanced policy questions, long documents with distractors, or a rubric with many close labels are better on `jev-omni`.
3. **Is volume the constraint?** For short text with clear labels, `decider-4b` is the default choice.

Do not treat the two as interchangeable at runtime. Their probability scales differ, so a threshold tuned on one is not valid for the other. Pin one model per pipeline in a single config value, and if you add a fallback, keep separate thresholds per model — or skip fallbacks and surface the error.

## Do not switch silently

A silent model switch changes the numbers your gates read. If a pipeline must survive a model outage, make the fallback explicit and observable: log which model answered, and fail closed on the uncertain band until you have re-probed thresholds for the fallback.

## Multiple questions per request

Both models evaluate up to 64 questions against the same `state` in one request. Batching independent judgments about one item is cheaper in latency than one request per question, and all answers come back keyed by question ID.

Keep questions independent. A question that depends on another question's answer belongs in a second request, after your code has read the first answer.
