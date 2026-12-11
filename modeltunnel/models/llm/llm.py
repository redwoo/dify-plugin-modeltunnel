import json
import re
from collections.abc import Generator
from typing import Optional, Union

import requests
from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities.model import AIModelEntity, ModelFeature
from dify_plugin.entities.model.llm import LLMResult
from dify_plugin.entities.model.message import PromptMessage, PromptMessageTool
from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

API_BASE = "https://modeltunnel.ai/v1"
KEYS_URL = "https://modeltunnel.ai/api"
TOPUP_URL = "https://modeltunnel.ai/topup"
MODELS_URL = "https://modeltunnel.ai/models"
TIMEOUT = (10, 30)

# The SDK raises InvokeError("API request failed with status code <n>: <body>")
# for any non-200 answer. We read the status and ModelTunnel's message back out.
_SDK_ERROR = re.compile(r"status code (\d{3}): (.*)", re.DOTALL)

# ModelTunnel exposes chat, image, video, audio and embedding models in the same
# public catalogue. These markers keep the model picker and custom-model check
# from offering a model that cannot answer a chat completion.
_NON_CHAT_MARKERS = (
    "image",
    "imagen",
    "nano-banana",
    "veo",
    "lyria",
    "tts",
    "transcribe",
    "whisper",
    "embedding",
    "seedream",
    "seedance",
    "happywan",
    "mai-image",
    "hyper3d",
    "hitem3d",
    "seededit",
    "realtime",
    "audio",
    "translation",
    "-live",
    "live-",
)


def _error_message(response_text: str) -> str:
    """ModelTunnel answers errors as {"error": {"message": ...}}."""
    try:
        err = json.loads(response_text).get("error")
        if isinstance(err, dict):
            return str(err.get("message") or "")
        return str(err or "")
    except (ValueError, AttributeError):
        return response_text.strip()[:300]


def plain_error(status: int, response_text: str, model: str = "") -> InvokeError:
    """Turn a ModelTunnel error answer into a Dify error with a plain-words message."""
    message = _error_message(response_text)
    lowered = message.lower()
    if status in (401, 403):
        return InvokeAuthorizationError(
            f"ModelTunnel did not accept this API key. Create a key at {KEYS_URL} and paste it again."
        )
    if status == 402 or "insufficient" in lowered or "balance" in lowered or "credit" in lowered:
        return InvokeBadRequestError(
            f"Your ModelTunnel balance is too low for this request. Add credit at {TOPUP_URL}."
        )
    if status == 404 or "model" in lowered and ("not found" in lowered or "unknown" in lowered):
        name = f"'{model}'" if model else "that name"
        return InvokeBadRequestError(
            f"ModelTunnel has no chat model called {name}. Copy the exact ID from {MODELS_URL}."
        )
    if status == 429:
        return InvokeRateLimitError(
            "Too many requests on this ModelTunnel key right now. Wait a moment and try again."
        )
    if status >= 500:
        return InvokeServerUnavailableError(
            message or "ModelTunnel could not answer right now. Try again in a moment."
        )
    return InvokeBadRequestError(message or f"ModelTunnel refused the request (error {status}).")


def _public_models() -> dict[str, dict]:
    """The public model catalogue, keyed by model id. No key and no charge."""
    try:
        resp = requests.get(f"{API_BASE}/models", timeout=TIMEOUT)
    except requests.RequestException:
        raise CredentialsValidateFailedError(
            "Could not reach ModelTunnel. Check that this Dify server can open https://modeltunnel.ai."
        ) from None
    if resp.status_code != 200:
        raise CredentialsValidateFailedError(
            f"ModelTunnel returned an error while listing models (HTTP {resp.status_code})."
        )
    data = (resp.json() or {}).get("data") or []
    return {item.get("id", ""): item for item in data if item.get("id")}


def _is_chat_model(model_id: str, name: str = "") -> bool:
    text = f"{model_id} {name}".lower()
    return not any(marker in text for marker in _NON_CHAT_MARKERS)


def check_key(api_key: str) -> None:
    """Free check that the key works: reads the balance, spends nothing."""
    if not api_key:
        raise CredentialsValidateFailedError(
            f"Paste your ModelTunnel API key. Get one at {KEYS_URL}."
        )
    try:
        resp = requests.get(
            f"{API_BASE}/balance",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=TIMEOUT,
        )
    except requests.RequestException:
        raise CredentialsValidateFailedError(
            "Could not reach ModelTunnel. Check that this Dify server can open https://modeltunnel.ai."
        ) from None
    if resp.status_code != 200:
        raise CredentialsValidateFailedError(str(plain_error(resp.status_code, resp.text)))


def check_model(model: str) -> None:
    """Free check that the name is a chat model in ModelTunnel's public catalogue."""
    model = model.strip()
    if model == "auto":
        return
    models = _public_models()
    if model in models:
        item = models[model]
        if _is_chat_model(model, str(item.get("name") or "")):
            return
    else:
        by_name = {
            str(item.get("name") or "").lower(): item
            for item in models.values()
            if item.get("name")
        }
        item = by_name.get(model.lower())
        if item and _is_chat_model(str(item.get("id") or ""), str(item.get("name") or "")):
            return
    raise CredentialsValidateFailedError(
        f"ModelTunnel has no chat model called '{model}'. Copy the exact ID from {MODELS_URL}."
    )


class ModelTunnelLargeLanguageModel(OAICompatLargeLanguageModel):
    def _update_credential(self, model: str, credentials: dict) -> None:
        credentials["endpoint_url"] = API_BASE
        credentials["mode"] = "chat"  # ModelTunnel serves chat completions here
        schema = self.get_model_schema(model, credentials)
        if schema and {ModelFeature.TOOL_CALL, ModelFeature.MULTI_TOOL_CALL} & set(
            schema.features or []
        ):
            credentials["function_calling_type"] = "tool_call"

    def get_customizable_model_schema(self, model: str, credentials: dict) -> AIModelEntity:
        credentials["mode"] = "chat"
        return super().get_customizable_model_schema(model, credentials)

    def validate_credentials(self, model: str, credentials: dict) -> None:
        check_key(credentials.get("api_key", ""))
        check_model(model)

    def _transform_invoke_error(self, error: Exception) -> InvokeError:
        # Our errors already carry a plain-words message and the right type.
        if isinstance(error, InvokeError):
            return error
        return super()._transform_invoke_error(error)

    def _generate(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: Optional[list[PromptMessageTool]] = None,
        stop: Optional[list[str]] = None,
        stream: bool = True,
        user: Optional[str] = None,
    ) -> Union[LLMResult, Generator]:
        self._update_credential(model, credentials)
        try:
            return super()._generate(
                model, credentials, prompt_messages, model_parameters, tools, stop, stream, user
            )
        except InvokeError as ex:
            match = _SDK_ERROR.search(str(ex))
            if not match:
                raise
            raise plain_error(int(match.group(1)), match.group(2), model) from None

    def get_num_tokens(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        tools: Optional[list[PromptMessageTool]] = None,
    ) -> int:
        self._update_credential(model, credentials)
        return super().get_num_tokens(model, credentials, prompt_messages, tools)
