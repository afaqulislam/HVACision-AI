"""Lightweight Prometheus metrics.

Metrics are optional at import time so a missing dependency never prevents the
API from starting. They are exposed at ``/metrics`` for scraping.
"""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUESTS_TOTAL = Counter(
    "hvacision_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "hvacision_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)
AI_JOBS_TOTAL = Counter(
    "hvacision_ai_jobs_total",
    "AI explanation jobs by outcome",
    ["status"],
)
CALCULATIONS_TOTAL = Counter(
    "hvacision_calculations_total",
    "Completed deterministic calculations",
)
ACTIVE_USERS = Gauge("hvacision_active_users", "Users created (lifetime)")
AI_FAILURE_RATE = Gauge("hvacision_ai_failure_rate", "Recent AI failure ratio (0-1)")

__all__ = [
    "REQUESTS_TOTAL",
    "REQUEST_LATENCY",
    "AI_JOBS_TOTAL",
    "CALCULATIONS_TOTAL",
    "ACTIVE_USERS",
    "AI_FAILURE_RATE",
    "CONTENT_TYPE_LATEST",
    "generate_latest",
]
