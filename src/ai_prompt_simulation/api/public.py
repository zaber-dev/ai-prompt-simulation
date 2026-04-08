"""Public API facade for simulation and benchmarking operations."""

from __future__ import annotations

from typing import Any

from ai_prompt_simulation.core.models import (
    BenchmarkResult,
    PromptCase,
    SimulationConfig,
    SimulationResult,
)
from ai_prompt_simulation.engine.simulator import PromptSimulator
from ai_prompt_simulation.providers.factory import create_provider


def run_simulation(
    prompt: str,
    *,
    case_id: str = "case-1",
    task: str = "general",
    variables: dict[str, str] | None = None,
    config: SimulationConfig | None = None,
    provider_name: str = "mock",
    model: str | None = None,
    api_key: str | None = None,
) -> SimulationResult:
    """Run one prompt case through the simulator with configurable provider backend."""
    simulator = _build_simulator(provider_name=provider_name, model=model, api_key=api_key)
    case = PromptCase(id=case_id, prompt=prompt, task=task, variables=variables or {})
    return simulator.run_simulation(case=case, config=config)


def benchmark(
    cases: list[PromptCase | dict[str, Any]],
    *,
    name: str = "benchmark",
    config: SimulationConfig | None = None,
    provider_name: str = "mock",
    model: str | None = None,
    api_key: str | None = None,
) -> BenchmarkResult:
    """Run benchmark suite across cases and return aggregate result."""
    simulator = _build_simulator(provider_name=provider_name, model=model, api_key=api_key)
    normalized_cases = [
        item if isinstance(item, PromptCase) else PromptCase.model_validate(item) for item in cases
    ]
    return simulator.run_benchmark(name=name, cases=normalized_cases, config=config)


def compare_prompts(
    prompt_a: str,
    prompt_b: str,
    *,
    config: SimulationConfig | None = None,
    provider_name: str = "mock",
    model: str | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Compare two prompts and return side-by-side score outcomes."""
    result_a = run_simulation(
        prompt_a,
        case_id="prompt-a",
        config=config,
        provider_name=provider_name,
        model=model,
        api_key=api_key,
    )
    result_b = run_simulation(
        prompt_b,
        case_id="prompt-b",
        config=config,
        provider_name=provider_name,
        model=model,
        api_key=api_key,
    )

    score_a = result_a.report.summary.overall_score
    score_b = result_b.report.summary.overall_score

    winner = "tie"
    if score_a > score_b:
        winner = "prompt-a"
    elif score_b > score_a:
        winner = "prompt-b"

    return {
        "winner": winner,
        "score_difference": round(abs(score_a - score_b), 2),
        "prompt_a": result_a.model_dump(mode="json"),
        "prompt_b": result_b.model_dump(mode="json"),
    }


def explain_report(result: SimulationResult) -> str:
    """Produce a markdown explanation of simulation score breakdown."""
    lines = [
        f"# Simulation Report: {result.case.id}",
        "",
        f"Overall score: {result.report.summary.overall_score} ({result.report.summary.band})",
        "",
        "## Dimension Scores",
    ]

    for dimension in result.report.dimensions:
        lines.append(f"- {dimension.name}: {dimension.score} - {dimension.rationale}")

    lines.extend(["", "## Recommendations"])
    for recommendation in result.report.recommendations:
        lines.append(f"- {recommendation}")

    return "\n".join(lines)


def _build_simulator(provider_name: str, model: str | None, api_key: str | None) -> PromptSimulator:
    provider = create_provider(provider_name=provider_name, model=model, api_key=api_key)
    return PromptSimulator(provider=provider)
