<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/opengateway-wordmark-dark.png">
    <img src="assets/opengateway-wordmark.png" alt="OpenGateway" width="420">
  </picture>
</p>

<p align="center">
  One API key and one base URL for the models in the OpenGateway catalog.
</p>

<p align="center">
  <a href="https://opengateway.ai/docs"><img src="https://img.shields.io/badge/docs-opengateway.ai-blue" alt="Docs"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/base%20url-apis.opengateway.ai%2Fv1-lightgrey" alt="Base URL: https://apis.opengateway.ai/v1">
</p>

<p align="center">
  <a href="https://opengateway.ai">Website</a> ·
  <a href="https://opengateway.ai/models">Models</a> ·
  <a href="https://github.com/sionic-ai/opengateway/issues">Issues</a>
</p>

# OpenGateway Skills

A collection of [Agent Skills](https://agentskills.io/home) for building with [OpenGateway](https://opengateway.ai). Each skill gives a coding agent the request shapes, model ID rules, endpoints, and error behavior it needs to call OpenGateway correctly instead of guessing from memory.

## Supported model makers

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/models/openai-dark.svg"><img src="assets/models/openai.svg" alt="OpenAI" height="36"></picture>
  &nbsp;&nbsp;
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/models/anthropic-dark.svg"><img src="assets/models/anthropic.svg" alt="Anthropic" height="36"></picture>
  &nbsp;&nbsp;
  <img src="assets/models/gemini.svg" alt="Google Gemini" height="36">
  &nbsp;&nbsp;
  <img src="assets/models/deepseek.svg" alt="DeepSeek" height="36">
  &nbsp;&nbsp;
  <img src="assets/models/qwen.svg" alt="Qwen" height="36">
  &nbsp;&nbsp;
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/models/kimi-dark.svg"><img src="assets/models/kimi.svg" alt="Kimi" height="36"></picture>
  &nbsp;&nbsp;
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/models/zai-dark.svg"><img src="assets/models/zai.svg" alt="Z.ai" height="36"></picture>
  &nbsp;&nbsp;
  <img src="assets/models/minimax.svg" alt="MiniMax" height="36">
  &nbsp;&nbsp;
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/models/xai-dark.svg"><img src="assets/models/xai.svg" alt="xAI" height="36"></picture>
</p>

The catalog also includes models from Amazon and Sionic AI. It is the authoritative list, and it changes; `GET /v1/models` is the current one. Brand marks are from [lobe-icons](https://github.com/lobehub/lobe-icons) (MIT) and are the property of their owners; see [assets/models/SOURCE.md](assets/models/SOURCE.md).

## Installing

These skills work with any agent that supports the Agent Skills standard, including Claude Code, Cursor, OpenCode, OpenAI Codex, and Pi.

For agents that support plugins, installing through the plugin system is recommended because skills update with the marketplace.

### Claude Code

```
/plugin marketplace add sionic-ai/opengateway
/plugin install opengateway@opengateway
```

### Cursor

Add via **Settings > Rules > Add Rule > Remote Rule (Github)** with `sionic-ai/opengateway`.

### OpenCode

```bash
git clone https://github.com/sionic-ai/opengateway.git /tmp/opengateway-skills
cp -r /tmp/opengateway-skills/skills/* ~/.config/opencode/skills/
rm -rf /tmp/opengateway-skills
```

### GitHub CLI (`gh skill`)

Works with Claude Code, Cursor, OpenCode, Codex, Gemini CLI, Windsurf, and [many more agents](https://cli.github.com/manual/gh_skill_install). Requires [GitHub CLI](https://cli.github.com/) v2.90.0 or later.

Install all OpenGateway skills:

```bash
gh skill install sionic-ai/opengateway
```

#### Installing a single skill

Pass the skill name as the second argument.

```bash
gh skill install sionic-ai/opengateway opengateway-api
```

By default skills install at project scope (inside the current git repo). To make a skill available across every project for your current agent, add `--scope user`:

```bash
gh skill install sionic-ai/opengateway opengateway-api --scope user
```

To target a specific agent, add `--agent` (for example `--agent claude-code`, `--agent cursor`). See the [flag reference](https://cli.github.com/manual/gh_skill_install).

## Skills

Skills are contextual and load based on the conversation. When a request matches a skill's triggers, the agent loads the relevant reference before writing code.

| Skill | Useful for |
|-------|------------|
| [opengateway-api](skills/opengateway-api/SKILL.md) | Calling the data plane: Chat Completions, Responses, Anthropic Messages, images, streaming, tool calling, prompt caching, model IDs, fallbacks, and error handling |
| [opengateway-migrate-from-openrouter](skills/opengateway-migrate-from-openrouter/SKILL.md) | Moving an existing OpenRouter integration to OpenGateway: base URL and path changes, model ID differences, unsupported OpenRouter-only features, and what to use instead |
| [opengateway-ultrafast-eco](skills/opengateway-ultrafast-eco/SKILL.md) | Choosing between UltraFast (`-ultrafast`) and Eco (`-eco`) IDs by who is waiting, sizing per-model concurrency, retrying `429 concurrency_limit_exceeded` and `529 overloaded` with `Retry-After`, and the 256K input-price band |
| [opengateway-decisions](skills/opengateway-decisions/SKILL.md) | Asking typed questions and getting probabilities back instead of generated text: `noul`, `choice`, and `score` questions, question design, image input with `jev-omni`, and gating thresholds in code |

## Quickstart

Create a key in the [dashboard](https://opengateway.ai/dashboard) under **API Keys**, then export it:

```bash
export OPENGATEWAY_API_KEY="YOUR_API_KEY"
```

Model IDs use the `creator/model` form, for example `openai/gpt-5-mini`, `anthropic/claude-sonnet-4-6`, or `sionic-ai/decider-4b`. Send the exact `id` returned by `GET /v1/models`.

<details open>
<summary><b>curl</b></summary>

```bash
curl https://apis.opengateway.ai/v1/chat/completions \
  -H "Authorization: Bearer $OPENGATEWAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openai/gpt-5-mini",
    "messages": [{"role": "user", "content": "Say hello in one sentence."}]
  }'
```

</details>

<details>
<summary><b>Python</b> (openai SDK)</summary>

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["OPENGATEWAY_API_KEY"],
    base_url="https://apis.opengateway.ai/v1",
)

response = client.chat.completions.create(
    model="openai/gpt-5-mini",
    messages=[{"role": "user", "content": "Say hello in one sentence."}],
)
print(response.choices[0].message.content)
```

</details>

<details>
<summary><b>TypeScript</b> (openai SDK)</summary>

```ts
import OpenAI from "openai";

const client = new OpenAI({
  apiKey: process.env.OPENGATEWAY_API_KEY,
  baseURL: "https://apis.opengateway.ai/v1",
});

const response = await client.chat.completions.create({
  model: "openai/gpt-5-mini",
  messages: [{ role: "user", content: "Say hello in one sentence." }],
});
console.log(response.choices[0].message.content);
```

</details>

Anthropic-format and decision requests use a different SDK or plain HTTP. See [opengateway-api](skills/opengateway-api/SKILL.md) and [opengateway-decisions](skills/opengateway-decisions/SKILL.md).

## Environment

Requests read `OPENGATEWAY_API_KEY`. `GET /v1/models` is public and needs no key. Keys can be restricted to an allowlist of models, so a restricted key sees only the models it may call.

The skills contain no scripts and make no network calls on their own; they are reference material for the agent.

## Resources

- [OpenGateway documentation](https://opengateway.ai/docs)
- [Model catalog](https://opengateway.ai/models)
- [API reference](https://opengateway.ai/docs/reference/guides/overview)
- [Issues](https://github.com/sionic-ai/opengateway/issues)

## License

MIT. See [LICENSE](LICENSE).
