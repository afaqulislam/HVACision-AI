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
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from ..config import Settings, settings as default_settings


class LLMUnavailable(Exception):
    """Raised when no provider is configured or the provider call fails."""


class LLMClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or default_settings

    @property
    def available(self) -> bool:
        return self.settings.ai_available

    def status(self) -> dict[str, object]:
        if not self.settings.ai_enabled:
            return {"available": False, "reason": "AI is disabled by configuration"}
        if not self.settings.google_api_key:
            return {"available": False, "reason": "No server-side API key configured"}
        return {
            "available": True,
            "provider": "gemini",
            "model": self.settings.gemini_model,
            "models": [self.settings.gemini_model],
        }

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.available:
            raise LLMUnavailable("No AI provider is configured on the server")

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
                    raise LLMUnavailable("The AI provider returned an empty response")
                return text
            except HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="ignore")[:300]
                errors.append(f"attempt {attempt}: HTTP {exc.code} {detail}")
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
                errors.append(f"attempt {attempt}: {exc}")
                if attempt < self.settings.ai_max_attempts:
                    time.sleep(min(2 ** (attempt - 1), 4))
                    continue
        raise LLMUnavailable("AI provider unavailable: " + " | ".join(errors[-2:]))
