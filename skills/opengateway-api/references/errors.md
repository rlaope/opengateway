# Errors

The OpenAI-shaped endpoints (`/v1/chat/completions`, `/v1/responses`, `/v1/images/*`, `/v1/decisions`) return an OpenAI error envelope. `/v1/messages` returns the Anthropic envelope. Always branch on HTTP status first; use `error.type` and `error.code` for finer handling.

## OpenAI-shaped envelope

```json
{
  "error": {
    "message": "The model does not exist or you do not have access to it.",
    "type": "invalid_request_error",
    "code": "model_not_found",
    "param": "model"
  }
}
```

`error.message` explains the failure, `error.type` is the category, and `code` and `param` are optional. When a `Retry-After` header is present, use it instead of a fixed backoff.

## Common statuses

| Status | `error.type` | `error.code` | Meaning | What to do |
| --- | --- | --- | --- | --- |
| 400 | `invalid_request_error` | `missing_required_parameter` or absent | A required field is missing or invalid. | Fix the body; do not retry unchanged. |
| 400 | `invalid_request_error` | `model_not_found` | Unknown or retired model ID, or no servable route. | Copy the exact ID from `GET /v1/models`. |
| 400 | `invalid_request_error` | `unsupported_endpoint` | The model does not declare this endpoint. | Choose a model whose `endpoints` matches. |
| 400 | `image_generation_user_error` | provider-specific or absent | The image request was rejected as a caller error. | Change the prompt or parameters before retrying. |
| 401 | `invalid_request_error` | `invalid_api_key` | The key is missing, invalid, or inactive. | Send `Authorization: Bearer <key>`. |
| 401 | `authentication_error` | `model_access_denied` | The key or team cannot use this model. | Use an allowed model or fix access. |
| 402 | `insufficient_quota` | `insufficient_balance` | The key is suspended for lack of balance. | Restore the balance; suspended keys reactivate. |
| 429 | `rate_limit_error` | `concurrency_limit_exceeded` | This key hit the per-model concurrency limit. The request never left. | Honor `Retry-After`; lower concurrency; retry. |
| 429 | `budget_exceeded` | `budget_exceeded` | A spending limit on the key or team is reached. | Wait for the period to reset or raise the limit. |
| 429 | `rate_limit_error` | absent | The upstream provider rate-limited the request. | Retry with backoff or configure `extra.fallbacks`. |
| 500 | unclassified server-side error | absent | An unexpected gateway or upstream failure. | Retry cautiously; capture the request ID if it persists. |
| 503 | `server_error` | `service_unavailable` | Serving or key verification is temporarily unavailable. | Honor `Retry-After`, then retry. |
| 503 | `budget_unavailable` | `budget_unavailable` | The limit check could not run, so the request was not sent. | Retry shortly. |
| 529 | `overloaded_error` | `overloaded` | An UltraFast model is overloaded. | Honor `Retry-After`. |

## Messages endpoint

`/v1/messages` uses the Anthropic envelope and has no `code` or `param`:

```json
{"type": "error", "error": {"type": "overloaded_error", "message": "The service is temporarily unavailable. Please try again later."}}
```

| Status | `error.type` | Meaning |
| --- | --- | --- |
| 400 | `invalid_request_error` | Invalid body or parameters |
| 401 | `authentication_error` | Key missing or invalid |
| 402 | `invalid_request_error` | Key suspended for lack of balance |
| 403 | `permission_error` | Request not permitted |
| 404 | `not_found_error` | Model or resource not found |
| 429 | `rate_limit_error` | Provider rate limit or per-key concurrency limit |
| 500 | `api_error` | Unexpected or unclassified error |
| 503 | `overloaded_error` | Service temporarily unavailable |
| 503 | `api_error` | Serving worker unavailable |
| 504 | `api_error` | Upstream timeout |
| 529 | `overloaded_error` | UltraFast model overloaded |

The same failure can map to a different status than on the OpenAI-shaped endpoints, so do not reuse one status table for both.

## Retry rules

| Class | Examples | Retry? |
| --- | --- | --- |
| Caller error | `400` validation, `model_not_found`, `unsupported_endpoint`, `image_generation_user_error` | No. Fix the request. |
| Auth and access | `401`, `403` | No. Fix the key or access. |
| Capacity | `429` concurrency or provider rate limit, `503`, `529` | Yes, after `Retry-After` or capped backoff. |
| Transient server-side | `500` | Yes, capped. Log the request ID. |
| Balance and budget | `402`, `budget_exceeded` | No. Waiting does not help until the balance or limit changes. |

Retries of a streaming request are only safe before the first chunk arrives. Once bytes are on the wire, an interrupted stream is incomplete and must be handled by the client.

## Reporting a bug

Include the request ID (the response `id`, or `message_start.message.id` for a stream), the model ID you sent, the HTTP status, and `error.type` / `error.code`. The bug report template in this repository asks for exactly those fields.
