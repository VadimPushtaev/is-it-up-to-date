from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import requests

from is_it_up_to_date.config_types import AppConfig
from is_it_up_to_date.runner import run_checks


def _touch_with_mtime(path: Path, mtime: float) -> None:
    path.write_text("x", encoding="utf-8")
    os.utime(path, (mtime, mtime))


def _local_ts(value: str) -> float:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").timestamp()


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


def test_gsheet_last_date_newer_than_passes_when_recent(monkeypatch) -> None:
    requested_urls: list[str] = []

    class FakeResponse:
        text = "Date\n2026-03-01\n"

        def raise_for_status(self) -> None:
            return None

    def fake_get(url: str, timeout: int) -> FakeResponse:
        assert timeout == 10
        requested_urls.append(url)
        return FakeResponse()

    monkeypatch.setattr("is_it_up_to_date.runner.requests.get", fake_get)

    config: AppConfig = {
        "checks": [
            {
                "id": "sheet",
                "mode": "gsheet_last_date_newer_than",
                "sheet_url": "https://docs.google.com/spreadsheets/d/spreadsheet123/edit#gid=222",
                "column": "A",
                "newer_than_days": 5.0,
            }
        ]
    }

    now_ts = 1_772_366_400.0  # 2026-03-03T00:00:00Z
    result = run_checks(config, now_ts=now_ts)[0]

    assert result.ok is True
    assert requested_urls == [
        "https://docs.google.com/spreadsheets/d/spreadsheet123/export?format=csv&gid=222"
    ]


def test_gsheet_last_date_newer_than_fails_when_too_old(monkeypatch) -> None:
    class FakeResponse:
        text = "Date\n2025-12-01\n"

        def raise_for_status(self) -> None:
            return None

    monkeypatch.setattr(
        "is_it_up_to_date.runner.requests.get", lambda *_args, **_kwargs: FakeResponse()
    )

    config: AppConfig = {
        "checks": [
            {
                "id": "sheet",
                "mode": "gsheet_last_date_newer_than",
                "sheet_url": "https://docs.google.com/spreadsheets/d/spreadsheet123/edit#gid=1",
                "column": "A",
                "newer_than_days": 5.0,
            }
        ]
    }

    now_ts = 1_772_366_400.0  # 2026-03-03T00:00:00Z
    result = run_checks(config, now_ts=now_ts)[0]

    assert result.ok is False
    assert "is too old" in result.message


def test_gsheet_last_date_newer_than_ignores_non_parseable_cells(monkeypatch) -> None:
    class FakeResponse:
        text = "Date\nnot a date\n2026-03-02\nignored\n"

        def raise_for_status(self) -> None:
            return None

    monkeypatch.setattr(
        "is_it_up_to_date.runner.requests.get", lambda *_args, **_kwargs: FakeResponse()
    )

    config: AppConfig = {
        "checks": [
            {
                "id": "sheet",
                "mode": "gsheet_last_date_newer_than",
                "sheet_url": "https://docs.google.com/spreadsheets/d/spreadsheet123/edit#gid=1",
                "column": "A",
                "newer_than_days": 5.0,
            }
        ]
    }

    now_ts = 1_772_366_400.0  # 2026-03-03T00:00:00Z
    result = run_checks(config, now_ts=now_ts)[0]

    assert result.ok is True
    assert "value=2026-03-02" in result.message


def test_gsheet_last_date_newer_than_fails_when_no_parseable_dates(monkeypatch) -> None:
    class FakeResponse:
        text = "Date\nhello\nworld\n"

        def raise_for_status(self) -> None:
            return None

    monkeypatch.setattr(
        "is_it_up_to_date.runner.requests.get", lambda *_args, **_kwargs: FakeResponse()
    )

    config: AppConfig = {
        "checks": [
            {
                "id": "sheet",
                "mode": "gsheet_last_date_newer_than",
                "sheet_url": "https://docs.google.com/spreadsheets/d/spreadsheet123/edit",
                "column": "A",
                "newer_than_days": 5.0,
            }
        ]
    }

    result = run_checks(config, now_ts=1_772_366_400.0)[0]

    assert result.ok is False
    assert "no parseable dates found" in result.message


def test_gsheet_last_date_newer_than_fails_on_http_error(monkeypatch) -> None:
    class FakeResponse:
        text = ""

        def raise_for_status(self) -> None:
            raise requests.HTTPError("403 Client Error")

    monkeypatch.setattr(
        "is_it_up_to_date.runner.requests.get", lambda *_args, **_kwargs: FakeResponse()
    )

    config: AppConfig = {
        "checks": [
            {
                "id": "sheet",
                "mode": "gsheet_last_date_newer_than",
                "sheet_url": "https://docs.google.com/spreadsheets/d/spreadsheet123/edit",
                "column": "A",
                "newer_than_days": 5.0,
            }
        ]
    }

    result = run_checks(config, now_ts=1_772_366_400.0)[0]

    assert result.ok is False
    assert "failed to fetch sheet CSV" in result.message


def test_gsheet_last_date_newer_than_defaults_gid_to_zero(monkeypatch) -> None:
    requested_urls: list[str] = []

    class FakeResponse:
        text = "Date\n2026-03-03\n"

        def raise_for_status(self) -> None:
            return None

    def fake_get(url: str, timeout: int) -> FakeResponse:
        assert timeout == 10
        requested_urls.append(url)
        return FakeResponse()

    monkeypatch.setattr("is_it_up_to_date.runner.requests.get", fake_get)

    config: AppConfig = {
        "checks": [
            {
                "id": "sheet",
                "mode": "gsheet_last_date_newer_than",
                "sheet_url": "https://docs.google.com/spreadsheets/d/spreadsheet123/edit",
                "column": "A",
                "newer_than_days": 5.0,
            }
        ]
    }

    result = run_checks(config, now_ts=1_772_366_400.0)[0]

    assert result.ok is True
    assert requested_urls == [
        "https://docs.google.com/spreadsheets/d/spreadsheet123/export?format=csv&gid=0"
    ]


