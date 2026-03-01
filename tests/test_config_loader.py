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
