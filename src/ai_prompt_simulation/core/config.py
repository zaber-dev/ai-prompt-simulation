"""Configuration and file I/O helpers for CLI and API usage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from ai_prompt_simulation.core.models import PromptCase, SimulationConfig


def load_config(path: str | Path | None) -> SimulationConfig:
    """Load YAML config into a validated SimulationConfig object."""
    if path is None:
        return SimulationConfig()

    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if data is None:
        return SimulationConfig()
    if not isinstance(data, dict):
        raise ValueError("config file must define a mapping at root")

    return SimulationConfig.model_validate(data)


def load_cases(path: str | Path) -> list[PromptCase]:
    """Load benchmark prompt cases from YAML or JSON file."""
    path_obj = Path(path)
    raw_text = path_obj.read_text(encoding="utf-8")

    data: Any
    if path_obj.suffix.lower() == ".json":
        data = json.loads(raw_text)
    else:
        data = yaml.safe_load(raw_text)

    if not isinstance(data, list):
        raise ValueError("cases file must contain a list")

    return [PromptCase.model_validate(item) for item in data]


def save_json(payload: Any, output_path: str | Path) -> None:
    """Persist JSON payload with stable formatting."""
    serialized = json.dumps(payload, indent=2, sort_keys=True)
    Path(output_path).write_text(serialized + "\n", encoding="utf-8")
