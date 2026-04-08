"""Core simulation engine for prompt and benchmark execution."""

from __future__ import annotations

from collections.abc import Callable
from statistics import median

from ai_prompt_simulation.core.models import (
    BenchmarkResult,
    DimensionScore,
    PromptCase,
    SimulationConfig,
    SimulationReport,
    SimulationResult,
    utc_now,
)
from ai_prompt_simulation.plugins.registry import PluginRegistry
from ai_prompt_simulation.providers.base import LLMProvider, MockProvider
from ai_prompt_simulation.scoring.aggregate import aggregate_scores
from ai_prompt_simulation.scoring.pipeline import EvaluationPipeline, Evaluator


class PromptSimulator:
    """Runs simulations and benchmark suites with deterministic defaults."""

    def __init__(
        self,
        provider: LLMProvider | None = None,
        pipeline: EvaluationPipeline | None = None,
    ) -> None:
        self.provider = provider or MockProvider()
        self.pipeline = pipeline or EvaluationPipeline()
        self.plugins = PluginRegistry()

    def register_evaluator(self, name: str, evaluator: Evaluator) -> None:
        self.plugins.register_evaluator(name, evaluator)
        self.pipeline.register(name, evaluator)

    def register_scenario(self, name: str, factory: Callable[[], list[PromptCase]]) -> None:
        self.plugins.register_scenario(name, factory)

    def run_simulation(
        self,
        case: PromptCase,
        config: SimulationConfig | None = None,
    ) -> SimulationResult:
        run_config = config or SimulationConfig()
        rendered_prompt = case.render()
        if len(rendered_prompt) > run_config.max_prompt_chars:
            raise ValueError(
                f"prompt too long ({len(rendered_prompt)} chars), max is {run_config.max_prompt_chars}"
            )

        outputs = self._generate_outputs(rendered_prompt, run_config)
        dimensions = self.pipeline.evaluate(rendered_prompt, outputs, run_config, self.provider)

        weight_map = self._effective_weights(run_config, dimensions)
        summary = aggregate_scores(
            dimension_scores={dimension.name: dimension.score for dimension in dimensions},
            weights=weight_map,
        )

        report = SimulationReport(
            case_id=case.id,
            timestamp_utc=utc_now(),
            rendered_prompt=rendered_prompt,
            outputs=outputs,
            dimensions=dimensions,
            summary=summary,
            recommendations=_build_recommendations(dimensions),
        )

        return SimulationResult(case=case, config=run_config, report=report)

    def run_benchmark(
        self,
        name: str,
        cases: list[PromptCase],
        config: SimulationConfig | None = None,
    ) -> BenchmarkResult:
        if not cases:
            raise ValueError("benchmark requires at least one prompt case")

        run_config = config or SimulationConfig()
        results = [self.run_simulation(case, run_config) for case in cases]

        scores = [result.report.summary.overall_score for result in results]
        distribution: dict[str, int] = {}
        for result in results:
            band = result.report.summary.band
            distribution[band] = distribution.get(band, 0) + 1

        return BenchmarkResult(
            name=name,
            total_cases=len(cases),
            average_score=round(sum(scores) / len(scores), 2),
            median_score=round(float(median(scores)), 2),
            band_distribution=distribution,
            case_results=results,
            generated_at_utc=utc_now(),
        )

    def _generate_outputs(self, rendered_prompt: str, config: SimulationConfig) -> list[str]:
        outputs: list[str] = []
        for run_index in range(config.runs):
            run_seed = config.seed + run_index
            attempts = 0
            while True:
                try:
                    outputs.append(self.provider.generate(rendered_prompt, seed=run_seed))
                    break
                except Exception as exc:  # noqa: BLE001
                    attempts += 1
                    if attempts > config.retry_count:
                        raise RuntimeError(
                            f"provider failed after {config.retry_count} retries for run {run_index}"
                        ) from exc
        return outputs

    def _effective_weights(
        self,
        config: SimulationConfig,
        dimensions: list[DimensionScore],
    ) -> dict[str, float]:
        base = config.weights.model_dump()
        names = {dimension.name for dimension in dimensions}

        if not config.judge.enabled or (
            "reasoning" not in names and "goal_completion" not in names
        ):
            return base

        reasoning_weight = config.judge.reasoning_weight
        goal_weight = config.judge.goal_completion_weight
        judge_total = reasoning_weight + goal_weight

        if judge_total <= 0:
            return base

        if judge_total >= 1:
            raise ValueError("judge weight total must be less than 1")

        scaled_base = {name: weight * (1.0 - judge_total) for name, weight in base.items()}

        result = dict(scaled_base)
        if "reasoning" in names:
            result["reasoning"] = reasoning_weight
        if "goal_completion" in names:
            result["goal_completion"] = goal_weight

        return result


def _build_recommendations(dimensions: list[DimensionScore]) -> list[str]:
    recommendations: list[str] = []
    for dimension in dimensions:
        if dimension.score >= 70:
            continue
        if dimension.name == "clarity":
            recommendations.append(
                "Improve structure with explicit steps and tighter sentence lengths."
            )
        elif dimension.name == "specificity":
            recommendations.append(
                "Add explicit output format, constraints, and objective criteria."
            )
        elif dimension.name == "robustness":
            recommendations.append(
                "Add edge-case handling, validation rules, and fallback instructions."
            )
        elif dimension.name == "consistency":
            recommendations.append(
                "Reduce ambiguity and include stricter deterministic requirements."
            )
        elif dimension.name == "efficiency":
            recommendations.append("Trim verbosity and remove non-essential instruction text.")
        elif dimension.name == "reasoning":
            recommendations.append("Request concise reasoning steps and completion checks.")
        elif dimension.name == "goal_completion":
            recommendations.append("State success criteria and include final objective checklist.")

    if not recommendations:
        recommendations.append(
            "Prompt is strong; iterate with domain-specific custom evaluators for finer gains."
        )

    return recommendations
