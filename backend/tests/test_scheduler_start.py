import pytest
from apscheduler.schedulers.background import BackgroundScheduler

from services import data_fetcher

_real_start_scheduler = data_fetcher.start_scheduler


class _PausedScheduler(BackgroundScheduler):
    def start(self, *args, **kwargs):
        super().start(paused=True)


def test_start_scheduler_registers_every_job_without_id_conflicts(monkeypatch):
    monkeypatch.setattr(data_fetcher, "BackgroundScheduler", _PausedScheduler)
    monkeypatch.setattr(data_fetcher, "init_db", lambda: None)
    monkeypatch.setattr("services.feed_ingester.start_feed_ingester", lambda: None)
    try:
        _real_start_scheduler()
        job_ids = [job.id for job in data_fetcher._scheduler.get_jobs()]
    finally:
        if data_fetcher._scheduler is not None:
            data_fetcher._scheduler.shutdown(wait=False)
        data_fetcher._scheduler = None
    assert "memory_profile_log" in job_ids
    assert len(job_ids) == len(set(job_ids))
