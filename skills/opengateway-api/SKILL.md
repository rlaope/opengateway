---
name: opengateway-api
description: Call the OpenGateway data plane from application code or an agent. Use when writing, reviewing, or debugging requests to https://apis.opengateway.ai/v1 — Chat Completions, Responses, Anthropic Messages, image generation, streaming, tool calling, prompt caching, model IDs, fallbacks, retries, and error handling.
---

# OpenGateway API

OpenGateway exposes one base URL and one API key for the models in its catalog. Every request names a model with a `creator/model` ID from `GET /v1/models`, and the endpoint must be one the model lists.

| Base URL | `https://apis.opengateway.ai/v1` |
| --- | --- |
| Auth | `Authorization: Bearer $OPENGATEWAY_API_KEY` |
| Catalog | `GET /v1/models` (public, no key) |

Read the reference for the endpoint you are calling before writing code. Each reference starts from the request the client sends, not from how the gateway is run.

| Reference | Read it when |
| --- | --- |
| [references/chat-completions.md](references/chat-completions.md) | Sending `POST /v1/chat/completions`: message shapes, sampling fields, tools, streaming, prompt caching, model-specific behavior |
| [references/responses.md](references/responses.md) | Sending `POST /v1/responses`: stateless input, `web_search`, reasoning, Gemini native fields |
| [references/messages.md](references/messages.md) | Sending `POST /v1/messages` in the Anthropic Messages format, including Anthropic SDK and Claude Code setup |
| [references/images.md](references/images.md) | Generating or editing images: `POST /v1/images/generations`, `POST /v1/images/edits` |
| [references/models-and-routing.md](references/models-and-routing.md) | Choosing a model ID, reading the catalog, understanding 400/401 model errors, fallbacks, and `extra.debug` |
| [references/errors.md](references/errors.md) | Handling a non-2xx response, retrying, or writing a bug report |

## Steps

1. **Pick the model ID from the catalog, not from memory.** `curl https://apis.opengateway.ai/v1/models` returns each model's `id`, `status`, `endpoints`, and `modalities`. Use the exact `id`; the `creator/` prefix stays in the request even when several providers serve the model. Done when the model's `endpoints` array contains the endpoint value for the API you are about to call (`chat_completions`, `responses`, `messages`, `embeddings`, `images_generations`, `images_edits`, `decisions`).
2. **Choose the endpoint by request shape, not by vendor.** Use Chat Completions or Responses when you have an OpenAI-style client. Use Messages when you have an Anthropic client or want Anthropic-format streaming events for a model that lists `messages`. Use Decisions when you need typed judgments instead of prose.
3. **Send OpenAI- or Anthropic-shaped JSON.** The gateway maps supported fields to the selected provider. Fields the provider cannot use may be adapted or omitted; ask for `extra.debug: ["normalizations"]` when you need to see which fields changed.
4. **Handle errors by status first, code second.** `400` means the request is wrong and retrying it unchanged will fail again; `429` and `5xx` are retryable with `Retry-After` or backoff. The full table is in [references/errors.md](references/errors.md).
5. **Keep the conversation history on the client.** Responses are stateless: `store: true` is rejected and `previous_response_id` is stripped. Send the full history each call.

## Conventions this API keeps

- Model IDs are `creator/model`. A bare model name is not accepted.
- `extra` is the extension object: `extra.fallbacks` (model IDs to try after a retryable failure), `extra.normalize` (Chat Completions, default `true`), `extra.debug` (categories `normalizations`, `deprecations`, `routing`).
- `debug` in a response is a top-level object, not part of `extra`, and only requested categories appear.
- Attribution headers are `x-opengateway-user-id`, `x-opengateway-session-id`, and `x-sionic-task-id`. They label usage records only.
- A key can be restricted to a model allowlist. A restricted key sees only its allowed models in `GET /v1/models`, and other IDs fail with `model_access_denied` or `model_not_found`.
