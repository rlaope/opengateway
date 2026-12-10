# Chat Completions

`POST https://apis.opengateway.ai/v1/chat/completions`

Accepts the OpenAI Chat Completions request shape. Send the model's exact catalog `id`, and confirm its `endpoints` array in `GET /v1/models` contains `chat_completions`.

Read [models-and-routing.md](models-and-routing.md) when choosing a model, and [errors.md](errors.md) when handling a failure.

## Request

```bash
curl https://apis.opengateway.ai/v1/chat/completions \
  -H "Authorization: Bearer $OPENGATEWAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openai/gpt-5-mini",
    "messages": [{"role": "user", "content": "Say hello in one sentence."}]
  }'
```

`messages` accepts `system`, `user`, `assistant`, `developer`, and `tool` roles. Content may be a string or an array of parts: `{"type":"text","text":"..."}` and `{"type":"image_url","image_url":{"url":"https://…","detail":"auto"}}`. `detail` accepts `low`, `high`, `original`, and `auto`; providers that use a different image-resolution setting are mapped from it.

## Fields that work everywhere

These behave the same across the models in the catalog; values the selected model cannot use may be adapted or dropped.

| Field | Type | Notes |
| --- | --- | --- |
| `model` | string | Required. Catalog `creator/model` ID. |
| `messages` | array | Required. At least one message. |
| `stream` | boolean | `true` returns server-sent events. |
| `tools` | array | OpenAI-style function tools: `{"type":"function","function":{...}}`. |
| `tool_choice` | string or object | `auto`, `none`, `required`, or a named function. `tool_choice` without `tools` is rejected. |
| `response_format` | object | `{"type":"text"}`, `{"type":"json_object"}`, or `{"type":"json_schema","json_schema":{...}}`. |
| `stream_options` | object | `{"include_usage":true}` adds a final usage chunk. |
| `max_completion_tokens` | integer | Preferred over the deprecated `max_tokens`. |
| `temperature`, `top_p`, `stop` | number / number / string or array | Sampling controls. Accepted ranges depend on the model. |

Deprecated OpenAI fields `functions` and `function_call` are not part of the request surface. Use `tools` and `tool_choice`. `max_tokens` is still accepted and appears in `debug.deprecations` when sent; prefer `max_completion_tokens`.

## Fields that depend on the model

These are accepted by the endpoint but their effect depends on the selected model. Check the model's catalog entry and the provider notes before relying on them.

| Field | Behavior |
| --- | --- |
| `reasoning_effort` | Requests a reasoning level. Common labels are `minimal`, `low`, `medium`, `high`, `xhigh`, and `max`; `none` turns reasoning off where the model supports it. Models without a reasoning mode drop the field. |
| `max_tokens` | Deprecated alias; `max_completion_tokens` wins when both are sent. |
| `n` | Number of choices. Streaming with `n > 1` is rejected. |
| `logprobs`, `top_logprobs` | Return log probabilities. Not every model supports them; a model that refuses them returns `400`. |
| `presence_penalty`, `frequency_penalty`, `seed` | Accepted by some models and dropped by others. |
| `parallel_tool_calls` | Non-streaming only. |
| `store`, `metadata` | Non-streaming only, and not supported by every model. |
| `service_tier` | Passed through where the model supports it. |
| `user` | Deprecated in favor of `safety_identifier` and `prompt_cache_key`. |

## Prompt caching

Caching is automatic. You do not add a field to get a cache hit, and cached input is a separate token count in `usage`.

To raise the hit rate, keep the stable part of the request first: system instructions and tool definitions at the start, then earlier turns, then the changing input. Keep message order and JSON key order identical between requests. Cache lifetime is short (minutes), so a request that arrives much later misses it.

For an explicit cache boundary on models that support it, set a top-level `prompt_cache_options` and mark the end of the reusable prefix with `prompt_cache_breakpoint` on a content part:

```json
{
  "model": "openai/gpt-5-mini",
  "prompt_cache_options": {"mode": "explicit"},
  "messages": [
    {"role": "user", "content": [
      {"type": "text", "text": "<long reusable preamble>", "prompt_cache_breakpoint": {"mode": "explicit"}},
      {"type": "text", "text": "Now answer the question."}
    ]}
  ]
}
```

Explicit breakpoints apply only to user messages and only on models that implement them; the field is dropped elsewhere. Ask for `extra.debug: ["normalizations"]` to confirm whether it was sent.

## Streaming

Set `stream: true`. Each `data:` line is a JSON chunk, text arrives in `choices[].delta.content`, and the stream ends with `data: [DONE]`.

```text
data: {"id":"chatcmpl_example","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":"One"},"finish_reason":null}]}
data: {"id":"chatcmpl_example","object":"chat.completion.chunk","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}
data: [DONE]
```

Tool-call fragments arrive in `choices[].delta.tool_calls`. Accumulate by `index` and parse each call's JSON only after `finish_reason` is set or the stream ends. If the stream ends without `[DONE]`, treat the output as incomplete; once chunks have been sent the gateway does not switch to another provider mid-stream.

```python
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENGATEWAY_API_KEY"], base_url="https://apis.opengateway.ai/v1")

stream = client.chat.completions.create(
    model="openai/gpt-5-mini",
    messages=[{"role": "user", "content": "Count to five slowly."}],
    stream=True,
)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
```

## Response

A non-streaming response uses the OpenAI shape: `id`, `object: "chat.completion"`, `created`, `model` (the catalog ID you sent), `choices[]` with `message` and `finish_reason`, and `usage`.

`usage` reports `prompt_tokens`, `completion_tokens`, `total_tokens`, `prompt_tokens_details` (`cached_tokens`, `audio_tokens`), and `completion_tokens_details` (`reasoning_tokens` where the model reports it). Reasoning text appears in `choices[].message.reasoning_content` on models that expose it.

`finish_reason` values follow OpenAI: `stop`, `length`, `tool_calls`, `content_filter`. A content-filter stop is a normal `200` response on most models, not an error.

## Extension fields

| Field | Meaning |
| --- | --- |
| `extra.fallbacks` | Ordered list of model IDs to try after a retryable failure. Each ID must serve `chat_completions`. |
| `extra.normalize` | Default `true`. Set `false` to keep the gateway from making optional corrections; the format conversion needed to call the provider still happens. |
| `extra.debug` | Categories to include in the response's `debug` object: `normalizations`, `deprecations`, `routing`. |

Deprecated `extra.routing.attempts` still appears in responses for compatibility. Read `debug.routing` in new code instead.

## Debug output

Request `extra.debug: ["normalizations","deprecations","routing"]` and read the top-level `debug` object:

```json
{
  "debug": {
    "normalizations": [{"param": "temperature", "action": "override", "before": 0.5, "after": 1.0}],
    "deprecations": [{"param": "max_tokens", "message": "Use max_completion_tokens instead."}],
    "routing": [
      {"provider": "anthropic", "region": "global", "status": "failed"},
      {"provider": "openai", "region": "global", "status": "succeeded"}
    ]
  }
}
```

`normalizations[].action` is `add`, `strip`, or `override`. Debug output explains what changed; it does not change what the provider supports. In streaming responses the `debug` object appears on the final chunk.
