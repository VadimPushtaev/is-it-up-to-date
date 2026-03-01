"""Execution engine for freshness checks."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from is_it_up_to_date.config_types import AppConfig, FileNewerThanCheck

SECONDS_PER_DAY = 24 * 60 * 60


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
        results.append(_run_file_newer_than_check(check, current_ts))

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
