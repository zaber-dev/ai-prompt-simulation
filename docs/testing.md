# Testing Guide

## Run All Tests

```bash
pytest
```

## Run Lint and Type Checks

```bash
ruff check src tests
black --check src tests
mypy src
```

## Test Scope

- unit tests for simulation engine behavior
- API tests for wrappers and comparison outcomes
- CLI tests for command execution and user output

## Deterministic Strategy

The test suite defaults to deterministic provider behavior.
This avoids network dependencies and keeps CI stable.

## Recommended CI Matrix

- Python 3.10
- Python 3.11
- Python 3.12
