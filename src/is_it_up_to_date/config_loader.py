"""YAML configuration loading and validation."""

from __future__ import annotations

from pathlib import Path

import yaml

from is_it_up_to_date.config_types import AppConfig, FileNewerThanCheck


class ConfigError(ValueError):
    """Raised when user configuration is invalid."""


def load_config(path: Path) -> AppConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ConfigError("Config root must be a mapping with key 'checks'.")

    checks_value = raw.get("checks")
    if not isinstance(checks_value, list):
        raise ConfigError("Config must contain a 'checks' list.")

    checks: list[FileNewerThanCheck] = []
    for index, item in enumerate(checks_value):
        if not isinstance(item, dict):
            raise ConfigError(f"checks[{index}] must be a mapping.")

        check_id = item.get("id")
        mode = item.get("mode")
        path_value = item.get("path")
        newer_than_days = item.get("newer_than_days")

        if not isinstance(check_id, str) or not check_id:
            raise ConfigError(f"checks[{index}].id must be a non-empty string.")
        if mode != "file_newer_than":
            raise ConfigError(f"checks[{index}].mode '{mode}' is not supported.")
        if not isinstance(path_value, str) or not path_value:
            raise ConfigError(f"checks[{index}].path must be a non-empty string.")
        if not isinstance(newer_than_days, int | float):
            raise ConfigError(f"checks[{index}].newer_than_days must be a number.")

        newer_than_days_float = float(newer_than_days)
        if newer_than_days_float < 0:
            raise ConfigError(f"checks[{index}].newer_than_days must be >= 0.")

        checks.append(
            FileNewerThanCheck(
                id=check_id,
                mode="file_newer_than",
                path=path_value,
                newer_than_days=newer_than_days_float,
            )
        )

    return AppConfig(checks=checks)
