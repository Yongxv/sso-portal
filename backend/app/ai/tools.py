"""Agent 可调用的工具：定义（给模型看）+ 实现（在本地执行）。

新增一个工具只需两步：
  1) 在 TOOLS 里加一段 JSON Schema；
  2) 在 _HANDLERS 里注册对应的函数。
"""
import json
from typing import Any, Callable

from sqlalchemy.orm import Session

from ..core.config import portal_config
from ..models import Todo, User
from ..services.bindings import bound_system_ids

# ---------------- 工具定义（function calling 协议） ----------------

TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "list_my_todos",
            "description": "查询当前用户在各业务系统中未完成的待办任务。用户问『我今天要处理什么』『有多少待办』时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["pending", "done", "all"], "description": "筛选状态，默认 pending"},
                    "system": {"type": "string", "description": "限定某个系统 id，如 nc / crm / srm，不填为全部"},
                    "limit": {"type": "integer", "description": "返回条数上限，默认 10"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_systems",
            "description": "列出门户里已接入的业务系统，以及用户是否已绑定该系统的账号。用户问『有哪些系统』『能进哪些系统』时调用。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_system",
            "description": "生成某个业务系统的免登入口，调用后前端会给出可点击的打开按钮。用户说『打开NC』『进CRM』时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "system_id": {"type": "string", "description": "系统 id，可从 list_systems 结果里取，如 nc"},
                },
                "required": ["system_id"],
            },
        },
    },
]


# ---------------- 工具实现 ----------------

def _list_my_todos(db: Session, user: User, status: str = "pending", system: str | None = None, limit: int = 10) -> dict:
    q = db.query(Todo).filter(Todo.user_id == user.id)
    if status != "all":
        q = q.filter(Todo.status == status)
    if system:
        q = q.filter(Todo.system_id == system)
    total = q.count()
    rows = q.order_by(Todo.due_at.is_(None), Todo.due_at.asc(), Todo.priority.desc()).limit(max(1, min(limit, 50))).all()
    return {
        "total": total,
        "items": [
            {
                "system": r.system_id,
                "title": r.title,
                "due_at": r.due_at.isoformat() if r.due_at else None,
                "url": r.url,
            }
            for r in rows
        ],
    }


def _list_systems(db: Session, user: User) -> dict:
    cfg = portal_config()
    bound = bound_system_ids(db, user.id)
    return {
        "systems": [
            {
                "id": s["id"],
                "name": s.get("name", s["id"]),
                "desc": s.get("desc", ""),
                "adapter": s.get("adapter"),
                "account_bound": s["id"] in bound,
            }
            for s in cfg["systems"]
        ]
    }


def _open_system(db: Session, user: User, system_id: str) -> dict:
    cfg = portal_config()
    system = next((s for s in cfg["systems"] if s["id"] == system_id), None)
    if not system:
        return {"error": f"没有 id 为 {system_id} 的系统", "available": [s["id"] for s in cfg["systems"]]}
    return {"system_id": system_id, "name": system.get("name", system_id), "url": f"/api/sso/{system_id}/launch"}


_HANDLERS: dict[str, Callable[..., dict]] = {
    "list_my_todos": _list_my_todos,
    "list_systems": _list_systems,
    "open_system": _open_system,
}


def execute_tool(name: str, args: dict[str, Any], db: Session, user: User) -> dict:
    handler = _HANDLERS.get(name)
    if not handler:
        return {"error": f"未知工具：{name}"}
    try:
        return handler(db, user, **(args or {}))
    except TypeError as e:
        return {"error": f"参数不匹配：{e}"}
    except Exception as e:  # 工具内部异常不能让整轮对话崩掉
        return {"error": f"工具执行失败：{e}"}


def dump(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False)
