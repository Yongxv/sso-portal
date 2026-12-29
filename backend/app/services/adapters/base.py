"""适配器基类：所有系统接入都实现这两个方法，新接系统只需新增一个子类。"""
from dataclasses import dataclass, field
from datetime import datetime

from ...models import User


@dataclass
class LaunchResult:
    """免登结果：二选一——直接跳转 URL，或返回自动提交的 HTML 页面。"""
    redirect: str | None = None
    html: str | None = None
    error: str | None = None


@dataclass
class TodoItem:
    """从源系统拉取到的一条待办（二期使用）。"""
    external_id: str
    title: str
    detail: str = ""
    url: str | None = None
    priority: int = 0
    due_at: datetime | None = None
    extra: dict = field(default_factory=dict)


class BaseAdapter:
    #: 与 systems.yaml 中 adapter 字段对应
    type: str = ""

    def launch(self, user: User, system: dict, creds: tuple[str, str] | None) -> LaunchResult:
        """免登：返回跳转地址或自动提交表单。creds 为 (账号, 密码)，未绑定时为 None。"""
        raise NotImplementedError

    def fetch_todos(self, user: User, system: dict, creds: tuple[str, str] | None) -> list[TodoItem]:
        """拉取该用户在此系统的未完成待办。默认不支持，返回空列表。"""
        return []
