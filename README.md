# ModelTunnel for Dify

A Dify model provider plugin for [ModelTunnel](https://modeltunnel.ai): one API key for Claude, GPT, Gemini, DeepSeek, GLM and other frontier models.

The plugin source is in [`modeltunnel/`](modeltunnel/). It is built with the official Dify plugin SDK (`dify_plugin==0.10.2`) and targets Dify 1.0.0 or later.

## What it does

- Adds ModelTunnel as a model provider in Dify.
- Ships 20 ready-to-pick chat models.
- Supports custom model IDs from ModelTunnel's catalogue.
- Supports streamed chat, function calling and vision where the model does.
- Validates the API key by reading the free balance endpoint.
- Validates custom model names against ModelTunnel's public model catalogue.

## Marketplace status

Submitted for review in [`langgenius/dify-plugins#4248`](https://github.com/langgenius/dify-plugins/pull/4248). Until it is merged, install the `.difypkg` from the [v0.0.1 release](https://github.com/redwoo/dify-plugin-modeltunnel/releases/tag/v0.0.1) or build it locally.

## Install in Dify

1. Build or download `modeltunnel-0.0.1.difypkg`.
2. In Dify, open **Settings → Model Provider → Install from local package** (or upload it in the plugin manager).
3. Find **ModelTunnel**, click **Setup**, and paste a `sk-mt-` API key.
4. Pick a ModelTunnel model in any LLM node, agent or chat app.

For Dify Marketplace submission, upload the `.difypkg` in the Dify plugin developer console and point the listing at this repository.

## Build

```sh
python3.12 -m venv .venv
.venv/bin/pip install 'dify_plugin==0.10.2' pyyaml
.venv/bin/python check_plugin.py
dify plugin package ./modeltunnel -o modeltunnel-0.0.1.difypkg
```

Download the `dify` CLI for macOS arm64 from the [dify-plugin-daemon releases](https://github.com/langgenius/dify-plugin-daemon/releases).

## Regenerate the model list

The 20 predefined models live in `modeltunnel/models/llm/`. To refresh them from ModelTunnel's public catalogue:

```sh
.venv/bin/python scripts/generate_models.py
```

Edit `CURATED_IDS` in that script to change which models appear by default.

## Check

`check_plugin.py` loads the manifest, provider and model classes the way the Dify runtime does, then checks:

- all 20 predefined model files load;
- model metadata matches `https://modeltunnel.ai/v1/models`;
- error responses become plain-words Dify errors;
- the public model catalogue is reachable;
- an invalid key is refused without echoing the key.

With `MODELTUNNEL_KEY_FILE` set to a file containing a real key, it also validates the key and runs one tiny chat call. That call is billed by ModelTunnel.

## Layout

```text
modeltunnel/
  manifest.yaml
  main.py
  provider/
    modeltunnel.yaml
    modeltunnel.py
  models/llm/
    _position.yaml
    *.yaml
    llm.py
  _assets/icon.svg
scripts/generate_models.py
check_plugin.py
```

## Attribution

The provider structure and error-handling pattern are adapted from MartLLM's MIT-licensed Dify plugin (`al-global-tech/dify-plugin-uberllm`), rewritten for ModelTunnel's API, model IDs and error format. See [`LICENSE`](LICENSE).
