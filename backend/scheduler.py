"""APScheduler wrapper for the nightly auto-scan."""
from __future__ import annotations
import logging
import os
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def start(scan_fn) -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    hour = int(os.environ.get("SCAN_CRON_HOUR", "14"))
    minute = int(os.environ.get("SCAN_CRON_MINUTE", "0"))
    _scheduler = AsyncIOScheduler(timezone="UTC")
    _scheduler.add_job(
        scan_fn,
        CronTrigger(hour=hour, minute=minute, day_of_week="mon-fri"),
        id="nightly_scan",
        replace_existing=True,
        max_instances=1,
        misfire_grace_time=3600,
    )
    _scheduler.start()
    logger.info(f"Scheduler started — nightly scan at {hour:02d}:{minute:02d} UTC (mon-fri)")
    return _scheduler


def next_run() -> str | None:
    if _scheduler is None:
        return None
    job = _scheduler.get_job("nightly_scan")
    return job.next_run_time.isoformat() if job and job.next_run_time else None


def shutdown():
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
