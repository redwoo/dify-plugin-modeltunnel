"""Generate the predefined Dify model YAML files from ModelTunnel's public catalogue.

Run from the repository root:

    .venv/bin/python scripts/generate_models.py

The catalogue is public (no key, no charge). Edit CURATED_IDS to change the
models that appear in Dify out of the box.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "modeltunnel" / "models" / "llm"
CATALOGUE_URL = "https://modeltunnel.ai/v1/models"

# Flagship and value chat models, in the order Dify should show them.
CURATED_IDS = [
    "claude-sonnet-5-5",
    "claude-opus-5-5",
    "claude-haiku-5-5",
    "claude-fable-5-2",
    "gemini-4-neon",
    "gemini-4-argon",
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemma-4-26b-a4b-it-maas",
    "gpt-6.1-sol",
    "gpt-6.1-terra",
    "gpt-6-luna",
    "gpt-6-astra",
    "gpt-5.3-codex",
    "deepseek-v4-1-flash-261017",
    "deepseek-v4-1-flash-economy-261017",
    "deepseek-v4-pro-ga-260813",
    "glm-5-3-260828",
    "seed-2-0-pro-260328",
]

OPENAI_PENALTIES = {"OpenAI"}


def load_catalogue() -> dict[str, dict]:
    resp = requests.get(CATALOGUE_URL, timeout=30)
    resp.raise_for_status()
    payload = resp.json()
    return {item["id"]: item for item in payload.get("data", [])}


def model_yaml(model_id: str, item: dict) -> dict:
    capabilities = item.get("capabilities") or {}
    tools = bool(capabilities.get("function_calling"))
    vision = bool(capabilities.get("vision"))

    features = ["agent-thought"]
    if tools:
        features += ["tool-call", "multi-tool-call", "stream-tool-call"]
    if vision:
        features.append("vision")

    parameter_rules = [
        {
            "name": "temperature",
            "use_template": "temperature",
            "default": 1,
            "min": 0,
            # Anthropic accepts 0..1; the other providers accept 0..2.
            "max": 1 if item.get("owned_by") == "Anthropic" else 2,
        },
        {"name": "top_p", "use_template": "top_p"},
    ]
    if item.get("owned_by") in OPENAI_PENALTIES:
        parameter_rules += [
            {"name": "presence_penalty", "use_template": "presence_penalty"},
            {"name": "frequency_penalty", "use_template": "frequency_penalty"},
        ]
    parameter_rules.append(
        {
            "name": "max_tokens",
            "use_template": "max_tokens",
            "default": 4096,
            "min": 1,
            "max": 8192,
        }
    )

    return {
        "model": model_id,
        "label": {"en_US": item.get("name") or model_id},
        "model_type": "llm",
        "features": features,
        "model_properties": {
            "mode": "chat",
            "context_size": int(item.get("context_length") or 128000),
        },
        "parameter_rules": parameter_rules,
    }


def main() -> int:
    catalogue = load_catalogue()
    missing = [model_id for model_id in CURATED_IDS if model_id not in catalogue]
    if missing:
        print("Missing from catalogue: " + ", ".join(missing), file=sys.stderr)
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    for path in OUT.glob("*.yaml"):
        if path.name != "_position.yaml":
            path.unlink()

    for model_id in CURATED_IDS:
        item = catalogue[model_id]
        item["id"] = model_id
        data = model_yaml(model_id, item)
        filename = model_id.replace("/", "-").replace(".", "-") + ".yaml"
        (OUT / filename).write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000),
            encoding="utf-8",
        )

    (OUT / "_position.yaml").write_text(
        yaml.safe_dump(CURATED_IDS, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    print(f"wrote {len(CURATED_IDS)} model files to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
