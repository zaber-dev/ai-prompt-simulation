from __future__ import annotations

import json

from click.testing import CliRunner

from ai_prompt_simulation.cli.main import cli


def test_simulate_command_with_prompt_text() -> None:
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "simulate",
            "--prompt",
            "You must return JSON with keys task and status.",
            "--provider",
            "mock",
        ],
    )

    assert result.exit_code == 0
    assert "Score:" in result.output


def test_compare_command_with_provider_option() -> None:
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "compare",
            "--prompt-a",
            "Summarize.",
            "--prompt-b",
            "Summarize in exactly 3 bullets and output JSON.",
            "--provider",
            "mock",
        ],
    )

    assert result.exit_code == 0
    assert "Winner:" in result.output


def test_validate_config_command(tmp_path) -> None:  # type: ignore[no-untyped-def]
    config_file = tmp_path / "cfg.yaml"
    config_file.write_text(
        "runs: 2\nseed: 99\nweights:\n  clarity: 0.2\n  specificity: 0.2\n  robustness: 0.2\n  consistency: 0.2\n  efficiency: 0.2\n",
        encoding="utf-8",
    )

    runner = CliRunner()
    result = runner.invoke(cli, ["validate-config", "--config", str(config_file)])

    assert result.exit_code == 0
    assert "Configuration is valid." in result.output


def test_explain_score_command(tmp_path) -> None:  # type: ignore[no-untyped-def]
    result_file = tmp_path / "result.json"
    result_file.write_text(
        json.dumps(
            {
                "report": {
                    "summary": {"overall_score": 75.0, "band": "good"},
                    "dimensions": [
                        {"name": "clarity", "score": 80.0, "rationale": "clear instructions"}
                    ],
                }
            }
        ),
        encoding="utf-8",
    )

    runner = CliRunner()
    result = runner.invoke(cli, ["explain-score", "--result-file", str(result_file)])

    assert result.exit_code == 0
    assert "Score Explanation" in result.output
