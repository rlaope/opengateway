# Images

`POST https://apis.opengateway.ai/v1/images/generations` creates images from a text prompt. `POST https://apis.opengateway.ai/v1/images/edits` edits or composes from input images. Both are non-streaming today.

## Generation

```bash
curl https://apis.opengateway.ai/v1/images/generations \
  -H "Authorization: Bearer $OPENGATEWAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openai/gpt-image-2",
    "prompt": "A small red cube on a white background.",
    "size": "1024x1024",
    "quality": "medium"
  }'
```

Image models come from several makers; `GET /v1/models` is the list. Check that the model's `status` is `active` and its `endpoints` contains `images_generations`, and do not ship an ID whose status is `deprecated` or `retired`.

| Field | Type | Notes |
| --- | --- | --- |
| `model` | string | Required. Catalog image model ID. |
| `prompt` | string | Required. |
| `n` | integer | `1` to `10`; the model may cap it lower. |
| `size` | string | `auto`, `1024x1024`, `1024x1536`, `1536x1024`. |
| `quality` | string | `auto`, `low`, `medium`, `high`. |
| `background` | string | `auto`, `transparent`, `opaque`. |
| `output_format` | string | `png`, `jpeg`, `webp`. |
| `output_compression` | integer | `0` to `100`; only meaningful for `jpeg` and `webp`. |
| `moderation` | string | `auto`, `low`. |
| `user` | string | End-user identifier. |
| `extra.fallbacks` | string[] | Fallback image model IDs. |
| `extra.debug` | string[] | `normalizations`, `deprecations`, `routing`. |

`stream` and `partial_images` exist in the schema but are not supported; omit them or send `false`.

### Response

The response is an OpenAI image response, not Chat Completions choices. Images come back base64-encoded.

```json
{
  "created": 1734567890,
  "data": [{"b64_json": "iVBORw0KGgo..."}],
  "size": "1024x1024",
  "quality": "medium",
  "usage": {
    "input_tokens": 20,
    "output_tokens": 1056,
    "total_tokens": 1076,
    "input_tokens_details": {"text_tokens": 20},
    "output_tokens_details": {"image_tokens": 1056}
  }
}
```

`data[].url` and `data[].revised_prompt` are deprecated OpenAI fields for DALL-E 2/3 and are not part of the current surface. Write the decoded bytes to a file; nothing is stored on the gateway side.

```python
import base64, os, pathlib
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENGATEWAY_API_KEY"], base_url="https://apis.opengateway.ai/v1")

result = client.images.generate(
    model="openai/gpt-image-2",
    prompt="A small red cube on a white background.",
    size="1024x1024",
)
pathlib.Path("cube.png").write_bytes(base64.b64decode(result.data[0].b64_json))
```

## Edits

`POST /v1/images/edits` takes `multipart/form-data` with the image file(s), a `prompt`, and an image model ID. Use it to change an existing image or combine several inputs, and to pass a mask when you only want part of the image changed.

```bash
curl https://apis.opengateway.ai/v1/images/edits \
  -H "Authorization: Bearer $OPENGATEWAY_API_KEY" \
  -F "model=openai/gpt-image-2" \
  -F "prompt=Replace the cube with a green sphere." \
  -F "image=@cube.png" \
  -F "size=1024x1024"
```

The response shape matches generation: `data[].b64_json` plus `usage`. Confirm the model's `endpoints` contains `images_edits` before calling it.

## Practical notes

- Sizes, quality levels, and the number of outputs change the token counts in `usage`, and image output tokens are much larger than text tokens. Check the model page for the current price before generating in a loop.
- `input_tokens_details.text_tokens` counts prompt tokens and `output_tokens_details.image_tokens` counts image tokens; they are separate from any text-generation request.
- A rejected prompt comes back as `400` with type `image_generation_user_error`; fix the prompt or parameters rather than retrying unchanged.
- Prompt-moderation refusals are user errors, not gateway failures. Do not add a retry loop around them.

## See also

- [models-and-routing.md](models-and-routing.md) — checking `images_generations` and `images_edits` support.
- [errors.md](errors.md) — `image_generation_user_error` and the retryable statuses.
