import os

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from .tasks import heartbeat_task
from app.heartbeat import heartbeat_task
from .slices.cti.workers.scheduler_tasks import register_cti_scheduler_jobs


def enqueue_heartbeat() -> None:
    heartbeat_task.send("apscheduler")


def main() -> None:
    interval_seconds = int(os.getenv("SCHEDULER_INTERVAL_SECONDS", "60"))
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        enqueue_heartbeat,
        IntervalTrigger(seconds=interval_seconds),
        id="heartbeat_task",
        replace_existing=True,
        max_instances=1,
    )
    register_cti_scheduler_jobs(scheduler)
    print(f"APScheduler started. Heartbeat every {interval_seconds}s.")
    scheduler.start()


if __name__ == "__main__":
    main()
