from __future__ import annotations

import os
from pathlib import Path

from is_it_up_to_date.config_types import AppConfig
from is_it_up_to_date.runner import run_checks


def _touch_with_mtime(path: Path, mtime: float) -> None:
    path.write_text("x", encoding="utf-8")
    os.utime(path, (mtime, mtime))


def test_file_newer_than_passes_when_recent(tmp_path: Path) -> None:
    now_ts = 10_000.0
    file_path = tmp_path / "fresh.txt"
    _touch_with_mtime(file_path, now_ts - 3600)

    config: AppConfig = {
        "checks": [
            {
                "id": "fresh",
                "mode": "file_newer_than",
                "path": str(file_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=now_ts)[0]
    assert result.ok is True


def test_file_newer_than_fails_when_too_old(tmp_path: Path) -> None:
    now_ts = 100_000.0
    file_path = tmp_path / "old.txt"
    _touch_with_mtime(file_path, now_ts - (3 * 24 * 60 * 60))

    config: AppConfig = {
        "checks": [
            {
                "id": "old",
                "mode": "file_newer_than",
                "path": str(file_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=now_ts)[0]
    assert result.ok is False


def test_file_newer_than_fails_when_missing(tmp_path: Path) -> None:
    missing = tmp_path / "missing.txt"
    config: AppConfig = {
        "checks": [
            {
                "id": "missing",
                "mode": "file_newer_than",
                "path": str(missing),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=1_000.0)[0]
    assert result.ok is False
