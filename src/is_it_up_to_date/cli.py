"""CLI entrypoint for is-it-up-to-date."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from is_it_up_to_date.config_loader import ConfigError, load_config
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
    try:
        config = load_config(config_path)
    except FileNotFoundError:
        print(f"{_colorize('ERROR', RED)}: config file not found: {config_path}")
        return 2
    except ConfigError as exc:
        print(f"{_colorize('ERROR', RED)}: invalid config: {exc}")
        return 2

    results = run_checks(config)
    failed = 0
    for result in results:
        status = "PASS" if result.ok else "FAIL"
        color = GREEN if result.ok else RED
        print(f"{_colorize(status, color)} [{result.id}] {result.mode}: {result.message}")
        if not result.ok:
            failed += 1

    if failed == 0:
        print(_colorize(f"All checks passed ({len(results)} total).", GREEN))
        return 0

    print(_colorize(f"{failed} check(s) failed out of {len(results)}.", YELLOW))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
