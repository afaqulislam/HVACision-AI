"""AI explanation worker.

Run with ``python -m app.worker``. It reads durable jobs from Redis and writes
grounded explanations back to the saved calculation. The numeric engine and
the API do not depend on this process: if it is down, records remain complete
and ``/api/assessments/{id}/jobs`` shows pending work.
"""

from __future__ import annotations

import logging
import signal
import sys

from .config import settings
from .database import SessionLocal
from .queue import dequeue
from .services import assessment as service

logger = logging.getLogger("hvacision.worker")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

_running = True


def _stop(signum: int, frame: object) -> None:
    global _running
    _running = False


def process_one(job_id: str) -> dict:
    db = SessionLocal()
    try:
        return service.process_ai_job(db, job_id)
    finally:
        db.close()


def run_forever() -> int:
    if settings.ai_job_mode != "redis":
        logger.error("AI_JOB_MODE must be 'redis' to run the worker")
        return 1
    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)
    logger.info("AI worker started (model=%s)", settings.gemini_model)
    while _running:
        try:
            job_id = dequeue(timeout_seconds=5)
            if job_id:
                result = process_one(job_id)
                logger.info("job=%s status=%s", job_id, result["status"])
        except Exception as exc:  # a bad job must not kill the worker
            logger.exception("job processing failed: %s", exc)
    logger.info("AI worker stopped")
    return 0


if __name__ == "__main__":
    sys.exit(run_forever())
