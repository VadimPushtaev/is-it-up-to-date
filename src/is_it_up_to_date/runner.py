"""Execution engine for freshness checks."""

from __future__ import annotations

import csv
import io
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

from is_it_up_to_date.config_types import (
    AppConfig,
    FileNewerThanCheck,
    GoodSyncLastSyncNewerThanCheck,
    GSheetLastDateNewerThanCheck,
)

SECONDS_PER_DAY = 24 * 60 * 60
SPREADSHEET_ID_PATTERN = re.compile(r"/spreadsheets/d/([^/]+)")
GOODSYNC_SYNC_COMPLETE_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}): == Sync Complete\b"
)
DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%m/%d/%Y",
    "%d/%m/%Y",
    "%d.%m.%Y",
    "%m.%d.%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y/%m/%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
)


@dataclass(frozen=True)
class CheckResult:
    id: str
    mode: str
    ok: bool
    message: str


def run_checks(config: AppConfig, now_ts: float | None = None) -> list[CheckResult]:
    current_ts = time.time() if now_ts is None else now_ts
    results: list[CheckResult] = []

    for check in config["checks"]:
        if check["mode"] == "file_newer_than":
            results.append(_run_file_newer_than_check(check, current_ts))
            continue
        if check["mode"] == "gsheet_last_date_newer_than":
            results.append(_run_gsheet_last_date_newer_than_check(check, current_ts))
            continue
        results.append(_run_goodsync_last_sync_newer_than_check(check, current_ts))

    return results


def _run_file_newer_than_check(check: FileNewerThanCheck, now_ts: float) -> CheckResult:
    path = Path(check["path"])
    if not path.exists():
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message=f"file does not exist: {path}",
        )

    stat = path.stat()
    threshold_ts = now_ts - (check["newer_than_days"] * SECONDS_PER_DAY)
    age_seconds = max(0.0, now_ts - stat.st_mtime)
    if stat.st_mtime >= threshold_ts:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=True,
            message=(
                f"mtime is recent enough: age={age_seconds / SECONDS_PER_DAY:.2f}d "
                f"<= {check['newer_than_days']:.2f}d"
            ),
        )

    return CheckResult(
        id=check["id"],
        mode=check["mode"],
        ok=False,
        message=(
            f"mtime is too old: age={age_seconds / SECONDS_PER_DAY:.2f}d "
            f"> {check['newer_than_days']:.2f}d"
        ),
    )


def _run_gsheet_last_date_newer_than_check(
    check: GSheetLastDateNewerThanCheck, now_ts: float
) -> CheckResult:
    spreadsheet_id, gid = _extract_google_sheet_parts(check["sheet_url"])
    if spreadsheet_id is None:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message="sheet URL is invalid: could not extract spreadsheet id",
        )

    export_url = (
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv&gid={gid}"
    )

    try:
        response = requests.get(export_url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message=f"failed to fetch sheet CSV: {exc}",
        )

    column_index = _column_letters_to_index(check["column"])
    last_parsed: tuple[int, str, float] | None = None
    reader = csv.reader(io.StringIO(response.text))
    for row_number, row in enumerate(reader, start=1):
        if column_index >= len(row):
            continue
        cell_value = row[column_index].strip()
        if not cell_value:
            continue

        parsed = _parse_cell_datetime(cell_value)
        if parsed is None:
            continue

        parsed_ts = parsed.timestamp()
        last_parsed = (row_number, parsed.date().isoformat(), parsed_ts)

    if last_parsed is None:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message=f"no parseable dates found in column {check['column']}",
        )

    row_number, parsed_date, parsed_ts = last_parsed
    age_seconds = max(0.0, now_ts - parsed_ts)
    threshold_ts = now_ts - (check["newer_than_days"] * SECONDS_PER_DAY)
    if parsed_ts >= threshold_ts:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=True,
            message=(
                f"last parseable date row={row_number} value={parsed_date} is recent enough: "
                f"age={age_seconds / SECONDS_PER_DAY:.2f}d <= {check['newer_than_days']:.2f}d"
            ),
        )

    return CheckResult(
        id=check["id"],
        mode=check["mode"],
        ok=False,
        message=(
            f"last parseable date row={row_number} value={parsed_date} is too old: "
            f"age={age_seconds / SECONDS_PER_DAY:.2f}d > {check['newer_than_days']:.2f}d"
        ),
    )


