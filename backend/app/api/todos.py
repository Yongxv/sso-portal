"""待办接口：一期为只读查询（表为空），二期由定时任务填充数据。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import Todo, User
from ..services.todo_sync import sync_all
from .deps import get_current_user

router = APIRouter(tags=["待办"])


@router.get("/todos")
def list_todos(
    status: str = Query("pending", pattern="^(pending|done|all)$"),
    system: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Todo).filter(Todo.user_id == user.id)
    if status != "all":
        q = q.filter(Todo.status == status)
    if system:
        q = q.filter(Todo.system_id == system)

    total = q.count()
    rows = (
        q.order_by(Todo.due_at.is_(None), Todo.due_at.asc(), Todo.priority.desc(), Todo.id.desc())
        .limit(limit)
        .all()
    )
    return {
        "total": total,
        "items": [
            {
                "id": r.id,
                "system_id": r.system_id,
                "external_id": r.external_id,
                "title": r.title,
                "detail": r.detail,
                "url": r.url,
                "status": r.status,
                "priority": r.priority,
                "due_at": r.due_at.isoformat() if r.due_at else None,
            }
            for r in rows
        ],
    }


@router.post("/todos/sync")
def trigger_sync(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """手动触发一次待办同步（便于联调，二期定时任务会自动跑）。"""
    return sync_all(db, only_user=user)
