#!/usr/bin/env python3
"""Generate tokscale's custom-pricing.json from the IAS Databricks AI Gateway
catalog, so tokscale's cost totals for databricks-fmapi/databricks-anthropic/
databricks-gemini usage reflect the real gateway rate card instead of a
fuzzy public OpenRouter/LiteLLM guess for the underlying model name.

Re-run whenever llm-installers/shared/models.json is regenerated.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

# Override with LLM_MODELS_CATALOG when dev-scripts is checked out elsewhere.
CATALOG_PATH = Path(
    os.environ.get(
        "LLM_MODELS_CATALOG",
        str(Path.home() / "Documents/Projects/GitHub/IAS/dev-scripts/llm-installers/shared/models.json"),
    )
).expanduser()
OVERRIDE_PATH = Path.home() / ".config" / "tokscale" / "custom-pricing.json"


def per_token(per_mtok: float) -> float:
    return per_mtok / 1_000_000


def main() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    models: dict[str, dict[str, float]] = {}
    for provider in catalog.get("providers", {}).values():
        for model in provider.get("models", []):
            cost = model.get("cost")
            if not isinstance(cost, dict):
                continue
            entry: dict[str, float] = {}
            if "input" in cost:
                entry["input_cost_per_token"] = per_token(cost["input"])
            if "output" in cost:
                entry["output_cost_per_token"] = per_token(cost["output"])
            if "cacheRead" in cost:
                entry["cache_read_input_token_cost"] = per_token(cost["cacheRead"])
            if "cacheWrite" in cost:
                entry["cache_creation_input_token_cost"] = per_token(cost["cacheWrite"])
            if entry:
                models[model["id"]] = entry

    existing = {}
    if OVERRIDE_PATH.exists():
        existing = json.loads(OVERRIDE_PATH.read_text(encoding="utf-8"))
    merged_models = {**existing.get("models", {}), **models}
    OVERRIDE_PATH.parent.mkdir(parents=True, exist_ok=True)
    OVERRIDE_PATH.write_text(json.dumps({"models": merged_models}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(models)} model price overrides to {OVERRIDE_PATH}")


if __name__ == "__main__":
    main()
