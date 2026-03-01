"""Typed configuration contracts for checks and notifications."""

from typing import Literal, NotRequired, TypedDict

Mode = Literal["file_newer_than"]


class FileNewerThanCheck(TypedDict):
    id: str
    mode: Literal["file_newer_than"]
    path: str
    newer_than_days: float


CheckConfig = FileNewerThanCheck


class OnErrorNotificationConfig(TypedDict):
    alarmer_key: str


class NotificationsConfig(TypedDict):
    on_error: NotRequired[OnErrorNotificationConfig]


class AppConfig(TypedDict):
    checks: list[CheckConfig]
    notifications: NotRequired[NotificationsConfig]
