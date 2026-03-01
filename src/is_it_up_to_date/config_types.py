"""Typed configuration contracts for check definitions."""

from typing import Literal, NotRequired, TypedDict

Mode = Literal["file_newer_than", "xlsx_newest_date_max_age"]


class FileNewerThanCheck(TypedDict):
    id: str
    mode: Literal["file_newer_than"]
    path: str
    newer_than: str


class XlsxNewestDateMaxAgeCheck(TypedDict):
    id: str
    mode: Literal["xlsx_newest_date_max_age"]
    path: str
    max_age_days: int
    sheet: NotRequired[str]
    column: NotRequired[str]


CheckConfig = FileNewerThanCheck | XlsxNewestDateMaxAgeCheck


class AppConfig(TypedDict):
    checks: list[CheckConfig]
