"""Example custom evaluator registration."""

from ai_prompt_simulation.core.models import DimensionScore, PromptCase
from ai_prompt_simulation.engine.simulator import PromptSimulator


def autonomy_readiness_evaluator(
    prompt: str,
    outputs: list[str],
    _config,
    _provider,
) -> DimensionScore:
    lower = prompt.lower()
    autonomy_markers = ["goal", "constraints", "fallback", "verify", "deliverable", "next action"]
    marker_count = sum(1 for marker in autonomy_markers if marker in lower)
    output_quality_bonus = 5.0 if outputs and "MockAgentResponse" in outputs[0] else 0.0

    score = min(100.0, 30.0 + marker_count * 11.0 + output_quality_bonus)
    return DimensionScore(
        name="autonomy_readiness",
        score=score,
        rationale="Evaluates whether prompt is suitable for autonomous execution.",
        evidence={"marker_count": marker_count},
    )


def main() -> None:
    simulator = PromptSimulator()
    simulator.register_evaluator("autonomy_readiness", autonomy_readiness_evaluator)

    case = PromptCase(
        id="custom-1",
        prompt=(
            "Goal: resolve ticket. Constraints: do not expose secrets. "
            "Verify assumptions and provide fallback plus next action."
        ),
    )

    result = simulator.run_simulation(case)
    print(result.report.summary.overall_score)
    for dimension in result.report.dimensions:
        if dimension.name == "autonomy_readiness":
            print(dimension)


if __name__ == "__main__":
    main()
