# Models and routing

Every request names a model from the public catalog. The catalog is the only reliable source of valid IDs, supported endpoints, and modalities; it changes over time, so read it instead of hardcoding a list from memory.

## Read the catalog

`GET https://apis.opengateway.ai/v1/models` is public and needs no key.

```bash
curl https://apis.opengateway.ai/v1/models
```

| Field | Meaning |
| --- | --- |
| `id` | The canonical `creator/model` ID to send in `model`. |
| `owned_by` | The model creator. Matches the first segment of `id`. |
| `status` | `active` is in service; `deprecated` is still served during its grace period; `retired` is shut down and not routable. |
| `endpoints` | Which APIs the model supports: `chat_completions`, `responses`, `messages`, `embeddings`, `images_generations`, `images_edits`, `decisions`. |
| `providers` | `{id, region}` entries for each upstream provider serving the model. Discovery information only. |
| `modalities` | Input and output types such as `text`, `image`, `audio`, `video`, `embedding`, `decision`. |
| `context_window` | The declared context window when the model publishes one. |

A key restricted to an allowlist sees only the models it may call.

### The creator prefix is not a provider choice

`openai/gpt-5-mini` means "the GPT-5-mini model", not "route this to OpenAI the company". Keep the prefix exactly as the catalog returns it. There is no per-request provider-selection field; `providers` is discovery information, not an instruction.

## Check endpoint support before calling

Call an endpoint only when the model lists it. The values map like this:

| API | Path | `endpoints` value |
| --- | --- | --- |
| Chat Completions | `POST /v1/chat/completions` | `chat_completions` |
| Responses | `POST /v1/responses` | `responses` |
| Anthropic Messages | `POST /v1/messages` | `messages` |
| Embeddings | `POST /v1/embeddings` | `embeddings` |
| Image generation | `POST /v1/images/generations` | `images_generations` |
| Image edits | `POST /v1/images/edits` | `images_edits` |
| Decisions | `POST /v1/decisions` | `decisions` |

`endpoints` and `modalities` summarize across the model's providers. Not every provider behind a model supports every listed endpoint, so a model can still fail a request at the routing stage.

## Common responses when the model is wrong

| Status | `error.code` | Cause | Fix |
| --- | --- | --- | --- |
| `400` | `model_not_found` | Unknown or retired ID, or no servable route. | Copy the exact current `id` from `/v1/models`. |
| `400` | `unsupported_endpoint` | The model exists but does not declare this endpoint. | Pick a model whose `endpoints` contains the value. |
| `401` | `model_access_denied` | The key or team is not allowed to use the model. | Use an allowed model or ask the team owner to review access. |

## Fallbacks

`extra.fallbacks` is an ordered list of model IDs to try after the requested model's routes fail in a retryable way. Each ID is resolved for the same endpoint, so list only models that support it.

```json
{
  "model": "openai/gpt-5-mini",
  "messages": [{"role": "user", "content": "Summarize this note."}],
  "extra": {"fallbacks": ["anthropic/claude-sonnet-4-6", "google/gemini-3.5-flash"]}
}
```

The router tries the requested model's provider and region routes first, then the fallback IDs in the order given. It does not retry everything:

| Failure class | Behavior |
| --- | --- |
| Authentication, permission, insufficient balance, rate limit | Try another target in the same region, then the next route |
| Unavailable, timeout, transport failure | Move to another region |
| `404`, `408`, `5xx` | Advance to another region |
| `401`, `402`, `403`, `429` | Advance to another target when one exists |
| `BAD_REQUEST`, `CONTENT_FILTER`, `IMAGE_GENERATION_USER_ERROR`, request-side `MODEL_NOT_FOUND` | Stop routing and return the error |

If attempts were made and all failed, you get the last failure. If every candidate was rejected before any upstream call, you get the first rejection.

Fallbacks are available on Chat Completions, Responses, Messages, embeddings, Decisions, and image endpoints.

## Debug information

Ask for the categories you need with `extra.debug` and read the top-level `debug` object in the response. See [chat-completions.md](chat-completions.md#debug-output) for the shapes.

| Category | Use it for |
| --- | --- |
| `routing` | Which provider and region were attempted, and in what order |
| `normalizations` | Which request fields were added, stripped, or overridden |
| `deprecations` | Which deprecated fields the request used |

Which entries you get varies by endpoint and model adapter. `/v1/messages` does not return `debug`; `extra.debug` there has no effect.

## UltraFast models

Some models are OpenGateway-optimized low-latency variants, listed under "Optimized by OpenGateway" on the model page. They keep their creator prefix (for example `deepseek/deepseek-v4.1-flash-ultrafast`). They support Chat Completions, Messages, and Responses, accept long context windows, and cache prompts automatically.

Each key has a per-model concurrency limit. When it is full the gateway rejects the request before it leaves:

```json
{"error": {"message": "You exceeded your concurrent request limit for this model", "type": "rate_limit_error", "code": "concurrency_limit_exceeded"}}
```

That response is `429` with `Retry-After`. A separate overload condition is `529` with code `overloaded` and a `Retry-After` header. Honor the returned interval and cap your retries; see [errors.md](errors.md).

## See also

- [chat-completions.md](chat-completions.md)
- [responses.md](responses.md)
- [messages.md](messages.md)
- [errors.md](errors.md)
