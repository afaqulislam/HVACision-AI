"""Provider failures must never leak raw HTTP details to the browser."""

from __future__ import annotations

import io
import json

import pytest
from urllib.error import HTTPError

from app.ai import LLMUnavailable
from app.ai.client import PUBLIC_AI_UNAVAILABLE, LLMClient
from app.config import Settings


def _settings() -> Settings:
    return Settings(
        _env_file=None,
        ai_enabled=True,
        google_api_key="test-key",
        ai_max_attempts=1,
    )


def _http_error() -> HTTPError:
    body = json.dumps(
        {
            "error": {
                "code": 503,
                "message": "This model is currently experiencing high demand.",
                "status": "UNAVAILABLE",
            }
        }
    ).encode()
    return HTTPError(
        "https://generativelanguage.googleapis.com/",
        503,
        "Service Unavailable",
        {},
        io.BytesIO(body),
    )


def test_provider_http_error_is_sanitized(monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    def fail(*args, **kwargs):
        raise _http_error()

    monkeypatch.setattr("app.ai.client.urlopen", fail)

    with caplog.at_level("ERROR", logger="hvacision.ai"):
        with pytest.raises(LLMUnavailable) as exc:
            LLMClient(_settings()).generate("system", "user")

    message = str(exc.value)
    assert message == PUBLIC_AI_UNAVAILABLE
    assert "503" not in message
    assert "high demand" not in message
    assert "attempt" not in message
    assert "UNAVAILABLE" not in message
    # Diagnostics remain available to operators in server logs only.
    assert "503" in caplog.text
    assert "high demand" in caplog.text
