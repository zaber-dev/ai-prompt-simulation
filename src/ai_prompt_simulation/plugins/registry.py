"""Registry for user-provided evaluators and benchmark scenarios."""

from __future__ import annotations

from collections.abc import Callable

from ai_prompt_simulation.core.models import PromptCase
from ai_prompt_simulation.scoring.pipeline import Evaluator

ScenarioFactory = Callable[[], list[PromptCase]]


class PluginRegistry:
    """Keeps runtime-registered evaluators and scenario factories."""

    def __init__(self) -> None:
        self.evaluators: dict[str, Evaluator] = {}
        self.scenarios: dict[str, ScenarioFactory] = {}

    def register_evaluator(self, name: str, evaluator: Evaluator) -> None:
        self.evaluators[name] = evaluator

    def register_scenario(self, name: str, factory: ScenarioFactory) -> None:
        self.scenarios[name] = factory

    def load_scenario(self, name: str) -> list[PromptCase]:
        if name not in self.scenarios:
            raise KeyError(f"scenario '{name}' is not registered")
        return self.scenarios[name]()
