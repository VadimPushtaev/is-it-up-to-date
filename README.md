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
- A working CLI with real check execution for implemented modes
- A typed configuration contract and YAML loader
- A sample YAML config for implemented modes
- Test and lint/type-check tooling defaults

## Configuration

Use a YAML file with a top-level `checks` list. Each item has an `id`, `mode`, and mode-specific fields.

Implemented modes:

- `file_newer_than`
  - `path`: file path to inspect
  - `newer_than_days`: file must be modified within the last N days

- `gsheet_last_date_newer_than`
  - `sheet_url`: Google Sheets URL (must be shared/publicly readable)
  - `column`: column letters to inspect (for example `A`, `B`, `AA`)
  - `newer_than_days`: last parseable date in the column must be within the last N days
  - Empty or non-parseable cells are ignored
  - The check uses the last parseable date by row order

- `goodsync_last_sync_newer_than`
  - `gsdata_path`: path to a GoodSync `_gsdata_` directory
  - `newer_than_days`: last completed sync must be within the last N days
  - The check reads top-level `*.log` files and uses the newest `== Sync Complete` timestamp
  - `_insync_v4.gsl` is ignored because it records sync start/in-progress metadata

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
