"""Periodic clustering. Also call outbreak.run_clustering() right after each new /diagnose save.
Run standalone:  python scheduler.py   (wire your real repository in build())."""
import logging

from outbreak import config
from outbreak.repository import InMemoryRepository
from outbreak.service import OutbreakService


def start(outbreak: OutbreakService, minutes: int = None):
    from apscheduler.schedulers.blocking import BlockingScheduler      # lazy import
    sched = BlockingScheduler()
    sched.add_job(outbreak.run_clustering, "interval", minutes=minutes or config.RUN_EVERY_MINUTES,
                  max_instances=1, coalesce=True, id="w3_clustering")
    sched.start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    start(OutbreakService(InMemoryRepository()))     # TODO: replace with PostgresRepository after W2 schema
