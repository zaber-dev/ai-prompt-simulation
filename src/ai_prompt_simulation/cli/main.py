"""CLI entry point for prompt simulation and benchmark execution."""

from __future__ import annotations

import json
from pathlib import Path

import os
import click

from ai_prompt_simulation.api.public import compare_prompts
from ai_prompt_simulation.core.config import load_cases, load_config, save_json
from ai_prompt_simulation.core.models import PromptCase
from ai_prompt_simulation.engine.simulator import PromptSimulator
from ai_prompt_simulation.providers.factory import create_provider

def validate_api_key(ctx, param, value):
    if value == "mock":
        return value
    if value == "openai" and not os.environ.get("OPENAI_API_KEY"):
        click.secho("\n❌ Error: Missing OpenAI API key.", fg="red", bold=True)
        click.secho("Please configure it in your terminal before running:", fg="yellow")
        click.secho("  Windows (PowerShell): $env:OPENAI_API_KEY='your-openai-key'", fg="cyan")
        click.secho("  Mac/Linux (bash):   export OPENAI_API_KEY='your-openai-key'\n", fg="cyan")
        ctx.exit(1)
        
    elif value == "gemini" and not os.environ.get("GEMINI_API_KEY"):
        click.secho("\n❌ Error: Missing Gemini API key.", fg="red", bold=True)
        click.secho("Please configure it in your terminal before running:", fg="yellow")
        click.secho("  Windows (PowerShell): $env:GEMINI_API_KEY='your-gemini-key'", fg="cyan")
        click.secho("  Mac/Linux (bash):   export GEMINI_API_KEY='your-gemini-key'\n", fg="cyan")
        ctx.exit(1)

    return value

@click.group()
def cli() -> None:
    """AI Prompt Simulation CLI."""


def _read_prompt(prompt: str | None, prompt_file: str | None) -> str:
    if prompt and prompt_file:
        raise click.ClickException("use either --prompt or --prompt-file, not both")
    if prompt:
        return prompt
    if prompt_file:
        return Path(prompt_file).read_text(encoding="utf-8")
    raise click.ClickException("one of --prompt or --prompt-file is required")


def _parse_variables(pairs: tuple[str, ...]) -> dict[str, str]:
    variables: dict[str, str] = {}
    for pair in pairs:
        if "=" not in pair:
            raise click.ClickException(f"invalid variable '{pair}', expected KEY=VALUE")
        key, value = pair.split("=", 1)
        variables[key.strip()] = value.strip()
    return variables


def _build_simulator(provider_name: str, model: str | None, api_key: str | None) -> PromptSimulator:
    provider = create_provider(provider_name=provider_name, model=model, api_key=api_key)
    return PromptSimulator(provider=provider)


@cli.command("simulate")
@click.option("--prompt", help="Prompt text to evaluate.")
@click.option("--prompt-file", help="Path to a prompt text file.")
@click.option("--case-id", default="case-1", show_default=True, help="Case identifier.")
@click.option("--task", default="general", show_default=True, help="Task category for metadata.")
@click.option("--var", "variables", multiple=True, help="Template variable pair: KEY=VALUE")
@click.option("--config", "config_path", help="YAML config path.")
@click.option("--runs", type=int, help="Override run count.")
@click.option("--output", "output_path", help="Optional JSON output path.")
@click.option(
    "--provider",
    "provider_name",
    type=click.Choice(["mock", "openai", "gemini"], case_sensitive=False),
    default="mock",
    show_default=True,
    callback=validate_api_key,
    help="LLM provider backend.",
)
@click.option("--model", "provider_model", help="Provider model ID (optional override).")
@click.option("--api-key", help="Provider API key (optional; env vars also supported).")
def simulate_command(
    prompt: str | None,
    prompt_file: str | None,
    case_id: str,
    task: str,
    variables: tuple[str, ...],
    config_path: str | None,
    runs: int | None,
    output_path: str | None,
    provider_name: str,
    provider_model: str | None,
    api_key: str | None,
) -> None:
    """Run one simulation and print score summary."""
    rendered_prompt = _read_prompt(prompt, prompt_file)
    parsed_vars = _parse_variables(variables)

    config = load_config(config_path)
    if runs is not None:
        config = config.model_copy(update={"runs": runs})

    simulator = _build_simulator(
        provider_name=provider_name,
        model=provider_model,
        api_key=api_key,
    )
    case = PromptCase(id=case_id, prompt=rendered_prompt, task=task, variables=parsed_vars)
    result = simulator.run_simulation(case, config)

    click.echo(f"Case: {case_id}")
    click.echo(f"Score: {result.report.summary.overall_score} ({result.report.summary.band})")
    for dimension in result.report.dimensions:
        click.echo(f"- {dimension.name}: {dimension.score}")

    if output_path:
        save_json(result.model_dump(mode="json"), output_path)
        click.echo(f"Saved result JSON to {output_path}")


