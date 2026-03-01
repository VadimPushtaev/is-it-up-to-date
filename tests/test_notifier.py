from __future__ import annotations

import pytest
import requests

from is_it_up_to_date import notifier


class _FakeResponse:
    def __init__(self, ok: bool) -> None:
        self.ok = ok


def test_send_alarmer_message_calls_expected_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_get(url: str, *, params: dict[str, str], timeout: float) -> _FakeResponse:
        seen["url"] = url
        seen["params"] = params
        seen["timeout"] = timeout
        return _FakeResponse(True)

    monkeypatch.setattr(requests, "get", fake_get)
    assert notifier.send_alarmer_message("k1", "hello") is True
    assert seen["url"] == notifier.ALARMBOT_URL
    assert seen["params"] == {"key": "k1", "message": "hello"}
    assert seen["timeout"] == 10.0


def test_send_alarmer_message_propagates_non_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_get(url: str, *, params: dict[str, str], timeout: float) -> _FakeResponse:
        return _FakeResponse(False)

    monkeypatch.setattr(requests, "get", fake_get)
    assert notifier.send_alarmer_message("k1", "hello") is False
