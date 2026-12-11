---
name: opengateway-ultrafast-eco
description: Choose between OpenGateway UltraFast (`-ultrafast`) and Eco (`-eco`) model IDs and size concurrency for them. Use when a workload calls UltraFast or Eco models, when deciding which tier fits an interactive agent versus a batch job or eval, when a client receives `429 concurrency_limit_exceeded` or `529 overloaded`, or when a request may cross 256K input tokens on an UltraFast model.
---

# UltraFast or Eco

UltraFast and Eco are serving tiers of the same model weights. The model ID suffix picks the tier; request shapes, endpoints, and error envelopes do not change.

| | UltraFast | Eco |
| --- | --- | --- |
| ID suffix | `-ultrafast` | `-eco` |
| Tuned for | Single-request latency | Total throughput |
| Price | Higher | Lower |
| Fits | A human or a blocking agent loop is waiting | Nobody is waiting on one response |

Read [references/limits.md](references/limits.md) for the concurrency, overload, and long-context rules and a retry loop.

## Steps

1. **List the tiers that exist today.** `GET https://apis.opengateway.ai/v1/models` (no key). Keep entries whose `id` ends in `-ultrafast` or `-eco` and whose `status` is `active`. An Eco ID pairs with the UltraFast ID that has the same stem (`deepseek/deepseek-v4.1-flash-eco` and `deepseek/deepseek-v4.1-flash-ultrafast`). Not every UltraFast model has an Eco pair; do not build an Eco ID by string replacement without checking the catalog. Done when you have exact IDs for both tiers, or know that only one exists.
2. **Pick the tier by who waits.**
   - UltraFast: chat UIs, coding agents in an interactive session, tool loops where each step blocks the next, anything with a latency target.
   - Eco: batch generation, evals and benchmarks, offline labeling, background or scheduled agents, backfills.
   - Mixed workloads: route by call site, not by app. An interactive agent can send its main loop to UltraFast and its summarization or bulk subtasks to Eco.
3. **Make the tier a config value.** Read the model ID from one setting so switching tiers is a one-line change. Do not hardcode prices or discount percentages; read `pricing` from `/v1/models` when the code needs them, because schedules change.
4. **Cap in-flight requests per model.** UltraFast enforces a per-key, per-model limit on concurrent requests. Put a semaphore or worker pool in front of the client sized at or below that limit. Your limit is not published in the catalog; start low and raise it only while you see no `concurrency_limit_exceeded`.
5. **Retry only the retryable statuses.** `429` with `concurrency_limit_exceeded` and `529` `overloaded` carry `Retry-After`. Sleep for that value, cap the attempts, and do not retry `400`-class errors. Disable the SDK's built-in retries if they ignore `Retry-After`.
6. **Watch the 256K input band.** On the UltraFast models that publish it, a request whose total input is over 256K tokens is billed at twice the input price for the whole request. Trim history or summarize before crossing it when cost matters.

## Done when

- Each call site uses an `active` catalog ID for the tier it needs.
- The tier is a single config value.
- Concurrency is bounded per model, and `429`/`529` retries honor `Retry-After` with a cap.
