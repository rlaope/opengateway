# Responses

`POST https://apis.opengateway.ai/v1/responses`

Accepts the OpenAI Responses request shape and returns a Responses-shaped body. It is not converted into Chat Completions. Confirm the model's `endpoints` array in `GET /v1/models` contains `responses`; only OpenAI, Anthropic, and Google Gemini models support this endpoint.

## Stateless by design

Every call must carry the full conversation. The gateway keeps no response state.

| Field | Behavior |
| --- | --- |
| `store: true` | `400`. The endpoint is stateless; send the full conversation instead. |
| `previous_response_id` | Parsed, then dropped before the provider call. Never rely on it. |
| Response `id` | Set to the request ID, not the provider's response ID. |

## Request

```bash
curl https://apis.opengateway.ai/v1/responses \
  -H "Authorization: Bearer $OPENGATEWAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openai/gpt-5-mini",
    "input": "Say hello in one sentence.",
    "instructions": "Be concise."
  }'
```

`input` is a string or an array of input items:

| Item `type` | Fields |
| --- | --- |
| `message` | `role` (`user`, `system`, `developer`, `assistant`), `content` (string or content parts) |
| `function_call` | `id`, `call_id`, `name`, `arguments` |
| `function_call_output` | `call_id`, `output` |

Because the endpoint is stateless, a multi-turn exchange means resending the prior `message`, `function_call`, and `function_call_output` items on every call.

## Fields

| Field | Type | Notes |
| --- | --- | --- |
| `model` | string | Required. Catalog `creator/model` ID that lists `responses`. |
| `input` | string or array | Required and non-empty. |
| `instructions` | string | System-level instruction. |
| `stream` | boolean | Server-sent events. |
| `temperature`, `top_p` | number | Sampling. |
| `max_output_tokens` | integer | Must be at least `1`. |
| `stop` | string or array | Not forwarded to OpenAI; mapped for the others. |
| `tools` | array | `function` and `web_search` (`web_search_preview` is accepted as an alias). |
| `tool_choice` | string or object | `auto`, `none`, `required`, or a named function. |
| `text.format` | object | `text`, `json_object`, or `json_schema`. Anthropic rejects the two JSON modes. |
| `reasoning` | object | `{"effort": "..."}` and `"summary"`. Levels the model does not support are lowered to the nearest supported level. |
| `truncation` | string | OpenAI only. |

## Web search

`tools: [{"type": "web_search"}]` is supported. Citations and the search call come back in the output items:

- `output[]` keeps the message items and the `web_search_call` items.
- `web_search_call.action.type` is one of `search`, `open_page`, or `find`.
- `annotations` keep the original citation start/end indexes and URLs.

```python
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENGATEWAY_API_KEY"], base_url="https://apis.opengateway.ai/v1")

response = client.responses.create(
    model="openai/gpt-5-mini",
    input="What changed in the latest release notes for this project?",
    tools=[{"type": "web_search"}],
)
print(response.output_text)
```

## Gemini native fields

Gemini responses accept a typed `native_fields` object. It is an allowlist, not a raw pass-through; unknown keys are rejected.

| Field | Effect |
| --- | --- |
| `native_fields.thinking_config.thinking_budget` | Gemini thinking budget. |
| `native_fields.thinking_config.thinking_level` | Gemini thinking level. |
| `native_fields.thinking_config.include_thoughts` | Include thought summaries. |
| `native_fields.safety_settings[]` | `{category, threshold}` list. |
| `native_fields.top_k` | Sampling `top_k`. |
| `native_fields.labels` | String-to-string labels. |

Two rejections apply: `reasoning.effort` together with `native_fields.thinking_config` returns `400`, and `thinking_budget` together with `thinking_level` in the same `thinking_config` returns `400`. For Chat Completions with Gemini, use the top-level `thinking_config` and `safety_settings` fields instead; the Chat adapter rejects non-empty `native_fields`.

## Response

A non-streaming response has `id`, `object: "response"`, `created_at`, `model`, `status`, `output[]`, `output_text`, `usage`, and optionally `debug`.

`output_text` is the concatenated assistant text the provider returns. `output[]` keeps the item structure the provider produced, including message items and `web_search_call` items.

`usage` always includes `input_tokens_details` and `output_tokens_details`, even when a provider does not report them; missing detail values are `0`.

| Usage field | Source |
| --- | --- |
| `input_tokens`, `output_tokens`, `total_tokens` | Provider values, unchanged |
| `input_tokens_details.cached_tokens` | Provider cached-input count, `0` when absent |
| `output_tokens_details.reasoning_tokens` | Provider reasoning/thinking count, `0` when absent |

## Streaming

Set `stream: true` to receive SSE events. The terminal event carries the full response object with `usage`. Request `extra.debug` if you need route details; `debug` is not attached to Responses stream events.

## Validation before the provider call

These fail with `400` without reaching a provider: empty `model`, empty `input`, `max_output_tokens` below `1`, `store: true`, and a model whose provider is not OpenAI, Anthropic, or Google Gemini.

## See also

- [chat-completions.md](chat-completions.md) — the other OpenAI-shaped endpoint.
- [models-and-routing.md](models-and-routing.md) — reading `endpoints` from the catalog.
- [errors.md](errors.md) — status codes and retries.
