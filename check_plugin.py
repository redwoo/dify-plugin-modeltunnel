"""Check the ModelTunnel Dify plugin. Not shipped in the .difypkg.

Loads the plugin the way the Dify runtime does (manifest, provider and model
YAML, Python classes), then runs offline checks and a free public-catalogue
check. With MODELTUNNEL_KEY_FILE set to a file holding a sk-mt- key, it also
runs a free key check and one tiny chat call.

    .venv/bin/python check_plugin.py
    MODELTUNNEL_KEY_FILE=~/mt_key .venv/bin/python check_plugin.py
"""

import os
import sys
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent / "modeltunnel"
os.chdir(PLUGIN_DIR)
sys.path.insert(0, str(PLUGIN_DIR))

from dify_plugin.config.config import DifyPluginEnv  # noqa: E402
from dify_plugin.core.plugin_registration import PluginRegistration  # noqa: E402
from dify_plugin.entities.model import ModelFeature, ModelPropertyKey, ModelType  # noqa: E402
from dify_plugin.entities.model.message import UserPromptMessage  # noqa: E402
from dify_plugin.errors.model import (  # noqa: E402
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

from models.llm.llm import check_model, plain_error  # noqa: E402

# --- offline -----------------------------------------------------------------
reg = PluginRegistration(DifyPluginEnv())
provider = reg.get_model_provider_instance("modeltunnel")
assert provider is not None, "provider did not load"
llm = reg.get_model_instance("modeltunnel", ModelType.LLM)
assert llm is not None, "LLM model class did not load"

schemas = {m.model: m for m in llm.predefined_models()}
assert len(schemas) == 20, f"expected 20 predefined models, got {len(schemas)}"
sonnet = schemas["claude-sonnet-5-5"]
assert ModelFeature.VISION in sonnet.features and ModelFeature.MULTI_TOOL_CALL in sonnet.features
assert all(r.name != "temperature" or r.max == 1 for r in sonnet.parameter_rules)
assert all(r.name != "max_tokens" or r.max == 8192 for r in sonnet.parameter_rules)

custom = llm.get_customizable_model_schema(
    "custom-chat-model",
    {
        "context_size": "128000",
        "max_tokens_to_sample": "4096",
        "vision_support": "support",
        "function_calling_type": "tool_call",
    },
)
assert custom.model_properties.get(ModelPropertyKey.CONTEXT_SIZE) == 128000
assert ModelFeature.VISION in custom.features
assert ModelFeature.MULTI_TOOL_CALL in custom.features

body = '{"error":{"message":"%s"}}'
assert isinstance(plain_error(401, body % "Invalid API key."), InvokeAuthorizationError)
assert "balance is too low" in str(plain_error(402, body % "Insufficient balance."))
assert "balance is too low" in str(plain_error(400, body % "insufficient credits"))
assert "no chat model called 'x/y'" in str(plain_error(404, body % "model not found", "x/y"))
assert isinstance(plain_error(429, body % "rate limited"), InvokeRateLimitError)
assert isinstance(plain_error(503, body % "upstream unavailable"), InvokeServerUnavailableError)
assert str(plain_error(503, body % "upstream unavailable")) == "upstream unavailable"
assert isinstance(plain_error(400, "not json"), InvokeBadRequestError)
print("offline: OK (plugin loads, 20 models, error messages)")

# --- free public-catalogue check ---------------------------------------------
check_model("auto")
for bad in ("gpt-image-2", "veo-3.1-generate-001", "not-a-model"):
    try:
        check_model(bad)
        raise AssertionError(f"{bad} was accepted as a chat model")
    except CredentialsValidateFailedError:
        pass
print("catalogue: OK (auto accepted, image/video/unknown refused)")

try:
    import requests

    resp = requests.get("https://modeltunnel.ai/v1/models", timeout=30)
    resp.raise_for_status()
    public = {m["id"]: m for m in resp.json()["data"]}
except Exception as e:  # offline: nothing to compare with
    print(f"public list: skipped ({type(e).__name__})")
else:
    wrong = {}
    for name, model in schemas.items():
        live = public.get(name)
        if not live:
            wrong[name] = ["not in the public model list"]
            continue
        problems = []
        ctx = model.model_properties.get(ModelPropertyKey.CONTEXT_SIZE)
        if live.get("context_length") and ctx != live["context_length"]:
            problems.append(f"context {ctx}, list {live['context_length']}")
        caps = live.get("capabilities") or {}
        if (ModelFeature.VISION in (model.features or [])) != bool(caps.get("vision")):
            problems.append("vision differs")
        if (ModelFeature.TOOL_CALL in (model.features or [])) != bool(caps.get("function_calling")):
            problems.append("tools differ")
        if problems:
            wrong[name] = problems
    assert not wrong, "model files differ from https://modeltunnel.ai/v1/models: " + "; ".join(
        f"{name}: {', '.join(items)}" for name, items in sorted(wrong.items())
    )
    print(f"public list: OK ({len(schemas)} model files match https://modeltunnel.ai/v1/models)")

# --- free invalid-key check ---------------------------------------------------
bad_key = "sk-mt-" + "0" * 32
try:
    provider.validate_provider_credentials({"api_key": bad_key})
    raise AssertionError("a wrong key was accepted")
except CredentialsValidateFailedError as e:
    assert "did not accept this API key" in str(e) and bad_key not in str(e)
print("live: invalid key refused in plain words OK")

# --- live with a real key -----------------------------------------------------
key_file = os.environ.get("MODELTUNNEL_KEY_FILE")
if not key_file:
    print("live chat: skipped (set MODELTUNNEL_KEY_FILE)")
    sys.exit(0)
key = Path(key_file).expanduser().read_text().strip()

provider.validate_provider_credentials({"api_key": key})
llm.validate_credentials("claude-sonnet-5-5", {"api_key": key})
for bad in ("gpt-image-2", "not-a-model"):
    try:
        llm.validate_credentials(bad, {"api_key": key})
        raise AssertionError(f"{bad} was accepted")
    except CredentialsValidateFailedError:
        pass
print("live: key and model checks OK")

msgs = [UserPromptMessage(content="Reply with the single word: pong")]
params = {"max_tokens": 256, "temperature": 0}


def run(stream: bool) -> tuple[str, int, object]:
    chunks = list(
        llm.invoke(
            "claude-haiku-5-5",
            {"api_key": key},
            msgs,
            dict(params),
            stream=stream,
            user="check",
        )
    )
    text = "".join(
        c.delta.message.content or ""
        for c in chunks
        if isinstance(c.delta.message.content, str)
    )
    assert text.strip(), f"empty reply (stream={stream})"
    return text.strip(), len(chunks), chunks[-1].delta.usage


for stream in (False, True):
    text, n, usage = run(stream)
    kind = "streamed" if stream else "non-streamed"
    print(f"live: {kind} OK -> {text!r} in {n} chunk(s) ({usage.prompt_tokens}+{usage.completion_tokens} tokens)")

try:
    list(
        llm.invoke(
            "claude-haiku-5-5",
            {"api_key": "sk-mt-" + "0" * 32},
            msgs,
            dict(params),
            stream=False,
        )
    )
    raise AssertionError("a wrong key was accepted on chat")
except InvokeAuthorizationError as e:
    assert "did not accept this API key" in str(e)
print("live: wrong key on chat -> plain-words error OK")
