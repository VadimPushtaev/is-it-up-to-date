"""CLI entrypoint for is-it-up-to-date."""

from __future__ import annotations

import argparse
from collections.abc import Sequence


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
    print(f"Scaffold CLI ready. Config: {args.config}")
    print("Check execution is not implemented yet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
