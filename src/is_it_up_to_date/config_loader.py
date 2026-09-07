"""YAML configuration loading and validation."""

from __future__ import annotations

import re
from pathlib import Path
from typing import cast

import yaml

from is_it_up_to_date.config_types import (
    AppConfig,
    CheckConfig,
    FileNewerThanCheck,
    GoodSyncLastSyncNewerThanCheck,
    GSheetLastDateNewerThanCheck,
    NotificationsConfig,
    OnErrorNotificationConfig,
)

GOOGLE_SHEETS_URL_PATTERN = re.compile(r"^https?://docs\.google\.com/spreadsheets/d/[^/]+/")
COLUMN_PATTERN = re.compile(r"^[A-Za-z]+$")


class ConfigError(ValueError):
    """Raised when user configuration is invalid."""


def load_config(path: Path) -> AppConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ConfigError("Config root must be a mapping with key 'checks'.")
    raw_map = cast(dict[str, object], raw)

    checks_value = raw_map.get("checks")
    if not isinstance(checks_value, list):
        raise ConfigError("Config must contain a 'checks' list.")

    checks: list[CheckConfig] = []
    for index, item in enumerate(checks_value):
        if not isinstance(item, dict):
            raise ConfigError(f"checks[{index}] must be a mapping.")

        mode = item.get("mode")
        if mode == "file_newer_than":
            checks.append(_parse_file_newer_than_check(item, index))
            continue
        if mode == "gsheet_last_date_newer_than":
            checks.append(_parse_gsheet_last_date_newer_than_check(item, index))
            continue
        if mode == "goodsync_last_sync_newer_than":
            checks.append(_parse_goodsync_last_sync_newer_than_check(item, index))
            continue
        raise ConfigError(f"checks[{index}].mode '{mode}' is not supported.")

    notifications = _parse_notifications(raw_map.get("notifications"))
    config = AppConfig(checks=checks)
    if notifications is not None:
        config["notifications"] = notifications
    return config


def load_alarmer_key_for_error_notifications(path: Path) -> str | None:
    """Best-effort key extraction for error paths where full config may be invalid."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, yaml.YAMLError):
        return None
    if not isinstance(raw, dict):
        return None
    notifications = raw.get("notifications")
    if not isinstance(notifications, dict):
        return None
    on_error = notifications.get("on_error")
    if not isinstance(on_error, dict):
        return None
    key = on_error.get("alarmer_key")
    if not isinstance(key, str) or not key.strip():
        return None
    return key.strip()


def _parse_notifications(value: object) -> NotificationsConfig | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ConfigError("notifications must be a mapping.")

    on_error_value = value.get("on_error")
    notifications: NotificationsConfig = {}
    if on_error_value is None:
        return notifications
    if not isinstance(on_error_value, dict):
        raise ConfigError("notifications.on_error must be a mapping.")

    key = on_error_value.get("alarmer_key")
    if not isinstance(key, str) or not key.strip():
        raise ConfigError("notifications.on_error.alarmer_key must be a non-empty string.")
    notifications["on_error"] = OnErrorNotificationConfig(alarmer_key=key.strip())
    return notifications


def _parse_file_newer_than_check(item: dict[str, object], index: int) -> FileNewerThanCheck:
    check_id = item.get("id")
    path_value = item.get("path")
    newer_than_days = item.get("newer_than_days")

    if not isinstance(check_id, str) or not check_id:
        raise ConfigError(f"checks[{index}].id must be a non-empty string.")
    if not isinstance(path_value, str) or not path_value:
        raise ConfigError(f"checks[{index}].path must be a non-empty string.")
    if not isinstance(newer_than_days, int | float):
        raise ConfigError(f"checks[{index}].newer_than_days must be a number.")

    newer_than_days_float = float(newer_than_days)
    if newer_than_days_float < 0:
        raise ConfigError(f"checks[{index}].newer_than_days must be >= 0.")

    return FileNewerThanCheck(
        id=check_id,
        mode="file_newer_than",
        path=path_value,
        newer_than_days=newer_than_days_float,
    )


def _parse_gsheet_last_date_newer_than_check(
    item: dict[str, object], index: int
) -> GSheetLastDateNewerThanCheck:
    check_id = item.get("id")
    sheet_url = item.get("sheet_url")
    column = item.get("column")
    newer_than_days = item.get("newer_than_days")

    if not isinstance(check_id, str) or not check_id:
        raise ConfigError(f"checks[{index}].id must be a non-empty string.")
    if not isinstance(sheet_url, str) or not sheet_url:
        raise ConfigError(f"checks[{index}].sheet_url must be a non-empty string.")
    if GOOGLE_SHEETS_URL_PATTERN.match(sheet_url) is None:
        raise ConfigError(f"checks[{index}].sheet_url must be a Google Sheets URL.")
    if not isinstance(column, str) or not column:
        raise ConfigError(f"checks[{index}].column must be a non-empty string.")
    if COLUMN_PATTERN.match(column) is None:
        raise ConfigError(f"checks[{index}].column must contain only letters A-Z.")
    if not isinstance(newer_than_days, int | float):
        raise ConfigError(f"checks[{index}].newer_than_days must be a number.")

    newer_than_days_float = float(newer_than_days)
    if newer_than_days_float < 0:
        raise ConfigError(f"checks[{index}].newer_than_days must be >= 0.")

    return GSheetLastDateNewerThanCheck(
        id=check_id,
        mode="gsheet_last_date_newer_than",
        sheet_url=sheet_url,
        column=column.upper(),
        newer_than_days=newer_than_days_float,
    )


def _parse_goodsync_last_sync_newer_than_check(
    item: dict[str, object], index: int
) -> GoodSyncLastSyncNewerThanCheck:
    check_id = item.get("id")
    gsdata_path = item.get("gsdata_path")
    newer_than_days = item.get("newer_than_days")

    if not isinstance(check_id, str) or not check_id:
        raise ConfigError(f"checks[{index}].id must be a non-empty string.")
    if not isinstance(gsdata_path, str) or not gsdata_path:
        raise ConfigError(f"checks[{index}].gsdata_path must be a non-empty string.")
    if not isinstance(newer_than_days, int | float):
        raise ConfigError(f"checks[{index}].newer_than_days must be a number.")

    newer_than_days_float = float(newer_than_days)
    if newer_than_days_float < 0:
        raise ConfigError(f"checks[{index}].newer_than_days must be >= 0.")

    return GoodSyncLastSyncNewerThanCheck(
        id=check_id,
        mode="goodsync_last_sync_newer_than",
        gsdata_path=gsdata_path,
        newer_than_days=newer_than_days_float,
    )
