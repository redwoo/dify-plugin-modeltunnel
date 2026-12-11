# ModelTunnel for Dify

**Author:** modeltunnel · **Type:** model provider · **Source:** https://github.com/redwoo/dify-plugin-modeltunnel

ModelTunnel gives you Claude, GPT, Gemini, DeepSeek, GLM and other frontier models behind one API key. This plugin adds ModelTunnel as a model provider in Dify, so you can pick those models in chatflows, workflows and agents.

What works:

- Chat, with streamed replies
- Tools (function calling) in agents and workflows
- Pictures as input, on models that can read them
- 20 popular models ready to pick, plus any other chat model on ModelTunnel by its exact ID

## Setup

1. Sign in at [modeltunnel.ai](https://modeltunnel.ai) and add credit under **Top up**.
2. Create an API key at [modeltunnel.ai/api](https://modeltunnel.ai/api). It starts with `sk-mt-` and is shown once, so copy it.
3. In Dify, open **Settings → Model Provider**, find **ModelTunnel** and click **Setup**.
4. Paste the key and save. Dify checks the key by reading your balance, which costs nothing.

## Usage

Pick a ModelTunnel model in any LLM node, agent or chat app, like any other model in Dify.

To use a model that is not in the list, click **Add Model** on the ModelTunnel card and fill in:

| Field | What to enter |
| --- | --- |
| Model name | The exact ID from [modeltunnel.ai/models](https://modeltunnel.ai/models), for example `claude-sonnet-5-5` |
| API key | Your `sk-mt-` key |
| Context size (tokens) | The context length shown on the model's page |
| Longest reply (tokens) | The most the model may write in one reply |
| Can it read pictures? | Yes if the model's page lists image input |
| Can it use tools? | Yes if the model's page says it supports tools |

Dify checks that the name exists in ModelTunnel's public catalogue before saving. This check is free. `auto` is also accepted for ModelTunnel's automatic routing.

## Costs

Dify does not show ModelTunnel prices. Each call is billed at ModelTunnel's listed price; see current prices at [modeltunnel.ai/models](https://modeltunnel.ai/models) and your usage under the ModelTunnel dashboard.

## Connection requirements

- Your Dify server must be able to reach `https://modeltunnel.ai` over HTTPS (port 443). This is the only address the plugin connects to.
- Needs Dify 1.0.0 or later, on Dify Cloud or self-hosted.

## When something goes wrong

| If Dify says | What to do |
| --- | --- |
| ModelTunnel did not accept this API key | Create a new key at [modeltunnel.ai/api](https://modeltunnel.ai/api) and paste it again. |
| Your ModelTunnel balance is too low | Add credit at [modeltunnel.ai/topup](https://modeltunnel.ai/topup). |
| ModelTunnel has no chat model called ... | Copy the exact ID from [modeltunnel.ai/models](https://modeltunnel.ai/models). |
| The model can't be served right now | Try again shortly, or pick another model. |

## Privacy

The plugin sends your key, prompts, pictures and tool definitions to ModelTunnel so it can answer. See [PRIVACY.md](PRIVACY.md) and [modeltunnel.ai/privacy](https://modeltunnel.ai/privacy).

## Support

- Email: support@modeltunnel.ai
- Issues and source: https://github.com/redwoo/dify-plugin-modeltunnel
- Docs: [modeltunnel.ai/docs](https://modeltunnel.ai/docs)

## Build and check (for contributors)

The plugin source is in `modeltunnel/`. Build the package with the official
[`dify` tool](https://github.com/langgenius/dify-plugin-daemon/releases):

```sh
dify plugin package ./modeltunnel -o modeltunnel-0.0.1.difypkg
```

`check_plugin.py` loads the plugin the way Dify does and runs offline checks plus
a free public-catalogue check. With `MODELTUNNEL_KEY_FILE` pointing at a file that
holds a key it also runs a free key check and one tiny chat call.

The plugin structure follows MartLLM's MIT-licensed Dify provider, adapted for
ModelTunnel's API, model IDs and error messages. See `LICENSE`.
