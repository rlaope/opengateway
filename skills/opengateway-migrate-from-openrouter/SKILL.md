---
name: opengateway-migrate-from-openrouter
description: Move an existing OpenRouter integration to OpenGateway. Use when a codebase calls https://openrouter.ai/api/v1 and needs to switch to https://apis.opengateway.ai/v1 — base URL and path changes, model ID differences, OpenRouter-only request fields that OpenGateway does not accept (:free and :online suffixes, transforms, provider routing, usage accounting), and the OpenGateway replacements for each.
---

# Migrate from OpenRouter

OpenRouter and OpenGateway both put many models behind one key and one base URL, and both speak the OpenAI Chat Completions shape. The migration is mostly a base URL, a model ID, and the removal of OpenRouter-only request fields.

| | OpenRouter | OpenGateway |
| --- | --- | --- |
| Base URL | `https://openrouter.ai/api/v1` | `https://apis.opengateway.ai/v1` |
| Chat path | `/api/v1/chat/completions` | `/v1/chat/completions` |
| Key header | `Authorization: Bearer <key>` | `Authorization: Bearer <key>` |
| Model list | `GET /api/v1/models` | `GET /v1/models` |
| Model ID shape | `vendor/model`, plus `:suffix` variants | `creator/model`, no suffix |

## Steps

1. **Change the base URL and drop the `/api` segment.** Clients are usually configured with one `base_url`; OpenRouter's includes `/api`, OpenGateway's does not. Nothing else in the path changes.

   ```diff
   - base_url="https://openrouter.ai/api/v1"
   + base_url="https://apis.opengateway.ai/v1"
   ```

2. **Swap the key and the environment variable.** The header format is identical. Read the key from `OPENGATEWAY_API_KEY` so a stale OpenRouter key is not sent by accident.

3. **Replace every model ID with one from the OpenGateway catalog.** Run `GET /v1/models` once and map each ID you use. Creator prefixes are similar but not identical (for example `x-ai/` for xAI models), so copy the exact `id` string and confirm the model lists the endpoint you call.

4. **Remove OpenRouter-only suffixes from model IDs.** OpenGateway does not accept `:free`, `:online`, `:nitro`, `:floor`, or any other `:suffix` variant; a suffixed ID is simply an unknown model and returns `400 model_not_found`. For `:online` (OpenRouter's built-in web search), call a model that supports the Responses endpoint with `tools: [{"type":"web_search"}]` instead.

5. **Remove `transforms` and `plugins`.** Neither field exists on the OpenGateway surface. Request-body transforms and plugin behavior are not configurable per request. If you used a transform to shorten prompts or to inject a provider routing hint, apply that logic in your own code before sending.

6. **Remove the `provider` routing object.** OpenGateway has no per-request provider selection. The `providers` list in the catalog is discovery information. To influence which model actually serves a request, use `extra.fallbacks` with an ordered list of model IDs; that is the only routing instruction the request carries.

7. **Drop usage-accounting request fields.** OpenRouter's `usage: {include: true}` (and `stream_options` accounting) has no OpenGateway equivalent. Read `usage` from the response: `prompt_tokens`, `completion_tokens`, `total_tokens`, and the detail objects. Check the response with the same field names you already parse.

8. **Remove app-attribution headers.** `HTTP-Referer` and `X-Title` are OpenRouter-specific. OpenGateway's attribution headers are `x-opengateway-user-id`, `x-opengateway-session-id`, and `x-sionic-task-id`, and they only label usage records.

9. **Replace pricing lookups.** The OpenGateway catalog does not include prices. Anything that read OpenRouter's per-model pricing from `/models` needs another source; the model page on opengateway.ai is the reference for a human, and tooling should not depend on a price field that the API does not return.

10. **Re-read the error handling.** OpenRouter passes provider errors through more loosely. OpenGateway classifies them: caller errors come back as the original `400`, transient upstream problems are retried across regions and targets, and infrastructure failures surface as an unclassified `500` rather than provider text. Branch on status and `error.code` as described in the api skill's errors reference.

## Request field differences

| OpenRouter field | OpenGateway |
| --- | --- |
| `transforms` | Not accepted. Apply the logic in your client. |
| `plugins` | Not accepted. |
| `provider` (`order`, `allow_fallbacks`, `sort`, `data_collection`) | Not accepted. `extra.fallbacks` is the model-level fallback mechanism. |
| `route` | Not accepted. |
| `models` (OpenRouter's own multi-model fallback array) | Not accepted. Use `extra.fallbacks`. |
| `usage: {include: true}` | Not accepted. Response `usage` is always present. |
| `:online` suffix | Not accepted. Use Responses with the `web_search` tool. |
| `:free`, `:nitro`, `:floor` suffixes | Not accepted. Use the plain catalog ID. |
| `HTTP-Referer`, `X-Title` | Not used. Use `x-opengateway-*` attribution headers. |

Everything else in the Chat Completions body — `messages`, `stream`, `tools`, `tool_choice`, `response_format`, `temperature`, `top_p`, `max_completion_tokens` — keeps its OpenAI meaning. Fields the selected model cannot use may be adapted or dropped; ask for `extra.debug: ["normalizations"]` when you want to see exactly which fields changed.

## Model ID mapping

Keep a table in your code instead of a string replace:

| OpenRouter ID | OpenGateway ID |
| --- | --- |
| `openai/gpt-5-mini` | `openai/gpt-5-mini` |
| `anthropic/claude-sonnet-4-6` | `anthropic/claude-sonnet-4-6` |
| `google/gemini-3.5-flash` | `google/gemini-3.5-flash` |
| `x-ai/grok-4.7` | `x-ai/grok-4.7` |
| `deepseek/deepseek-v4.1-flash-ultrafast` | `deepseek/deepseek-v4.1-flash-ultrafast` |

These IDs are examples of the current shape, not a guarantee of availability. Resolve each one against `GET /v1/models` during the migration and fail the build if an ID is missing, rather than discovering it in production.

## Anthropic-format callers

If the code path used OpenRouter's Anthropic-compatible endpoint, point the Anthropic SDK at `https://apis.opengateway.ai` (no `/v1`; the SDK appends `/v1/messages`) and send the key as a bearer token. See [../opengateway-api/references/messages.md](../opengateway-api/references/messages.md).

## Checklist

- [ ] Base URL switched, `/api` removed
- [ ] `OPENGATEWAY_API_KEY` wired in and the OpenRouter key removed
- [ ] Every model ID resolved against `GET /v1/models`, `endpoints` checked
- [ ] `:suffix` variants removed
- [ ] `transforms`, `plugins`, `provider`, `route`, `models`, `usage` request fields deleted
- [ ] `HTTP-Referer` / `X-Title` removed
- [ ] Price lookups no longer read a catalog price field
- [ ] Error handling branches on status and `error.code`
- [ ] Request/response logging records the request ID, model ID, status, and error code
