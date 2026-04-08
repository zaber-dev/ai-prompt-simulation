"""Typed data contracts for simulation and benchmark workflows."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PromptCase(BaseModel):
    """A single prompt case to evaluate."""

    id: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    task: str = Field(default="general")
    variables: dict[str, str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def render(self) -> str:
        """Render prompt with variables using standard format placeholders."""
        if not self.variables:
            return self.prompt
        return self.prompt.format(**self.variables)


class WeightConfig(BaseModel):
    """Weighted score configuration for each quality dimension."""

    clarity: float = 0.2
    specificity: float = 0.2
    robustness: float = 0.2
    consistency: float = 0.2
    efficiency: float = 0.2

    @model_validator(mode="after")
    def validate_sum(self) -> WeightConfig:
        total = (
            self.clarity + self.specificity + self.robustness + self.consistency + self.efficiency
        )
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"weights must sum to 1.0, got {total:.6f}")
        return self


class JudgeConfig(BaseModel):
    """Config for optional LLM-as-judge dimensions."""

    enabled: bool = False
    model: str = "mock-judge-v1"
    reasoning_weight: float = 0.0
    goal_completion_weight: float = 0.0

    @model_validator(mode="after")
    def validate_weights(self) -> JudgeConfig:
        if self.reasoning_weight < 0 or self.goal_completion_weight < 0:
            raise ValueError("judge weights cannot be negative")
        return self


class SimulationConfig(BaseModel):
    """Execution and scoring configuration for a simulation run."""

    model_config = ConfigDict(extra="forbid")

    runs: int = Field(default=3, ge=1, le=20)
    seed: int = 42
    timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    retry_count: int = Field(default=1, ge=0, le=5)
    max_prompt_chars: int = Field(default=8000, ge=50)
    weights: WeightConfig = Field(default_factory=WeightConfig)
    judge: JudgeConfig = Field(default_factory=JudgeConfig)


class DimensionScore(BaseModel):
    """Per-dimension score and rationale."""

    name: str
    score: float = Field(ge=0, le=100)
    rationale: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class ScoreSummary(BaseModel):
    """Aggregated score details."""

    overall_score: float = Field(ge=0, le=100)
    band: str
    weighted_components: dict[str, float]


class SimulationReport(BaseModel):
    """Detailed report for one prompt case simulation."""

    case_id: str
    timestamp_utc: datetime
    rendered_prompt: str
    outputs: list[str]
    dimensions: list[DimensionScore]
    summary: ScoreSummary
    recommendations: list[str]


class SimulationResult(BaseModel):
    """Top-level output from a single simulation call."""

    case: PromptCase
    config: SimulationConfig
    report: SimulationReport


class BenchmarkResult(BaseModel):
    """Aggregated benchmark result for multiple prompt cases."""

    name: str
    total_cases: int = Field(ge=1)
    average_score: float = Field(ge=0, le=100)
    median_score: float = Field(ge=0, le=100)
    band_distribution: dict[str, int]
    case_results: list[SimulationResult]
    generated_at_utc: datetime

    @field_validator("band_distribution")
    @classmethod
    def validate_bands(cls, value: dict[str, int]) -> dict[str, int]:
        if any(count < 0 for count in value.values()):
            raise ValueError("band distribution counts cannot be negative")
        return value


def utc_now() -> datetime:
    """Timezone-aware current UTC timestamp for reports."""
    return datetime.now(timezone.utc)
