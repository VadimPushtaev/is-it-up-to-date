from __future__ import annotations

from pathlib import Path

import yaml


def test_example_config_contains_file_newer_than_mode() -> None:
    config_path = Path(__file__).resolve().parents[1] / "config.example.yaml"
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    assert isinstance(data, dict)
    checks = data.get("checks")
    assert isinstance(checks, list)

    modes = {item["mode"] for item in checks if isinstance(item, dict) and "mode" in item}
    assert "file_newer_than" in modes
    assert "gsheet_last_date_newer_than" in modes
    assert "goodsync_last_sync_newer_than" in modes
