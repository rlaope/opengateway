# Messages (Anthropic format)

`POST https://apis.opengateway.ai/v1/messages`

Accepts the Anthropic Messages request format and relays an Anthropic-shaped response. Use it from an Anthropic SDK or any client that already speaks the Messages API, such as Claude Code. The model must list `messages` in its catalog `endpoints`.

## Authentication

`Authorization: Bearer $OPENGATEWAY_API_KEY` is the default and works everywhere.

`/v1/messages` additionally accepts `x-api-key` (the Anthropic default header), but only when the request has no `Authorization` header. An empty or invalid `Authorization` value returns `401` and does not fall back to `x-api-key`. When you wrap the Anthropic SDK, prefer its bearer-token option so the SDK sends `Authorization`.

## Request

```bash
curl https://apis.opengateway.ai/v1/messages \
  -H "Authorization: Bearer $OPENGATEWAY_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek/deepseek-v4.1-flash-ultrafast",
    "max_tokens": 256,
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

Required: `model`, `max_tokens`, `messages`. Everything else — `system`, `temperature`, `top_k`, `stop_sequences`, `tools`, `tool_choice`, `thinking`, `stream` — follows the selected model's Anthropic-compatible support.

The gateway validates the JSON object, requires a non-empty `model`, and forwards the rest; the provider validates the remaining body. It rewrites the model ID to the upstream name and returns your catalog ID in the response. `anthropic-version` and `anthropic-beta` are forwarded when present. `extra.fallbacks` is consumed by the gateway and `extra` is removed before forwarding. `extra.debug` is not available on this endpoint.

## Response

A non-streaming response is an Anthropic Message object. The gateway rewrites `id` to its request ID and keeps `model` as the public catalog ID.

```json
{
  "id": "msg_example",
  "type": "message",
  "role": "assistant",
  "model": "deepseek/deepseek-v4.1-flash-ultrafast",
  "content": [{"type": "text", "text": "Hello!"}],
  "stop_reason": "end_turn",
  "stop_sequence": null,
  "usage": {"input_tokens": 12, "output_tokens": 4}
}
```

`stop_reason` is one of `end_turn`, `max_tokens`, `stop_sequence`, or `tool_use`.

## Streaming

`stream: true` returns Anthropic server-sent events. The gateway passes the event stream through and rewrites the ID and model in `message_start`.

| Event | Carries |
| --- | --- |
| `message_start` | Message shell, input usage, message ID |
| `content_block_start` | New text, tool-use, or thinking block |
| `content_block_delta` | `text_delta`, `input_json_delta`, `thinking_delta` |
| `content_block_stop` | End of a block |
| `message_delta` | `stop_reason`, output usage |
| `message_stop` | End of the message |

Tool arguments arrive in `input_json_delta` fragments; accumulate them per `index` and parse only after the block stops. Save `message_start`'s `message.id` so an interrupted stream can still be reconciled through `GET /v1/generation`.

## Tool use

Tools and tool results follow the Anthropic shapes: `tools[].input_schema`, assistant `tool_use` blocks, and user `tool_result` blocks. Multi-turn loops work: send the assistant's `tool_use`, then a user message containing `tool_result`, and the model continues.

## SDK setup

### TypeScript

```ts
import Anthropic from "@anthropic-ai/sdk";

const anthropic = new Anthropic({
  baseURL: "https://apis.opengateway.ai",
  authToken: process.env.OPENGATEWAY_API_KEY,
});

const message = await anthropic.messages.create({
  model: "deepseek/deepseek-v4.1-flash-ultrafast",
  max_tokens: 256,
  messages: [{ role: "user", content: "Hello" }],
});

console.log(message.content);
```

`authToken` makes the SDK send `Authorization: Bearer`, which is the supported path. If you set `apiKey` instead, the SDK sends `x-api-key`; that also works as long as you do not set `Authorization`.

### Python

```python
import os
from anthropic import Anthropic

client = Anthropic(
    base_url="https://apis.opengateway.ai",
    auth_token=os.environ["OPENGATEWAY_API_KEY"],
)

message = client.messages.create(
    model="deepseek/deepseek-v4.1-flash-ultrafast",
    max_tokens=256,
    messages=[{"role": "user", "content": "Hello"}],
)

print(message.content)
```

Note the base URL: the Anthropic SDK appends `/v1/messages` itself, so `base_url` is the host without `/v1`.

### Claude Code

Point Claude Code at the gateway through the Anthropic environment variables:

```bash
export ANTHROPIC_BASE_URL="https://apis.opengateway.ai"
export ANTHROPIC_AUTH_TOKEN="$OPENGATEWAY_API_KEY"
export ANTHROPIC_MODEL="deepseek/deepseek-v4.1-flash-ultrafast"
export ANTHROPIC_DEFAULT_OPUS_MODEL="deepseek/deepseek-v4.1-flash-ultrafast"
export ANTHROPIC_DEFAULT_SONNET_MODEL="deepseek/deepseek-v4.1-flash-ultrafast"
export ANTHROPIC_DEFAULT_HAIKU_MODEL="deepseek/deepseek-v4.1-flash-ultrafast"
export CLAUDE_CODE_SUBAGENT_MODEL="deepseek/deepseek-v4.1-flash-ultrafast"
claude
```

The `ANTHROPIC_DEFAULT_*` variables replace Claude Code's bundled model aliases, so every built-in alias resolves to a model your key can call. Use `ANTHROPIC_AUTH_TOKEN`, not `ANTHROPIC_API_KEY`: the auth-token variable produces an `Authorization: Bearer` header, which is the supported path. Pick a model that lists `messages`.

## Errors

This endpoint returns the Anthropic error envelope, not the OpenAI `error` object:

```json
{"type": "error", "error": {"type": "overloaded_error", "message": "The service is temporarily unavailable. Please try again later."}}
```

Statuses map differently from the OpenAI-shaped endpoints. `429` and `529` carry `Retry-After`; `503 overloaded_error` and `503 api_error` both mean the service is temporarily unavailable and should be retried after the indicated interval. `504 api_error` is an upstream timeout. See [errors.md](errors.md).

## See also

- [chat-completions.md](chat-completions.md) — the OpenAI-shaped equivalent.
- [models-and-routing.md](models-and-routing.md) — confirming `messages` support.
- [errors.md](errors.md) — status and type tables for both envelopes.
