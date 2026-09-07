from __future__ import annotations

from pathlib import Path

import pytest

from is_it_up_to_date.config_loader import (
    ConfigError,
    load_alarmer_key_for_error_notifications,
    load_config,
)


def test_load_config_parses_notifications(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: backup",
                "    mode: file_newer_than",
                "    path: /tmp/backup.tar",
                "    newer_than_days: 7",
                "notifications:",
                "  on_error:",
                "    alarmer_key: abc123",
                "",
            ]
        ),
        encoding="utf-8",
    )
    config = load_config(cfg)
    assert config["notifications"]["on_error"]["alarmer_key"] == "abc123"


def test_load_config_parses_gsheet_last_date_newer_than(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: sheet-date",
                "    mode: gsheet_last_date_newer_than",
                "    sheet_url: https://docs.google.com/spreadsheets/d/spreadsheet123/edit#gid=999",
                "    column: a",
                "    newer_than_days: 3",
                "",
            ]
        ),
        encoding="utf-8",
    )

    config = load_config(cfg)
    check = config["checks"][0]
    assert check["mode"] == "gsheet_last_date_newer_than"
    assert check["column"] == "A"


def test_load_config_parses_goodsync_last_sync_newer_than(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: goodsync",
                "    mode: goodsync_last_sync_newer_than",
                "    gsdata_path: /tmp/_gsdata_",
                "    newer_than_days: 0.5",
                "",
            ]
        ),
        encoding="utf-8",
    )

    config = load_config(cfg)
    check = config["checks"][0]
    assert check["mode"] == "goodsync_last_sync_newer_than"
    assert check["gsdata_path"] == "/tmp/_gsdata_"
    assert check["newer_than_days"] == 0.5


def test_load_config_rejects_invalid_sheet_url(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: sheet-date",
                "    mode: gsheet_last_date_newer_than",
                "    sheet_url: https://example.com/not-google-sheet",
                "    column: A",
                "    newer_than_days: 3",
                "",
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="sheet_url must be a Google Sheets URL"):
        load_config(cfg)


def test_load_config_rejects_invalid_column(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: sheet-date",
                "    mode: gsheet_last_date_newer_than",
                "    sheet_url: https://docs.google.com/spreadsheets/d/spreadsheet123/edit#gid=999",
                "    column: A1",
                "    newer_than_days: 3",
                "",
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="column must contain only letters A-Z"):
        load_config(cfg)


def test_load_config_rejects_invalid_gsheet_newer_than_days(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: sheet-date",
                "    mode: gsheet_last_date_newer_than",
                "    sheet_url: https://docs.google.com/spreadsheets/d/spreadsheet123/edit#gid=999",
                "    column: A",
                "    newer_than_days: -1",
                "",
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="newer_than_days must be >= 0"):
        load_config(cfg)


def test_load_config_rejects_empty_goodsync_gsdata_path(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: goodsync",
                "    mode: goodsync_last_sync_newer_than",
                "    gsdata_path: ''",
                "    newer_than_days: 1",
                "",
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="gsdata_path must be a non-empty string"):
        load_config(cfg)


def test_load_config_rejects_invalid_goodsync_newer_than_days(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: goodsync",
                "    mode: goodsync_last_sync_newer_than",
                "    gsdata_path: /tmp/_gsdata_",
                "    newer_than_days: -1",
                "",
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="newer_than_days must be >= 0"):
        load_config(cfg)


def test_load_config_rejects_invalid_notification_shape(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: backup",
                "    mode: file_newer_than",
                "    path: /tmp/backup.tar",
                "    newer_than_days: 7",
                "notifications:",
                "  on_error: hello",
                "",
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ConfigError):
        load_config(cfg)


def test_load_alarmer_key_best_effort_returns_none_on_bad_yaml(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text("notifications: [", encoding="utf-8")
    assert load_alarmer_key_for_error_notifications(cfg) is None
