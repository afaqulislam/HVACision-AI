"""Number grounding guardrail (PRD metric M8).

No numeric literal may appear in AI-generated text unless that number is
already present in the saved calculation record. If the guard fails, the
caller replaces the answer with a deterministic, grounded response.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

NUMBER_RE = re.compile(r"(?<![\w.])([-+]?\d[\d,]*(?:\.\d+)?)")


def _iter_numbers(value: Any) -> Iterable[float]:
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        yield float(value)
        return
    if isinstance(value, str):
        for match in NUMBER_RE.finditer(value):
            try:
                yield float(match.group(1).replace(",", ""))
            except ValueError:
                continue
        return
    if isinstance(value, dict):
        for item in value.values():
            yield from _iter_numbers(item)
        return
    if isinstance(value, (list, tuple, set)):
        for item in value:
            yield from _iter_numbers(item)


def allowed_numbers(record: dict[str, Any]) -> set[float]:
    """All numeric values present in a saved result (including text fields)."""
    values = set(_iter_numbers(record))
    values.update((0.0, 1.0))
    return values


def has_ungrounded_number(text: str, record: dict[str, Any]) -> bool:
    """Return True when AI text contains a number absent from the saved result."""
    allowed = allowed_numbers(record)
    for match in NUMBER_RE.finditer(text or ""):
        try:
            value = float(match.group(1).replace(",", ""))
        except ValueError:
            continue
        if not any(abs(value - known) <= 0.011 for known in allowed):
            return True
    return False


def grounded_or_fallback(text: str, record: dict[str, Any], fallback: str) -> tuple[str, bool]:
    """Return (safe_text, used_model_text)."""
    if has_ungrounded_number(text, record):
        return fallback, False
    return text, True
