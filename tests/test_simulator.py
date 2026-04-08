from __future__ import annotations

from ai_prompt_simulation.core.models import JudgeConfig, PromptCase, SimulationConfig
from ai_prompt_simulation.engine.simulator import PromptSimulator


def test_run_simulation_returns_summary() -> None:
    simulator = PromptSimulator()
    case = PromptCase(
        id="t1",
        prompt=(
            "You must answer in JSON format. Include steps. "
            "If data is missing, provide a fallback."
        ),
    )

    result = simulator.run_simulation(case)

    assert result.report.summary.overall_score >= 0
    assert result.report.summary.overall_score <= 100
    assert result.report.summary.band in {"production-ready", "good", "developing", "failing"}
    assert len(result.report.dimensions) >= 5


def test_run_simulation_with_judge_dimensions() -> None:
    simulator = PromptSimulator()
    config = SimulationConfig(
        judge=JudgeConfig(
            enabled=True,
            reasoning_weight=0.1,
            goal_completion_weight=0.1,
        )
    )
    case = PromptCase(
        id="t2", prompt="Solve this task and explain your reasoning in concise steps."
    )

    result = simulator.run_simulation(case, config)
    names = {dimension.name for dimension in result.report.dimensions}

    assert "reasoning" in names
    assert "goal_completion" in names


def test_benchmark_aggregates_cases() -> None:
    simulator = PromptSimulator()
    cases = [
        PromptCase(id="a", prompt="Return output as JSON with fields action and result."),
        PromptCase(id="b", prompt="Write a concise answer with one risk and one mitigation."),
    ]

    benchmark = simulator.run_benchmark("suite", cases)

    assert benchmark.total_cases == 2
    assert benchmark.average_score >= 0
    assert benchmark.median_score >= 0
    assert len(benchmark.case_results) == 2