@cli.command("benchmark")
@click.option("--name", default="benchmark", show_default=True, help="Benchmark suite name.")
@click.option("--cases-file", required=True, help="YAML or JSON file with PromptCase list.")
@click.option("--config", "config_path", help="YAML config path.")
@click.option("--output", "output_path", help="Optional JSON output path.")
@click.option(
    "--provider",
    "provider_name",
    type=click.Choice(["mock", "openai", "gemini"], case_sensitive=False),
    default="mock",
    show_default=True,
    help="LLM provider backend.",
)
@click.option("--model", "provider_model", help="Provider model ID (optional override).")
@click.option("--api-key", help="Provider API key (optional; env vars also supported).")
def benchmark_command(
    name: str,
    cases_file: str,
    config_path: str | None,
    output_path: str | None,
    provider_name: str,
    provider_model: str | None,
    api_key: str | None,
) -> None:
    """Run benchmark over a prompt case set."""
    cases = load_cases(cases_file)
    config = load_config(config_path)

    simulator = _build_simulator(
        provider_name=provider_name,
        model=provider_model,
        api_key=api_key,
    )
    result = simulator.run_benchmark(name=name, cases=cases, config=config)

    click.echo(f"Benchmark: {name}")
    click.echo(f"Cases: {result.total_cases}")
    click.echo(f"Average score: {result.average_score}")
    click.echo(f"Median score: {result.median_score}")
    click.echo("Band distribution:")
    for band, count in result.band_distribution.items():
        click.echo(f"- {band}: {count}")

    if output_path:
        save_json(result.model_dump(mode="json"), output_path)
        click.echo(f"Saved benchmark JSON to {output_path}")


@cli.command("compare")
@click.option("--prompt-a", required=True, help="First prompt text.")
@click.option("--prompt-b", required=True, help="Second prompt text.")
@click.option("--config", "config_path", help="YAML config path.")
@click.option(
    "--provider",
    "provider_name",
    type=click.Choice(["mock", "openai", "gemini"], case_sensitive=False),
    default="mock",
    show_default=True,
    help="LLM provider backend.",
)
@click.option("--model", "provider_model", help="Provider model ID (optional override).")
@click.option("--api-key", help="Provider API key (optional; env vars also supported).")
def compare_command(
    prompt_a: str,
    prompt_b: str,
    config_path: str | None,
    provider_name: str,
    provider_model: str | None,
    api_key: str | None,
) -> None:
    """Compare two prompts and show the winning prompt."""
    config = load_config(config_path)
    report = compare_prompts(
        prompt_a=prompt_a,
        prompt_b=prompt_b,
        config=config,
        provider_name=provider_name,
        model=provider_model,
        api_key=api_key,
    )

    click.echo(f"Winner: {report['winner']}")
    click.echo(f"Score difference: {report['score_difference']}")


@cli.command("explain-score")
@click.option("--result-file", required=True, help="Path to simulation result JSON.")
def explain_score_command(result_file: str) -> None:
    """Explain score components from a saved simulation result file."""
    data = json.loads(Path(result_file).read_text(encoding="utf-8"))
    report = data.get("report", {})
    summary = report.get("summary", {})
    dimensions = report.get("dimensions", [])

    click.echo("Score Explanation")
    click.echo(f"Overall: {summary.get('overall_score', 'n/a')} ({summary.get('band', 'n/a')})")
    for dimension in dimensions:
        click.echo(
            f"- {dimension.get('name', 'unknown')}: {dimension.get('score', 'n/a')} | "
            f"{dimension.get('rationale', '')}"
        )


@cli.command("validate-config")
@click.option("--config", "config_path", required=True, help="YAML config path.")
def validate_config_command(config_path: str) -> None:
    """Validate YAML config and print normalized values."""
    config = load_config(config_path)
    click.echo("Configuration is valid.")
    click.echo(f"Runs: {config.runs}")
    click.echo(f"Seed: {config.seed}")
    click.echo(f"Weights: {config.weights.model_dump()}")
    click.echo(f"Judge config: {config.judge.model_dump()}")


if __name__ == "__main__":
    cli()