def test_goodsync_last_sync_newer_than_passes_when_recent(tmp_path: Path) -> None:
    gsdata_path = tmp_path / "_gsdata_"
    gsdata_path.mkdir()
    (gsdata_path / "2026-0721-114518-host-job.log").write_text(
        "\n".join(
            [
                "2026-07-21 11:46:20: == Sync Started by User Command",
                "2026-07-21 11:46:33: == Sync Complete. Time: 00:00:13, OK: 54, Errors: 0",
                "",
            ]
        ),
        encoding="utf-8",
    )
    config: AppConfig = {
        "checks": [
            {
                "id": "goodsync",
                "mode": "goodsync_last_sync_newer_than",
                "gsdata_path": str(gsdata_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=_local_ts("2026-07-21 12:00:00"))[0]

    assert result.ok is True
    assert "value=2026-07-21 11:46:33" in result.message


def test_goodsync_last_sync_newer_than_fails_when_too_old(tmp_path: Path) -> None:
    gsdata_path = tmp_path / "_gsdata_"
    gsdata_path.mkdir()
    (gsdata_path / "2026-0720-100000-host-job.log").write_text(
        "2026-07-20 10:00:00: == Sync Complete. Time: 00:00:03, OK: 37, Errors: 0\n",
        encoding="utf-8",
    )
    config: AppConfig = {
        "checks": [
            {
                "id": "goodsync",
                "mode": "goodsync_last_sync_newer_than",
                "gsdata_path": str(gsdata_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=_local_ts("2026-07-22 12:00:00"))[0]

    assert result.ok is False
    assert "is too old" in result.message


def test_goodsync_last_sync_newer_than_fails_when_path_missing(tmp_path: Path) -> None:
    config: AppConfig = {
        "checks": [
            {
                "id": "goodsync",
                "mode": "goodsync_last_sync_newer_than",
                "gsdata_path": str(tmp_path / "missing" / "_gsdata_"),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=_local_ts("2026-07-21 12:00:00"))[0]

    assert result.ok is False
    assert "does not exist" in result.message


def test_goodsync_last_sync_newer_than_fails_when_path_is_not_directory(
    tmp_path: Path,
) -> None:
    gsdata_path = tmp_path / "_gsdata_"
    gsdata_path.write_text("not a directory", encoding="utf-8")
    config: AppConfig = {
        "checks": [
            {
                "id": "goodsync",
                "mode": "goodsync_last_sync_newer_than",
                "gsdata_path": str(gsdata_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=_local_ts("2026-07-21 12:00:00"))[0]

    assert result.ok is False
    assert "not a directory" in result.message


def test_goodsync_last_sync_newer_than_fails_when_no_logs(tmp_path: Path) -> None:
    gsdata_path = tmp_path / "_gsdata_"
    gsdata_path.mkdir()
    config: AppConfig = {
        "checks": [
            {
                "id": "goodsync",
                "mode": "goodsync_last_sync_newer_than",
                "gsdata_path": str(gsdata_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=_local_ts("2026-07-21 12:00:00"))[0]

    assert result.ok is False
    assert "no GoodSync log files found" in result.message


def test_goodsync_last_sync_newer_than_fails_without_completed_sync_lines(
    tmp_path: Path,
) -> None:
    gsdata_path = tmp_path / "_gsdata_"
    gsdata_path.mkdir()
    (gsdata_path / "2026-0721-114518-host-job.log").write_text(
        "\n".join(
            [
                "2026-07-21 11:45:18: -- Analysis Started by User Command",
                "2026-07-21 11:46:20: == Sync Started by User Command",
                "",
            ]
        ),
        encoding="utf-8",
    )
    config: AppConfig = {
        "checks": [
            {
                "id": "goodsync",
                "mode": "goodsync_last_sync_newer_than",
                "gsdata_path": str(gsdata_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=_local_ts("2026-07-21 12:00:00"))[0]

    assert result.ok is False
    assert "no GoodSync completed sync entries found" in result.message


def test_goodsync_last_sync_newer_than_uses_newest_completed_sync_across_logs(
    tmp_path: Path,
) -> None:
    gsdata_path = tmp_path / "_gsdata_"
    gsdata_path.mkdir()
    (gsdata_path / "old.log").write_text(
        "2026-07-20 11:46:33: == Sync Complete. Time: 00:00:13, OK: 54, Errors: 0\n",
        encoding="utf-8",
    )
    (gsdata_path / "new.log").write_text(
        "2026-07-21 11:40:21: == Sync Complete. Time: 00:00:03, OK: 37, Errors: 0\n",
        encoding="utf-8",
    )
    config: AppConfig = {
        "checks": [
            {
                "id": "goodsync",
                "mode": "goodsync_last_sync_newer_than",
                "gsdata_path": str(gsdata_path),
                "newer_than_days": 1.0,
            }
        ]
    }

    result = run_checks(config, now_ts=_local_ts("2026-07-21 12:00:00"))[0]

    assert result.ok is True
    assert "value=2026-07-21 11:40:21" in result.message
    assert "log=new.log" in result.message
