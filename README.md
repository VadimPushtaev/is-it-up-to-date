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
- A working CLI with real check execution for one mode
- A typed configuration contract and YAML loader
- A sample YAML config for the implemented mode
- Test and lint/type-check tooling defaults

Additional modes are still to be implemented.

## Configuration

Use a YAML file with a top-level `checks` list. Each item has an `id`, `mode`, and mode-specific fields.

Implemented mode:

- `file_newer_than`
  - `path`: file path to inspect
  - `newer_than_days`: file must be modified within the last N days

See `config.example.yaml` for a working sample.

For a personal non-committed config, use `config.local.yaml` and run:

```bash
poetry run is-it-up-to-date -c config.local.yaml
```

## Error Notifications

Notifications can be sent through AlarmerBot (Telegram gateway) when checks fail
or when runtime/config errors happen.

```yaml
notifications:
  on_error:
    alarmer_key: "<YOUR_ALARMER_KEY>"
```

Behavior:
- Non-zero run outcome triggers notification if key is configured.
- If notification delivery fails, process exits with code `2`.

## Development Commands

```bash
poetry run pytest
poetry run ruff check .
poetry run mypy src
```

## Roadmap

- Implement `xlsx_newest_date_max_age` mode
- Add richer output formats (for example JSON for automation)
