# Architecture

## Design Goals

- Reproducible prompt evaluations
- Transparent and explainable scoring
- First-class API and CLI parity
- Easy extensibility without core code changes

## Layered Structure

- `core`: schemas and config loading
- `providers`: model backend abstraction
- `scoring`: evaluators and aggregators
- `engine`: orchestration of simulation and benchmark execution
- `plugins`: runtime registration of custom extensions
- `api` and `cli`: user-facing interfaces

## Execution Flow

1. Prompt case is validated.
2. Prompt is rendered with optional variables.
3. Provider generates outputs across configured run count.
4. Scoring pipeline computes dimensions.
5. Aggregator computes weighted overall score and quality band.
6. Report object is returned or serialized.

## Extensibility Points

- `register_evaluator(name, callable)`
- `register_scenario(name, factory)`

Custom evaluator signature:

```python
def evaluator(prompt: str, outputs: list[str], config, provider) -> DimensionScore:
    ...
```

## Determinism and Hybrid Mode

- Base deterministic mode uses mock provider and heuristics.
- Hybrid mode enables additional judge dimensions.
- Judge weights are configured separately and blended into final weighting.

## Data Contracts

Major contracts are validated using Pydantic:
- `PromptCase`
- `SimulationConfig`
- `DimensionScore`
- `SimulationReport`
- `SimulationResult`
- `BenchmarkResult`
