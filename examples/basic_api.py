"""Basic API example for single prompt simulation."""

from ai_prompt_simulation.api.public import run_simulation
from ai_prompt_simulation.core.models import SimulationConfig


def main() -> None:
    config = SimulationConfig(
        runs=4,
        judge={
            "enabled": True,
            "reasoning_weight": 0.1,
            "goal_completion_weight": 0.1,
        },
    )

    result = run_simulation(
        "You are an autonomous planning agent. Output JSON with fields plan, risks, and next_action. "
        "Include one fallback if required data is missing.",
        case_id="example-api",
        config=config,
    )

    print(f"Score: {result.report.summary.overall_score} ({result.report.summary.band})")
    for dimension in result.report.dimensions:
        print(f"- {dimension.name}: {dimension.score}")


if __name__ == "__main__":
    main()
