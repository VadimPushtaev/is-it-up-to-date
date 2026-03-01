# AGENTS

## Purpose

This repository provides Python tooling to verify that files and tabular data remain up to date according to YAML-defined checks.

## Standard Commands

```bash
poetry install
poetry run pytest
poetry run ruff check .
poetry run mypy src
poetry run is-it-up-to-date --help
```

## Guardrails

- Keep check logic modular by `mode`.
- Maintain backward compatibility for existing config fields when adding features.
- Prefer explicit, testable validation for new config parameters.
