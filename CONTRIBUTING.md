# Contributing

These skills are reference material that coding agents load before writing requests. A wrong field name or a stale endpoint sends every agent that reads it the wrong way, so the bar is accuracy over volume.

## What belongs here

- **Request shapes and field behavior** that a client writer needs: what to send, what comes back, which fields the model supports.
- **Model ID rules**, endpoint support, and how to read `GET /v1/models`.
- **Failure behavior**: status codes, error codes, retry rules, what not to retry.
- **Migration guidance** between API surfaces.

What does not belong here:

- Pricing, discounts, or spend calculations. Put current prices on the model page.
- Architecture, deployment, or operations of the gateway.
- Vendor contracts, server names, private hostnames, or staff names.
- Secrets of any kind. Examples use `$OPENGATEWAY_API_KEY` as a variable, never a key.

## Structure

```
README.md
assets/
skills/
  <skill-name>/
    SKILL.md          # frontmatter (name, description) + routing + steps
    references/*.md   # one file per topic, linked from SKILL.md
```

- A skill directory holds one concern. If a skill needs two unrelated references, it is probably two skills.
- `SKILL.md` frontmatter has exactly `name` and `description`. The description states when to load the skill, in one paragraph.
- `SKILL.md` opens by telling the agent which reference to read for which question, then gives steps. Long tables live in `references/`.
- Every relative link must resolve from the file that contains it.

## Writing rules

- English only.
- Start from the request the client sends, not from how the gateway is built.
- Give exact field names, types, and accepted values. When a value depends on the model, say so instead of inventing a universal range.
- Prefer a small table or a code block over prose paragraphs.
- No marketing language, no emoji, no exclamation marks. Do not claim speed, scale, or price without a measurement and a date.
- No unverified numbers. If you write "supports N models", it must come from the catalog on the day you wrote it — and it will be stale, so prefer not to write it.

## Verify against the live API

Every behavioral claim should come from a real request. Before opening a pull request:

1. Check `GET https://apis.opengateway.ai/v1/models` for the model IDs and endpoints you document.
2. Send the request shape you describe and confirm the field is accepted and the response shape matches.
3. Confirm the error status and code you describe for at least one failure case.

If you cannot make a live call, say which claims are unverified in the pull request description. Do not guess.

Step 1 is automated for model IDs. `python3 scripts/check_model_ids.py` finds every `creator/model` string in the README, `skills/`, and `examples/`, and fails if one is missing from `GET /v1/models` or `retired`. Deprecated IDs are reported as warnings; add `--strict` to fail on them too. The same check runs on every pull request and weekly in the `Model IDs` workflow, so a model that leaves the catalog shows up as a failed run.

## Pull requests

- One topic per pull request.
- Describe what was wrong or missing, what you changed, and the requests you ran to verify it.
- Include a before/after for changed tables or code blocks.
- New or changed relative links: check them.

Commit messages are short imperative sentences in English, for example `Fix max_tokens guidance in chat-completions reference` or `Add Messages streaming event table`. No prefixes, no emoji.

## Issue templates

Bug reports ask for the request ID, model ID, HTTP status, and error type and code, because those four values identify most problems. Attach a minimal request body and response with secrets removed.

## License

By contributing you agree that your contribution is licensed under the repository's MIT license.
