from __future__ import annotations

import os
from pathlib import Path

import requests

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
