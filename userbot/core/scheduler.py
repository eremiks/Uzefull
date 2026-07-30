from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.interval import IntervalTrigger

from userbot.core.logger import logger


scheduler = AsyncIOScheduler()


def start_scheduler() -> None:
    if not scheduler.running:
        scheduler.start()
    logger.info("Scheduler started")


def schedule_every(seconds: int, func: callable, *args, **kwargs) -> str:
    job = scheduler.add_job(func, IntervalTrigger(seconds=seconds), args=args, kwargs=kwargs)
    logger.info("Scheduled job %s every %s seconds", job.id, seconds)
    return job.id


def schedule_daily(hour: int, minute: int, func: callable, *args, **kwargs) -> str:
    job = scheduler.add_job(func, CronTrigger(hour=hour, minute=minute), args=args, kwargs=kwargs)
    logger.info("Scheduled daily job %s at %02d:%02d", job.id, hour, minute)
    return job.id


def schedule_once(run_date: str, func: callable, *args, **kwargs) -> str:
    job = scheduler.add_job(func, DateTrigger(run_date=run_date), args=args, kwargs=kwargs)
    logger.info("Scheduled one-time job %s at %s", job.id, run_date)
    return job.id


def cancel_job(job_id: str) -> None:
    scheduler.remove_job(job_id)
    logger.info("Cancelled job %s", job_id)


def list_jobs() -> list[dict[str, str]]:
    return [{"id": job.id, "next_run_time": str(job.next_run_time)} for job in scheduler.get_jobs()]
