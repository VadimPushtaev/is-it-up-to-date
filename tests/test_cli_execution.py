from __future__ import annotations

import os
import time
from pathlib import Path

from is_it_up_to_date.cli import main


def _write_config(path: Path, file_path: Path, days: float) -> None:
    path.write_text(
        "\n".join(
            [
                "checks:",
                "  - id: backup",
                "    mode: file_newer_than",
                f"    path: {file_path}",
                f"    newer_than_days: {days}",
                "",
            ]
        ),
        encoding="utf-8",
    )


def test_cli_returns_zero_when_check_passes(tmp_path: Path) -> None:
    now_ts = time.time()
    file_path = tmp_path / "backup.tar"
    file_path.write_text("ok", encoding="utf-8")
    os.utime(file_path, (now_ts - 120, now_ts - 120))

    cfg = tmp_path / "config.yaml"
    _write_config(cfg, file_path, 1.0)

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 0


def test_cli_returns_one_when_check_fails(tmp_path: Path) -> None:
    now_ts = time.time()
    file_path = tmp_path / "backup.tar"
    file_path.write_text("old", encoding="utf-8")
    os.utime(file_path, (now_ts - (10 * 24 * 60 * 60), now_ts - (10 * 24 * 60 * 60)))

    cfg = tmp_path / "config.yaml"
    _write_config(cfg, file_path, 1.0)

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 1


def test_cli_returns_two_on_invalid_config(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text("checks: not-a-list\n", encoding="utf-8")

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 2
