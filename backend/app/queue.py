"""Redis-backed job queue for AI explanations.

Redis is optional in development; production uses it so that numeric results
are returned before any model call begins.
"""

from __future__ import annotations

import json
from typing import Any

from .config import settings

QUEUE_KEY = "hvacision:ai_jobs"
_client: Any = None


def client() -> Any:
    global _client
    if _client is None:
        import redis

        _client = redis.Redis.from_url(settings.redis_url or "", decode_responses=True)
    return _client


def enqueue(job_id: str) -> None:
    if settings.ai_job_mode != "redis":
        return
    client().rpush(QUEUE_KEY, json.dumps({"job_id": job_id}))


def dequeue(timeout_seconds: int = 5) -> str | None:
    if settings.ai_job_mode != "redis":
        return None
    item = client().blpop([QUEUE_KEY], timeout=timeout_seconds)
    if not item:
        return None
    try:
        return str(json.loads(item[1]).get("job_id"))
    except (ValueError, TypeError):
        return None
