"""Runs queued discovery jobs, and repeats boards and saved searches daily. The queue is the `runs` table.

Claiming uses FOR UPDATE SKIP LOCKED plus a lease, so several workers can run
safely and a crashed one gets its job picked up again after the lease ends.
Runs as a thread inside the API by default, or alone: python -m app.worker
"""
import logging
import random
import threading
from datetime import timedelta

from sqlalchemy import and_, or_, select

from .core.config import settings
from .core.time_utils import utcnow
from .database.session import SessionLocal
from .models import Opportunity, Run, Source
from .services import adapters, fetcher, prospects, radar

log = logging.getLogger("radar.worker")
LEASE = timedelta(minutes=10)
MAX_ATTEMPTS = 3
MAX_JOBS_PER_RUN = 2000
RESCORE_EVERY = timedelta(hours=6)
_recheck_after = utcnow()


def claim(db):
    now = utcnow()
    run = db.scalar(
        select(Run).where(or_(
            and_(Run.status.in_(("queued", "retry_wait")), Run.next_attempt_at <= now),
            and_(Run.status == "leased", Run.lease_until < now),
        )).order_by(Run.next_attempt_at).limit(1).with_for_update(skip_locked=True))
    if run:
        run.status, run.lease_until, run.attempts = "leased", now + LEASE, run.attempts + 1
        db.commit()
    return run


def execute(db, run: Run) -> None:
    source: Source = run.source
    run_id = run.id
    try:
        if run.attempts > MAX_ATTEMPTS:
            raise fetcher.FetchError("crashed", "The run stopped unexpectedly several times.")
        if not settings.DISCOVERY_ENABLED:
            raise fetcher.FetchError("discovery_off", "Discovery is turned off (DISCOVERY_ENABLED).")
        if not source.enabled:
            raise fetcher.FetchError("source_disabled", "This source is turned off.")
        body = fetcher.fetch_api(adapters.ENDPOINTS[source.kind].format(source.board))
        try:
            jobs, skipped = adapters.parse_board(source.kind, body)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise fetcher.FetchError("bad_payload", "The job board returned data in an unexpected format.")
        db.refresh(run)
        if run.status == "cancelled":
            return
        complete = len(jobs) <= MAX_JOBS_PER_RUN and not skipped
        counts = {"found": len(jobs), "skipped": skipped, "created": 0, "updated": 0, "unchanged": 0}
        for job in jobs[:MAX_JOBS_PER_RUN]:
            counts[radar.ingest(db, source, job, "first_party")] += 1
        # A partial read says nothing about the postings it did not include.
        counts["closed"] = radar.mark_missing(db, source, {j.external_id for j in jobs}) if complete else 0
        radar.rescore(db, Opportunity.source_id == source.id)
        run.status, run.counts, run.ended_at, run.lease_until = "succeeded", counts, utcnow(), None
        run.error_code = run.error_message = None
        db.commit()
    except Exception as exc:
        db.rollback()
        if not isinstance(exc, fetcher.FetchError):
            log.exception("run %s failed", run_id)
            exc = fetcher.FetchError("internal", f"Unexpected error ({type(exc).__name__}). See the server log.")
        run = db.get(Run, run_id)
        if run.status == "cancelled":
            return
        run.error_code, run.error_message, run.lease_until = exc.code, exc.message, None
        if exc.retryable and run.attempts < MAX_ATTEMPTS:
            delay = max(exc.retry_after or 0, 30 * 4 ** (run.attempts - 1)) + random.uniform(0, 10)
            run.status, run.next_attempt_at = "retry_wait", utcnow() + timedelta(seconds=delay)
        else:
            run.status, run.ended_at = "failed", utcnow()
        if exc.denied:  # a refusal is final until the owner looks at it again
            source = db.get(Source, run.source_id)
            source.enabled, source.disabled_reason = False, exc.message
            radar.audit(db, "source.auto_disabled", source, reason=exc.code)
        db.commit()


def run_once() -> bool:
    with SessionLocal() as db:
        run = claim(db)
        if run:
            execute(db, run)
        return bool(run)


def run_daily() -> bool:
    """Queue boards not read in the last day, then run one saved search or recheck one saved job that is due."""
    global _recheck_after
    if not settings.DISCOVERY_ENABLED:
        return False
    with SessionLocal() as db:
        radar.queue_runs(db, utcnow() - timedelta(days=1))
        db.commit()
        if prospects.run_due_search(db):
            return True
        if utcnow() < _recheck_after:
            return False
        try:
            return prospects.recheck_one(db)
        except fetcher.FetchError as exc:
            log.warning("recheck failed, trying again in an hour: %s", exc.message)
            _recheck_after = utcnow() + timedelta(hours=1)
            return False


def loop(stop: threading.Event) -> None:
    next_rescore = utcnow()  # freshness fades with time, so scores need a periodic refresh
    while not stop.is_set():
        try:
            if utcnow() >= next_rescore:
                with SessionLocal() as db:
                    radar.rescore(db)
                    db.commit()
                next_rescore = utcnow() + RESCORE_EVERY
            busy = run_daily()
            busy = run_once() or busy
        except Exception:
            log.exception("worker error")
            busy = False
        if not busy:
            stop.wait(3)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        loop(threading.Event())
    except KeyboardInterrupt:
        pass
