"""待办表：二期聚合各系统未完成任务后落库，一期仅有表结构。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


class Todo(Base):
    __tablename__ = "todos"
    __table_args__ = (
        UniqueConstraint("user_id", "system_id", "external_id", name="uq_todo_owner_ext"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    system_id: Mapped[str] = mapped_column(String(32), index=True)
    external_id: Mapped[str] = mapped_column(String(128))  # 源系统里的单据/任务ID
    title: Mapped[str] = mapped_column(String(256))
    detail: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str | None] = mapped_column(Text, nullable=True)  # 点击直达的地址
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending / done
    priority: Mapped[int] = mapped_column(Integer, default=0)  # 数字越大越紧急
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
