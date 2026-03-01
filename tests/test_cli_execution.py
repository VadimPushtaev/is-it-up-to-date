from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from is_it_up_to_date.cli import main


def _write_config(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")


def _build_check_config(file_path: Path, days: float) -> str:
    return "\n".join(
        [
            "checks:",
            "  - id: backup",
            "    mode: file_newer_than",
            f"    path: {file_path}",
            f"    newer_than_days: {days}",
            "",
        ]
    )


def test_cli_returns_zero_when_check_passes(tmp_path: Path) -> None:
    now_ts = time.time()
    file_path = tmp_path / "backup.tar"
    file_path.write_text("ok", encoding="utf-8")
    os.utime(file_path, (now_ts - 120, now_ts - 120))

    cfg = tmp_path / "config.yaml"
    _write_config(cfg, _build_check_config(file_path, 1.0))

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 0


def test_cli_returns_one_when_check_fails(tmp_path: Path) -> None:
    now_ts = time.time()
    file_path = tmp_path / "backup.tar"
    file_path.write_text("old", encoding="utf-8")
    os.utime(file_path, (now_ts - (10 * 24 * 60 * 60), now_ts - (10 * 24 * 60 * 60)))

    cfg = tmp_path / "config.yaml"
    _write_config(cfg, _build_check_config(file_path, 1.0))

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 1


def test_cli_returns_two_on_invalid_config(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text("checks: not-a-list\n", encoding="utf-8")

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 2


def test_cli_sends_notification_on_check_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    now_ts = time.time()
    file_path = tmp_path / "backup.tar"
    file_path.write_text("old", encoding="utf-8")
    os.utime(file_path, (now_ts - (10 * 24 * 60 * 60), now_ts - (10 * 24 * 60 * 60)))

    cfg = tmp_path / "config.yaml"
    _write_config(
        cfg,
        "\n".join(
            [
                _build_check_config(file_path, 1.0).rstrip(),
                "notifications:",
                "  on_error:",
                "    alarmer_key: test-key",
                "",
            ]
        ),
    )

    sent_messages: list[str] = []

    def fake_send(key: str, message: str) -> bool:
        assert key == "test-key"
        sent_messages.append(message)
        return True

    monkeypatch.setattr("is_it_up_to_date.cli._send_failure_notification", fake_send)

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 1
    assert len(sent_messages) == 1
    assert "check failed" in sent_messages[0]


def test_cli_returns_two_when_notification_delivery_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    now_ts = time.time()
    file_path = tmp_path / "backup.tar"
    file_path.write_text("old", encoding="utf-8")
    os.utime(file_path, (now_ts - (10 * 24 * 60 * 60), now_ts - (10 * 24 * 60 * 60)))

    cfg = tmp_path / "config.yaml"
    _write_config(
        cfg,
        "\n".join(
            [
                _build_check_config(file_path, 1.0).rstrip(),
                "notifications:",
                "  on_error:",
                "    alarmer_key: test-key",
                "",
            ]
        ),
    )

    monkeypatch.setattr("is_it_up_to_date.cli._send_failure_notification", lambda *_: False)

    exit_code = main(["-c", str(cfg)])
    assert exit_code == 2


def test_cli_uses_notification_on_config_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    cfg = tmp_path / "config.yaml"
    _write_config(
        cfg,
        "\n".join(
            [
                "checks: not-a-list",
                "notifications:",
                "  on_error:",
                "    alarmer_key: test-key",
                "",
            ]
        ),
    )
    sent_messages: list[str] = []

    def fake_send(key: str, message: str) -> bool:
        assert key == "test-key"
        sent_messages.append(message)
        return True

    monkeypatch.setattr("is_it_up_to_date.cli._send_failure_notification", fake_send)
    exit_code = main(["-c", str(cfg)])

    assert exit_code == 2
    assert len(sent_messages) == 1
    assert "runtime error" in sent_messages[0]
