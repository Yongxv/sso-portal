"""待办聚合：定时拉取各系统的未完成任务并入库（二期启用，一期为空实现）。

设计要点：
  - 以 (user_id, system_id, external_id) 做唯一键，重复拉取只更新不重复插入；
  - 单个系统/用户失败不影响其他系统；
  - 源系统已不存在的待办，状态置为 done（保留历史，不物理删除）。
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..core.config import portal_config
from ..models import Todo, User
from .adapters import get_adapter
from .bindings import get_credentials

logger = logging.getLogger("portal.todo_sync")


def sync_all(db: Session, only_user: User | None = None) -> dict:
    cfg = portal_config()
    users = [only_user] if only_user else db.query(User).filter(User.is_active.is_(True)).all()

    total = 0
    for system in cfg["systems"]:
        try:
            adapter = get_adapter(system["adapter"])
        except ValueError as e:
            logger.warning("跳过系统 %s：%s", system["id"], e)
            continue

        for user in users:
            try:
                creds = get_credentials(db, user.id, system["id"])
                items = adapter.fetch_todos(user, system, creds) or []
            except Exception as e:
                logger.warning("拉取待办失败 user=%s system=%s：%s", user.username, system["id"], e)
                db.rollback()
                continue

            seen = set()
            for item in items:
                seen.add(item.external_id)
                _upsert(db, user.id, system["id"], item)
                total += 1
            _close_missing(db, user.id, system["id"], seen)
            db.commit()

    if total == 0:
        logger.debug("本次同步未拉取到待办（一期各系统待办接口尚未接入，属正常现象）")
    return {"synced": total}


def _upsert(db: Session, user_id: int, system_id: str, item) -> None:
    row = (
        db.query(Todo)
        .filter(Todo.user_id == user_id, Todo.system_id == system_id, Todo.external_id == item.external_id)
        .first()
    )
    if row:
        row.title = item.title
        row.detail = item.detail
        row.url = item.url
        row.priority = item.priority
        row.due_at = item.due_at
        row.status = "pending"
        row.synced_at = datetime.now(timezone.utc)
    else:
        db.add(
            Todo(
                user_id=user_id,
                system_id=system_id,
                external_id=item.external_id,
                title=item.title,
                detail=item.detail,
                url=item.url,
                priority=item.priority,
                due_at=item.due_at,
                status="pending",
            )
        )


def _close_missing(db: Session, user_id: int, system_id: str, seen: set[str]) -> None:
    """源系统里已经不存在的待办，标记为已完成。"""
    if not seen:
        return
    stale = (
        db.query(Todo)
        .filter(
            Todo.user_id == user_id,
            Todo.system_id == system_id,
            Todo.status == "pending",
            Todo.external_id.notin_(seen),
        )
        .all()
    )
    for row in stale:
        row.status = "done"
