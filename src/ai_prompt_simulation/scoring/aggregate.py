"""Score aggregation rules and quality-band mapping."""

from __future__ import annotations

from ai_prompt_simulation.core.models import ScoreSummary


def band_for_score(score: float) -> str:
    """Map a numeric score to a practical quality tier."""
    if score >= 80:
        return "production-ready"
    if score >= 65:
        return "good"
    if score >= 50:
        return "developing"
    return "failing"


def aggregate_scores(dimension_scores: dict[str, float], weights: dict[str, float]) -> ScoreSummary:
    """Compute weighted overall score and classified score band."""
    weighted_components = {
        dimension: dimension_scores.get(dimension, 0.0) * weight
        for dimension, weight in weights.items()
    }
    overall = min(100.0, max(0.0, sum(weighted_components.values())))
    return ScoreSummary(
        overall_score=round(overall, 2),
        band=band_for_score(overall),
        weighted_components={k: round(v, 2) for k, v in weighted_components.items()},
    )
