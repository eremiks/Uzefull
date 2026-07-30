import pytest
from userbot.core import scheduler


def dummy_task() -> None:
    pass


@pytest.mark.asyncio
async def test_scheduler_jobs() -> None:
    scheduler.start_scheduler()

    job1_id = scheduler.schedule_every(100, dummy_task)
    assert job1_id is not None

    jobs = scheduler.list_jobs()
    assert any(j["id"] == job1_id for j in jobs)

    scheduler.cancel_job(job1_id)
    jobs_after = scheduler.list_jobs()
    assert not any(j["id"] == job1_id for j in jobs_after)
    if scheduler.scheduler.running:
        scheduler.scheduler.shutdown(wait=False)
