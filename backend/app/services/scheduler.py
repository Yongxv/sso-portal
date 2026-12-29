"""APScheduler 定时任务：跟随后端进程启动，定时聚合各系统待办。"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from ..core.config import settings
from ..core.database import SessionLocal
from .todo_sync import sync_all

logger = logging.getLogger("portal.scheduler")

_scheduler: BackgroundScheduler | None = None


def _job_sync_todos() -> None:
    db = SessionLocal()
    try:
        result = sync_all(db)
        logger.info("待办同步完成：%s 条", result["synced"])
    except Exception as e:
        logger.exception("待办同步任务异常：%s", e)
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    _scheduler.add_job(
        _job_sync_todos,
        trigger="interval",
        minutes=settings.todo_sync_minutes,
        id="todo_sync",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info("定时任务已启动：待办同步每 %s 分钟一次", settings.todo_sync_minutes)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
