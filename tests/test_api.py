from __future__ import annotations

from ai_prompt_simulation.api.public import compare_prompts, run_simulation


def test_api_run_simulation_works() -> None:
    result = run_simulation(
        "You must produce a numbered list with exactly 3 steps and a final checklist.",
        case_id="api-case",
        provider_name="mock",
    )
    assert result.case.id == "api-case"
    assert 0 <= result.report.summary.overall_score <= 100


def test_compare_prompts_returns_winner() -> None:
    outcome = compare_prompts(
        "Summarize this.",
        "Summarize this with exactly 3 bullets, include assumptions, and output JSON.",
        provider_name="mock",
    )
    assert outcome["winner"] in {"prompt-a", "prompt-b", "tie"}
    assert outcome["score_difference"] >= 0
