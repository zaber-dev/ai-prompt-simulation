# Contributing to ai-prompt-simulation

Thank you for contributing.

## Workflow

1. Fork the repository.
2. Create a feature branch: `feature/your-change`.
3. Install development dependencies: `pip install -e ".[dev]"`.
4. Implement changes with tests.
5. Run local quality checks.
6. Open a pull request with clear description and motivation.

## Local Quality Checks

```bash
ruff check src tests
black --check src tests
mypy src
pytest
```

## Contribution Standards

- Keep public APIs typed and documented.
- Add tests for new behavior and regressions.
- Avoid unrelated refactors in feature PRs.
- Update docs and changelog for user-visible changes.

## Pull Request Requirements

- CI checks pass.
- At least one reviewer approval from maintainer.
- No unresolved review comments.
- Changelog entry added for non-trivial changes.

## Commit Message Guidance

Use clear imperative style, for example:
- `add benchmark score distribution output`
- `fix consistency score normalization`
- `document config validation rules`

## Reporting Issues

Use GitHub Issues for bugs and feature requests.
For security-sensitive issues, follow `SECURITY.md`.

## License

By contributing, you agree your contributions are licensed under MIT (`LICENSE.md`).
