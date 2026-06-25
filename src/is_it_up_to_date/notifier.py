"""Notification transport for AlarmerBot (Telegram gateway)."""

from __future__ import annotations

import requests

ALARMBOT_URL = "https://alarmerbot.getmy.dev/"


def send_alarmer_message(key: str, text: str, timeout_seconds: float = 10.0) -> bool:
    response = requests.get(
        ALARMBOT_URL,
        params={"key": key, "message": text},
        timeout=timeout_seconds,
    )
    return bool(response.ok)
