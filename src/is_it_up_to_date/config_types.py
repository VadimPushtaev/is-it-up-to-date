"""Typed configuration contracts for check definitions."""

from typing import Literal, TypedDict

Mode = Literal["file_newer_than"]


class FileNewerThanCheck(TypedDict):
    id: str
    mode: Literal["file_newer_than"]
    path: str
    newer_than_days: float


CheckConfig = FileNewerThanCheck


class AppConfig(TypedDict):
    checks: list[CheckConfig]
