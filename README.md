# is-it-up-to-date

Python tooling to verify that operational artifacts are still up to date based on YAML-defined checks.

## Quick Start

```bash
poetry install
poetry run is-it-up-to-date --help
```

## Current Scope

This repository currently provides:

- Poetry project and `src/` package layout
- A minimal CLI entrypoint
- A typed configuration contract
- A sample YAML config containing both initial check modes
- Test and lint/type-check tooling defaults

Check execution is intentionally not implemented yet.

## Configuration

Use a YAML file with a top-level `checks` list. Each item has an `id`, `mode`, and mode-specific fields.

Supported scaffold modes:

- `file_newer_than`
  - `path`: file path to inspect
  - `newer_than`: threshold date/time string
- `xlsx_newest_date_max_age`
  - `path`: XLSX file path
  - `max_age_days`: maximum allowed age in days for the newest date value
  - `sheet` (optional): worksheet name
  - `column` (optional): column name/letter containing date values

See `config.example.yaml` for a working sample.

## Development Commands

```bash
poetry run pytest
poetry run ruff check .
poetry run mypy src
```

## Roadmap

- Implement config loading and validation helpers
- Implement mode executors (`file_newer_than`, `xlsx_newest_date_max_age`)
- Add result reporting and non-zero exit codes on failures
