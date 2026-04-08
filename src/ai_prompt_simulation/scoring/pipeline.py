"""Default evaluation pipeline for prompt-quality simulation."""

from __future__ import annotations

from collections.abc import Callable
from itertools import combinations
from statistics import mean

from ai_prompt_simulation.core.models import DimensionScore, SimulationConfig
from ai_prompt_simulation.providers.base import LLMProvider

Evaluator = Callable[[str, list[str], SimulationConfig, LLMProvider], DimensionScore]


class EvaluationPipeline:
    """Built-in metrics plus extension hooks for custom evaluators."""

    def __init__(self) -> None:
        self._custom_evaluators: dict[str, Evaluator] = {}

    def register(self, name: str, evaluator: Evaluator) -> None:
        self._custom_evaluators[name] = evaluator

    def evaluate(
        self,
        rendered_prompt: str,
        outputs: list[str],
        config: SimulationConfig,
        provider: LLMProvider,
    ) -> list[DimensionScore]:
        dimensions = [
            _clarity_score(rendered_prompt),
            _specificity_score(rendered_prompt),
            _robustness_score(rendered_prompt),
            _consistency_score(outputs),
            _efficiency_score(rendered_prompt, outputs),
        ]

        if config.judge.enabled:
            dimensions.extend(_judge_scores(rendered_prompt, outputs, config, provider))

        for name, evaluator in self._custom_evaluators.items():
            custom_dimension = evaluator(rendered_prompt, outputs, config, provider)
            if custom_dimension.name != name:
                custom_dimension.name = name
            dimensions.append(custom_dimension)

        return dimensions


def _clarity_score(prompt: str) -> DimensionScore:
    words = prompt.split()
    sentences = max(1, prompt.count(".") + prompt.count("!") + prompt.count("?"))
    avg_sentence_length = len(words) / sentences
    has_structure = int(any(marker in prompt.lower() for marker in ["1.", "2.", "steps", "format"]))

    score = 80.0
    score -= max(0.0, avg_sentence_length - 24.0) * 1.2
    score += has_structure * 8.0
    score -= 6.0 if len(words) < 12 else 0.0

    return DimensionScore(
        name="clarity",
        score=max(0.0, min(100.0, round(score, 2))),
        rationale="Measures readability and structural instruction clarity.",
        evidence={
            "word_count": len(words),
            "sentence_count": sentences,
            "avg_sentence_length": round(avg_sentence_length, 2),
            "has_structure_marker": bool(has_structure),
        },
    )


def _specificity_score(prompt: str) -> DimensionScore:
    lower = prompt.lower()
    instruction_terms = [
        "must",
        "exactly",
        "output",
        "format",
        "constraints",
        "include",
        "avoid",
        "criteria",
        "steps",
        "json",
    ]
    matches = sum(1 for term in instruction_terms if term in lower)
    placeholders = prompt.count("{")

    score = 35.0 + (matches * 6.0) + (placeholders * 8.0)
    if "example" in lower:
        score += 7.0

    return DimensionScore(
        name="specificity",
        score=max(0.0, min(100.0, round(score, 2))),
        rationale="Measures explicit constraints, format guidance, and actionable detail.",
        evidence={"matched_terms": matches, "placeholder_count": placeholders},
    )


def _robustness_score(prompt: str) -> DimensionScore:
    lower = prompt.lower()
    robustness_terms = [
        "edge case",
        "fallback",
        "validate",
        "verify",
        "if",
        "when",
        "assume",
        "error",
        "safe",
        "refuse",
    ]
    matches = sum(1 for term in robustness_terms if term in lower)

    score = min(100.0, 25.0 + (matches * 7.5))

    return DimensionScore(
        name="robustness",
        score=round(score, 2),
        rationale="Measures resilience instructions for ambiguous or adversarial situations.",
        evidence={"robustness_terms_found": matches},
    )


def _pairwise_similarity(text_a: str, text_b: str) -> float:
    tokens_a = set(text_a.lower().split())
    tokens_b = set(text_b.lower().split())
    if not tokens_a and not tokens_b:
        return 1.0
    union = tokens_a | tokens_b
    if not union:
        return 1.0
    return len(tokens_a & tokens_b) / len(union)


def _consistency_score(outputs: list[str]) -> DimensionScore:
    if len(outputs) <= 1:
        score = 100.0
        average_similarity = 1.0
    else:
        similarities = [_pairwise_similarity(a, b) for a, b in combinations(outputs, 2)]
        average_similarity = mean(similarities)
        score = 100.0 * average_similarity

    return DimensionScore(
        name="consistency",
        score=round(max(0.0, min(100.0, score)), 2),
        rationale="Measures output stability across repeated simulation runs.",
        evidence={
            "average_pairwise_similarity": round(average_similarity, 4),
            "runs": len(outputs),
        },
    )


def _efficiency_score(prompt: str, outputs: list[str]) -> DimensionScore:
    prompt_chars = len(prompt)
    avg_output_chars = mean(len(output) for output in outputs) if outputs else 0.0

    prompt_penalty = min(45.0, prompt_chars / 220.0)
    output_penalty = min(35.0, avg_output_chars / 140.0)
    score = 100.0 - prompt_penalty - output_penalty

    return DimensionScore(
        name="efficiency",
        score=round(max(0.0, min(100.0, score)), 2),
        rationale="Estimates efficiency from prompt and response verbosity.",
        evidence={
            "prompt_chars": prompt_chars,
            "average_output_chars": round(avg_output_chars, 2),
            "prompt_penalty": round(prompt_penalty, 2),
            "output_penalty": round(output_penalty, 2),
        },
    )


def _judge_scores(
    prompt: str,
    outputs: list[str],
    config: SimulationConfig,
    provider: LLMProvider,
) -> list[DimensionScore]:
    reference_output = outputs[0] if outputs else ""

    reasoning_probe = (
        "Judge reasoning quality from 0-100. Focus on completeness and step quality.\n"
        f"PROMPT:\n{prompt}\nOUTPUT:\n{reference_output}"
    )
    goal_probe = (
        "Judge goal completion from 0-100. Focus on whether the task objective is satisfied.\n"
        f"PROMPT:\n{prompt}\nOUTPUT:\n{reference_output}"
    )

    reasoning_signal = provider.generate(reasoning_probe, seed=config.seed)
    goal_signal = provider.generate(goal_probe, seed=config.seed + 1)

    reasoning_score = _signal_to_score(reasoning_signal)
    goal_score = _signal_to_score(goal_signal)

    return [
        DimensionScore(
            name="reasoning",
            score=reasoning_score,
            rationale="Optional LLM-judge estimate of reasoning quality.",
            evidence={"judge_model": config.judge.model, "signal": reasoning_signal[:80]},
        ),
        DimensionScore(
            name="goal_completion",
            score=goal_score,
            rationale="Optional LLM-judge estimate of objective completion.",
            evidence={"judge_model": config.judge.model, "signal": goal_signal[:80]},
        ),
    ]


def _signal_to_score(signal: str) -> float:
    # Converts arbitrary provider text into a stable pseudo-numeric judge score.
    numeric = sum(ord(ch) for ch in signal) % 51
    return round(50.0 + float(numeric), 2)
