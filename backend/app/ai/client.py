"""Server-side LLM client.

Uses the Gemini REST API via the standard library so no model key or request
is ever exposed to the browser. The key is sent in the ``x-goog-api-key``
header (never in the URL, where it would leak into proxy/server logs).

A single reviewed model is pinned. Transient failures are retried with
exponential backoff; any remaining failure is surfaced as ``LLMUnavailable``
so callers fall back to deterministic grounded text. The numeric engine never
depends on this client.
"""

from __future__ import annotations

import json
import logging
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from ..config import Settings, settings as default_settings

logger = logging.getLogger("hvacision.ai")

# Only this message is allowed to leave the server. Raw HTTP status codes,
# provider JSON and retry details are logged server-side for diagnostics.
PUBLIC_AI_UNAVAILABLE = (
    "AI explanations are temporarily unavailable. The saved numbers and "
    "deterministic notes below are still valid."
)


def _provider_error(exc: HTTPError) -> str:
    """Extract a short reason for server logs only, never for the client."""
    try:
        raw = exc.read().decode("utf-8", errors="ignore")[:1000]
        payload = json.loads(raw)
        message = (payload.get("error") or {}).get("message") or raw
    except (ValueError, AttributeError):
        message = "provider request failed"
    return f"HTTP {exc.code}: {str(message)[:200]}"


class LLMUnavailable(Exception):
    """Public-safe failure; detailed causes are logged, never returned."""


class LLMClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or default_settings

    @property
    def available(self) -> bool:
        return self.settings.ai_available

    def status(self) -> dict[str, object]:
        if not self.settings.ai_enabled:
            return {"available": False, "reason": "AI explanations are disabled in this deployment"}
        if not self.settings.google_api_key:
            return {"available": False, "reason": "AI explanations are unavailable in this deployment"}
        return {
            "available": True,
            "provider": "gemini",
            "model": self.settings.gemini_model,
            "models": [self.settings.gemini_model],
        }

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.available:
            raise LLMUnavailable(PUBLIC_AI_UNAVAILABLE)

        key = self.settings.google_api_key or ""
        model = quote(self.settings.gemini_model, safe="")
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 700},
        }
        request = Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            },
            method="POST",
        )

        errors: list[str] = []
        for attempt in range(1, max(1, self.settings.ai_max_attempts) + 1):
            try:
                with urlopen(request, timeout=self.settings.ai_timeout_seconds) as response:
                    data = json.loads(response.read().decode("utf-8"))
                text = "".join(
                    part.get("text", "")
                    for candidate in data.get("candidates", [])
                    for part in candidate.get("content", {}).get("parts", [])
                ).strip()
                if not text:
                    logger.error("AI provider returned an empty response")
                    raise LLMUnavailable(PUBLIC_AI_UNAVAILABLE)
                return text
            except HTTPError as exc:
                errors.append(f"attempt {attempt}: {_provider_error(exc)}")
                # Permanent failures must not be retried.
                if exc.code in (400, 401, 403, 404):
                    break
                if exc.code == 429 and attempt < self.settings.ai_max_attempts:
                    time.sleep(min(2 ** (attempt - 1), 4))
                    continue
                if attempt < self.settings.ai_max_attempts:
                    time.sleep(min(2 ** (attempt - 1), 4))
                    continue
            except (URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
                errors.append(f"attempt {attempt}: {type(exc).__name__}: {exc}")
                if attempt < self.settings.ai_max_attempts:
                    time.sleep(min(2 ** (attempt - 1), 4))
                    continue
        logger.error(
            "AI provider request failed after %d attempt(s): %s",
            max(1, self.settings.ai_max_attempts),
            " | ".join(errors[-2:]),
        )
        raise LLMUnavailable(PUBLIC_AI_UNAVAILABLE)
