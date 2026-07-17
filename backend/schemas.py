"""Pydantic v2 スキーマ（リクエスト/レスポンスのデータ形）。"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class TodoBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    tag: str = Field("その他", max_length=30)
    deadline: date | None = None
    priority: int = Field(0, ge=0)


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    """部分更新。指定したフィールドだけ更新する。"""

    title: str | None = Field(None, min_length=1, max_length=100)
    tag: str | None = Field(None, max_length=30)
    deadline: date | None = None
    priority: int | None = Field(None, ge=0)
    completed: bool | None = None


class TodoRead(TodoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    completed: bool
    created_at: datetime


class TimeEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    todo_id: int
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: int | None


class TagStat(BaseModel):
    """タグ単位の集計。"""

    tag: str
    total_seconds: int
    task_count: int


class TaskStat(BaseModel):
    """タスク単位の集計。"""

    todo_id: int
    title: str
    tag: str
    total_seconds: int
