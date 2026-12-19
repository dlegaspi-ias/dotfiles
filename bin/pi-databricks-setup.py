#!/usr/bin/env python3
"""Minimal, no-bloat setup: point Pi's models.json at the IAS Databricks AI
Gateway using only the already-installed Databricks CLI + jq (no uv, no
plugin marketplace, no gh auth, no Claude/Cursor/VSCode side effects).

Run it again any time the shared catalog is regenerated, or when you switch
Databricks profile/workspace.

Usage:
    python3 ~/bin/pi-databricks-setup.py [--profile claude] [--workspace-url https://...]
"""
from __future__ import annotations

import argparse
import configparser
import json
import os
import shutil
import sys
from pathlib import Path

# Override with LLM_MODELS_CATALOG when dev-scripts is checked out elsewhere.
CATALOG_PATH = Path(
    os.environ.get(
        "LLM_MODELS_CATALOG",
        str(Path.home() / "Documents/Projects/GitHub/IAS/dev-scripts/llm-installers/shared/models.json"),
    )
).expanduser()
PI_AGENT_DIR = Path.home() / ".pi" / "agent"
MODELS_JSON = PI_AGENT_DIR / "models.json"
HELPER_PATH = PI_AGENT_DIR / "databricks-token-helper.sh"
DATABRICKSCFG = Path.home() / ".databrickscfg"

MANAGED_PROVIDER_KEYS = ("databricks-fmapi", "databricks-anthropic", "databricks-gemini")
DEFAULT_PROVIDER = "databricks-fmapi"
DEFAULT_MODEL = "system.ai.glm-5-3-flash"


def die(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def host_for_profile(profile: str) -> str:
    config = configparser.RawConfigParser()
    config.read(DATABRICKSCFG, encoding="utf-8")
    if not config.has_section(profile):
        die(f"Profile {profile!r} not found in {DATABRICKSCFG}")
    host = config.get(profile, "host", fallback="").strip()
    if not host:
        die(f"Profile {profile!r} has no host in {DATABRICKSCFG}")
    return host.rstrip("/")


def normalise_cost(model: dict) -> dict:
    result = dict(model)
    cost = result.get("cost")
    if not isinstance(cost, dict):
        return result
    normalised = {k: v for k, v in cost.items() if k not in {"unit", "dbuRateUsd", "dbuPerMtok"}}
    if {"input", "output"}.issubset(normalised):
        normalised.setdefault("cacheRead", normalised["input"])
        normalised.setdefault("cacheWrite", normalised["input"])
        result["cost"] = normalised
    else:
        result.pop("cost", None)
    return result


def resolve_base_url(raw_catalog: dict, base_url: str, workspace_url: str) -> str:
    catalog_workspace = raw_catalog.get("_meta", {}).get("workspaceUrl", "") or raw_catalog.get(
        "workspaceUrl", ""
    )
    if catalog_workspace and base_url.startswith(catalog_workspace):
        return workspace_url + base_url[len(catalog_workspace):]
    return base_url


def write_helper(profile: str) -> None:
    PI_AGENT_DIR.mkdir(parents=True, exist_ok=True)
    script = f"""#!/bin/sh
set -eu
PROFILE="${{DATABRICKS_PROFILE:-{profile}}}"
exec databricks auth token --profile "$PROFILE" -o json | jq -r .access_token
"""
    HELPER_PATH.write_text(script, encoding="utf-8")
    HELPER_PATH.chmod(0o755)


def build_providers(catalog: dict, workspace_url: str) -> dict:
    providers = catalog.get("providers", {})
    fmapi = providers.get("databricks-fmapi")
    if fmapi is None:
        die("Catalog has no 'databricks-fmapi' provider")

    responses_models = []
    anthropic_models = []
    for model in fmapi["models"]:
        target = anthropic_models if model.get("api") == "anthropic-messages" else responses_models
        target.append(normalise_cost(model))

    rendered = {
        "databricks-fmapi": {
            "baseUrl": resolve_base_url(catalog, fmapi["baseUrl"], workspace_url),
            "api": fmapi["api"],
            "apiKey": f"!{HELPER_PATH}",
            "authHeader": True,
            "models": responses_models,
        }
    }
    anthropic_endpoint = (fmapi.get("endpoints") or {}).get("anthropic-messages")
    if anthropic_models and anthropic_endpoint:
        rendered["databricks-anthropic"] = {
            "baseUrl": resolve_base_url(catalog, anthropic_endpoint, workspace_url),
            "api": "anthropic-messages",
            "apiKey": f"!{HELPER_PATH}",
            "authHeader": True,
            "compat": {"supportsEagerToolInputStreaming": False},
            "models": anthropic_models,
        }

    gemini = providers.get("databricks-gemini")
    if gemini and gemini.get("models"):
        rendered["databricks-gemini"] = {
            "baseUrl": resolve_base_url(catalog, gemini["baseUrl"], workspace_url),
            "api": gemini["api"],
            "apiKey": f"!{HELPER_PATH}",
            "authHeader": True,
            "models": [normalise_cost(m) for m in gemini["models"]],
        }
    return rendered


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def merge_models_json(existing: dict, providers: dict) -> dict:
    raw_providers = existing.get("providers", {})
    retained = {k: v for k, v in raw_providers.items() if k not in MANAGED_PROVIDER_KEYS}
    return {**existing, "providers": {**retained, **providers}}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="claude", help="Databricks CLI profile (default: claude)")
    parser.add_argument("--workspace-url", default=None, help="Override workspace URL")
    args = parser.parse_args()

    if not shutil.which("databricks"):
        die("Databricks CLI not found on PATH (brew install databricks/tap/databricks)")
    if not shutil.which("jq"):
        die("jq not found on PATH (brew install jq)")
    if not CATALOG_PATH.exists():
        die(f"Shared catalog not found at {CATALOG_PATH}")

    workspace_url = args.workspace_url or host_for_profile(args.profile)
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    providers = build_providers(catalog, workspace_url)

    write_helper(args.profile)
    print(f"Wrote {HELPER_PATH}")

    existing_models = load_json(MODELS_JSON)
    merged = merge_models_json(existing_models, providers)
    MODELS_JSON.parent.mkdir(parents=True, exist_ok=True)
    MODELS_JSON.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {MODELS_JSON} ({', '.join(sorted(providers))})")

    total = sum(len(p["models"]) for p in providers.values())
    print(f"Profile: {args.profile}  Workspace: {workspace_url}  Models: {total}")
    print(f"Default model to try: --provider {DEFAULT_PROVIDER} --model {DEFAULT_MODEL}")


if __name__ == "__main__":
    main()
