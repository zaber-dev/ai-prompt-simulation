# LEARN.md

This guide is a structured learning path for using and extending ai-prompt-simulation.

## Learning Outcomes

By the end of this guide you will be able to:
- Run deterministic prompt simulations from API and CLI
- Interpret quality dimensions and score bands
- Build benchmark suites for autonomous-agent prompts
- Add custom evaluators and scenarios
- Operationalize prompt quality checks in team workflows

## Level 1: Foundations

### 1.1 Core Concepts

- Prompt simulation: repeated evaluation of prompt behavior with traceable scoring
- Prompt strength: how reliably a prompt guides an agent to correct, useful action
- Quality dimensions: standardized score axes for transparency
- Autonomous effectiveness: whether prompt instructions are complete enough for unattended execution

### 1.2 First Simulation (API)

```python
from ai_prompt_simulation.api.public import run_simulation

result = run_simulation(
    "You are an autonomous analyst. Output JSON with fields summary, assumptions, and next_action.",
    case_id="learn-1",
)

print(result.report.summary.overall_score)
print(result.report.summary.band)
```

What to inspect:
- `result.report.dimensions`: score breakdown
- `result.report.recommendations`: actionable improvement suggestions

### 1.3 First Simulation (CLI)

```bash
prompt-sim simulate --prompt "Output JSON with fields summary and risk."
```

## Level 2: Prompt Quality Interpretation

### 2.1 Dimension Cheat Sheet

- `clarity`: shorter, structured, explicit prompts score higher
- `specificity`: constraints and output-format instructions increase score
- `robustness`: fallback and validation instructions increase score
- `consistency`: stable outputs across runs increase score
- `efficiency`: concise prompts and outputs improve score

### 2.2 Improve a Weak Prompt

Weak:

```text
Help with this task.
```

Improved:

```text
You are an autonomous execution agent.
Task: summarize the incident.
Constraints: use exactly 3 bullets, include one assumption and one risk.
Output format: JSON with keys summary, assumptions, risks, next_action.
If information is missing, provide fallback action and a clarifying question.
```

## Level 3: Benchmarking

### 3.1 Create Benchmark Cases

Use `examples/benchmark_cases.yaml` as template.

### 3.2 Run Benchmark

```bash
prompt-sim benchmark --name "learning-suite" --cases-file examples/benchmark_cases.yaml
```

Interpretation tips:
- average score indicates overall quality trend
- median score reduces effect of outliers
- band distribution highlights quality concentration

### 3.3 Compare Prompt Variants

```bash
prompt-sim compare \
  --prompt-a "Summarize this issue." \
  --prompt-b "Summarize in 3 bullets with assumptions and output JSON."
```

## Level 4: Customization

### 4.1 Custom Evaluator

```python
from ai_prompt_simulation.core.models import DimensionScore
from ai_prompt_simulation.engine.simulator import PromptSimulator

def enterprise_policy(prompt, outputs, _cfg, _provider):
    score = 90.0 if "compliance" in prompt.lower() else 55.0
    return DimensionScore(
        name="policy_alignment",
        score=score,
        rationale="Enterprise policy compliance readiness",
        evidence={},
    )

sim = PromptSimulator()
sim.register_evaluator("policy_alignment", enterprise_policy)
```

### 4.2 Scenario Factories

Register named scenario factories and load by key in shared internal tooling.

## Level 5: Production Practices

### 5.1 Determinism First

Recommended practice for CI:
- keep deterministic provider in CI checks
- use fixed seed values
- run optional LLM-judge stage separately

### 5.2 Governance and Documentation

Use these docs as team baseline:
- `README.md`
- `CONTRIBUTING.md`
- `SECURITY.md`
- `CHANGELOG.md`

### 5.3 Release Readiness Checklist

- tests pass
- lint and type checks pass
- score methodology changes documented
- changelog updated
- examples still valid

## Troubleshooting

### Validation errors

- Ensure config weights sum to exactly `1.0`
- Ensure case files are a list of valid prompt-case objects

### Unstable score trends

- Increase run count (`runs`)
- Keep seed fixed while comparing variants
- Disable judge mode for deterministic-only comparisons

### Import errors

- Confirm editable install: `pip install -e ".[dev]"`
- Confirm your Python interpreter points to the project virtual environment

## Next Steps

- Read `docs/scoring.md` to understand formula design
- Build domain-specific custom evaluators
- Add benchmark suites for your real autonomous-agent tasks
