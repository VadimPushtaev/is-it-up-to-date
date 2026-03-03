"""Typed configuration contracts for checks and notifications."""

from typing import Literal, NotRequired, TypedDict

Mode = Literal["file_newer_than", "gsheet_last_date_newer_than"]


class FileNewerThanCheck(TypedDict):
    id: str
    mode: Literal["file_newer_than"]
    path: str
    newer_than_days: float


class GSheetLastDateNewerThanCheck(TypedDict):
    id: str
    mode: Literal["gsheet_last_date_newer_than"]
    sheet_url: str
    column: str
    newer_than_days: float


CheckConfig = FileNewerThanCheck | GSheetLastDateNewerThanCheck


class OnErrorNotificationConfig(TypedDict):
    alarmer_key: str


class NotificationsConfig(TypedDict):
    on_error: NotRequired[OnErrorNotificationConfig]


class AppConfig(TypedDict):
    checks: list[CheckConfig]
    notifications: NotRequired[NotificationsConfig]
