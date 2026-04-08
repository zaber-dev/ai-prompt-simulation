# Scoring Methodology

## Purpose

The scoring model estimates prompt quality for autonomous-agent execution.
Scores are designed to be interpretable, configurable, and stable.

## Deterministic Dimensions

### Clarity

Signals:
- sentence structure
- average sentence length
- structural markers (steps, format hints)

### Specificity

Signals:
- output/constraint terms
- explicit formatting instructions
- placeholder usage

### Robustness

Signals:
- fallback language
- validation instructions
- edge-case handling hints

### Consistency

Signals:
- pairwise token-overlap similarity across repeated runs

### Efficiency

Signals:
- prompt and output verbosity penalties

## Optional Judge Dimensions

Enabled through config:

- `reasoning`
- `goal_completion`

These are generated through provider-based judge probes and converted to stable pseudo-scores.

## Aggregation

Overall score is weighted sum of active dimensions:

`overall = sum(score_dimension_i * weight_i)`

Base weights must sum to 1.0.
When judge dimensions are enabled with positive weights, base weights are scaled by `(1 - judge_total)`.

## Quality Bands

- `production-ready`: 80-100
- `good`: 65-79
- `developing`: 50-64
- `failing`: 0-49

## Practical Interpretation

- High clarity + low robustness: readable but brittle prompt
- High specificity + low efficiency: over-constrained or verbose prompt
- Low consistency: ambiguous prompt or unstable response behavior

## Tuning Guidance

- Keep deterministic-only mode for CI regression checks
- Use hybrid judge mode for richer qualitative signal in research runs
- Adjust weights per domain risk profile
