"""SQLAlchemy ORM モデル定義。

- Todo: タスク本体。タグ（カテゴリ）を持つ。
- TimeEntry: 1 回の作業セッション（start/stop で打刻）。
  タスクにかけた時間を集計するための基礎データ。
"""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Todo(Base):
    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    tag: Mapped[str] = mapped_column(String(30), nullable=False, default="その他", index=True)
    deadline: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    time_entries: Mapped[list["TimeEntry"]] = relationship(
        back_populates="todo",
        cascade="all, delete-orphan",
    )


class TimeEntry(Base):
    __tablename__ = "time_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    todo_id: Mapped[int] = mapped_column(
        ForeignKey("todos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # 停止時に確定する秒数。稼働中は None。
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    todo: Mapped["Todo"] = relationship(back_populates="time_entries")

    @property
    def is_running(self) -> bool:
        return self.ended_at is None
