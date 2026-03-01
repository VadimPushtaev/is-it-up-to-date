"""CLI entrypoint for is-it-up-to-date."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

import requests

from is_it_up_to_date.config_loader import (
    ConfigError,
    load_alarmer_key_for_error_notifications,
    load_config,
)
from is_it_up_to_date.notifier import send_alarmer_message
from is_it_up_to_date.runner import run_checks

GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
RESET = "\033[0m"


def _use_color() -> bool:
    return sys.stdout.isatty() and os.getenv("NO_COLOR") is None


def _colorize(text: str, color: str) -> str:
    if not _use_color():
        return text
    return f"{color}{text}{RESET}"


def _get_alarmer_key(config: object) -> str | None:
    if not isinstance(config, dict):
        return None
    notifications = config.get("notifications")
    if not isinstance(notifications, dict):
        return None
    on_error = notifications.get("on_error")
    if not isinstance(on_error, dict):
        return None
    key = on_error.get("alarmer_key")
    if not isinstance(key, str) or not key.strip():
        return None
    return key.strip()


def _send_failure_notification(key: str, message: str) -> bool:
    return send_alarmer_message(key, message)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="is-it-up-to-date",
        description="Validate freshness checks described in a YAML config file.",
    )
    parser.add_argument(
        "-c",
        "--config",
        required=True,
        help="Path to YAML config file.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config_path = Path(args.config)
    notification_key: str | None = None
    try:
        config = load_config(config_path)
        notification_key = _get_alarmer_key(config)
    except FileNotFoundError:
        error_text = f"config file not found: {config_path}"
        print(f"{_colorize('ERROR', RED)}: {error_text}")
        key = load_alarmer_key_for_error_notifications(config_path)
        if key is not None:
            try:
                ok = _send_failure_notification(
                    key,
                    f"is-it-up-to-date runtime error\nConfig: {config_path}\nError: {error_text}",
                )
            except requests.RequestException as exc:
                print(f"{_colorize('ERROR', RED)}: notification failed: {exc}")
                return 2
            if not ok:
                print(f"{_colorize('ERROR', RED)}: notification failed: non-2xx response")
                return 2
        return 2
    except ConfigError as exc:
        error_text = f"invalid config: {exc}"
        print(f"{_colorize('ERROR', RED)}: {error_text}")
        key = load_alarmer_key_for_error_notifications(config_path)
        if key is not None:
            try:
                ok = _send_failure_notification(
                    key,
                    f"is-it-up-to-date runtime error\nConfig: {config_path}\nError: {error_text}",
                )
            except requests.RequestException as exc2:
                print(f"{_colorize('ERROR', RED)}: notification failed: {exc2}")
                return 2
            if not ok:
                print(f"{_colorize('ERROR', RED)}: notification failed: non-2xx response")
                return 2
        return 2

    results = run_checks(config)
    failed_results: list[str] = []
    failed = 0
    for result in results:
        status = "PASS" if result.ok else "FAIL"
        color = GREEN if result.ok else RED
        print(f"{_colorize(status, color)} [{result.id}] {result.mode}: {result.message}")
        if not result.ok:
            failed += 1
            failed_results.append(f"- [{result.id}] {result.mode}: {result.message}")

    if failed == 0:
        print(_colorize(f"All checks passed ({len(results)} total).", GREEN))
        return 0

    print(_colorize(f"{failed} check(s) failed out of {len(results)}.", YELLOW))
    if notification_key is not None:
        try:
            ok = _send_failure_notification(
                notification_key,
                "\n".join(
                    [
                        "is-it-up-to-date check failed",
                        f"Config: {config_path}",
                        "Failed checks:",
                        *failed_results,
                    ]
                ),
            )
        except requests.RequestException as exc:
            print(f"{_colorize('ERROR', RED)}: notification failed: {exc}")
            return 2
        if not ok:
            print(f"{_colorize('ERROR', RED)}: notification failed: non-2xx response")
            return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