def _run_goodsync_last_sync_newer_than_check(
    check: GoodSyncLastSyncNewerThanCheck, now_ts: float
) -> CheckResult:
    gsdata_path = Path(check["gsdata_path"])
    if not gsdata_path.exists():
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message=f"GoodSync _gsdata_ directory does not exist: {gsdata_path}",
        )
    if not gsdata_path.is_dir():
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message=f"GoodSync _gsdata_ path is not a directory: {gsdata_path}",
        )

    log_paths = sorted(gsdata_path.glob("*.log"))
    if not log_paths:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message=f"no GoodSync log files found in: {gsdata_path}",
        )

    latest_sync: tuple[float, str, Path] | None = None
    for log_path in log_paths:
        try:
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            return CheckResult(
                id=check["id"],
                mode=check["mode"],
                ok=False,
                message=f"failed to read GoodSync log {log_path}: {exc}",
            )

        for line in log_text.splitlines():
            parsed = _parse_goodsync_sync_complete_datetime(line)
            if parsed is None:
                continue
            parsed_ts = parsed.timestamp()
            if latest_sync is None or parsed_ts > latest_sync[0]:
                latest_sync = (parsed_ts, parsed.strftime("%Y-%m-%d %H:%M:%S"), log_path)

    if latest_sync is None:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=False,
            message=f"no GoodSync completed sync entries found in: {gsdata_path}",
        )

    latest_sync_ts, latest_sync_value, latest_sync_log = latest_sync
    age_seconds = max(0.0, now_ts - latest_sync_ts)
    threshold_ts = now_ts - (check["newer_than_days"] * SECONDS_PER_DAY)
    if latest_sync_ts >= threshold_ts:
        return CheckResult(
            id=check["id"],
            mode=check["mode"],
            ok=True,
            message=(
                f"last GoodSync completed sync value={latest_sync_value} "
                f"log={latest_sync_log.name} is recent enough: "
                f"age={age_seconds / SECONDS_PER_DAY:.2f}d <= {check['newer_than_days']:.2f}d"
            ),
        )

    return CheckResult(
        id=check["id"],
        mode=check["mode"],
        ok=False,
        message=(
            f"last GoodSync completed sync value={latest_sync_value} "
            f"log={latest_sync_log.name} is too old: "
            f"age={age_seconds / SECONDS_PER_DAY:.2f}d > {check['newer_than_days']:.2f}d"
        ),
    )


def _extract_google_sheet_parts(sheet_url: str) -> tuple[str | None, str]:
    parsed = urlparse(sheet_url)
    match = SPREADSHEET_ID_PATTERN.search(parsed.path)
    spreadsheet_id = match.group(1) if match is not None else None

    query_gid = parse_qs(parsed.query).get("gid")
    if query_gid and query_gid[0]:
        return spreadsheet_id, query_gid[0]

    fragment_gid = parse_qs(parsed.fragment).get("gid")
    if fragment_gid and fragment_gid[0]:
        return spreadsheet_id, fragment_gid[0]

    return spreadsheet_id, "0"


def _column_letters_to_index(column: str) -> int:
    index = 0
    for char in column:
        index = (index * 26) + (ord(char) - ord("A") + 1)
    return index - 1


def _parse_cell_datetime(value: str) -> datetime | None:
    stripped = value.strip()
    if not stripped:
        return None

    iso_candidate = stripped
    if iso_candidate.endswith("Z"):
        iso_candidate = f"{iso_candidate[:-1]}+00:00"

    try:
        return _normalize_datetime(datetime.fromisoformat(iso_candidate))
    except ValueError:
        pass

    for date_format in DATE_FORMATS:
        try:
            return _normalize_datetime(datetime.strptime(stripped, date_format))
        except ValueError:
            continue

    return None


def _parse_goodsync_sync_complete_datetime(line: str) -> datetime | None:
    match = GOODSYNC_SYNC_COMPLETE_PATTERN.match(line)
    if match is None:
        return None

    try:
        return datetime.strptime(match.group("timestamp"), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def _normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
