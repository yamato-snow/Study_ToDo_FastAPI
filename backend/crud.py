"""データアクセス層。

生 SQL の文字列連結はやめ、SQLAlchemy ORM で表現する
（＝ SQL インジェクションの余地が無くなる）。
"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, schemas


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware(dt: datetime) -> datetime:
    """SQLite から naive で返る datetime を UTC aware に補正する。"""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


# ---------------------------------------------------------------- Todo CRUD
def list_todos(db: Session, *, completed: bool | None = None, tag: str | None = None):
    stmt = select(models.Todo)
    if completed is not None:
        stmt = stmt.where(models.Todo.completed == completed)
    if tag is not None:
        stmt = stmt.where(models.Todo.tag == tag)
    stmt = stmt.order_by(models.Todo.priority.desc(), models.Todo.deadline.asc().nulls_last())
    return db.scalars(stmt).all()


def get_todo(db: Session, todo_id: int) -> models.Todo | None:
    return db.get(models.Todo, todo_id)


def create_todo(db: Session, data: schemas.TodoCreate) -> models.Todo:
    todo = models.Todo(**data.model_dump())
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo


def update_todo(db: Session, todo: models.Todo, data: schemas.TodoUpdate) -> models.Todo:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(todo, field, value)
    db.commit()
    db.refresh(todo)
    return todo


def delete_todo(db: Session, todo: models.Todo) -> None:
    db.delete(todo)
    db.commit()


# ---------------------------------------------------------------- Timer
def _running_entries(db: Session):
    stmt = select(models.TimeEntry).where(models.TimeEntry.ended_at.is_(None))
    return db.scalars(stmt).all()


def _stop_entry(entry: models.TimeEntry, now: datetime) -> None:
    entry.ended_at = now
    entry.duration_seconds = int((now - _as_aware(entry.started_at)).total_seconds())


def start_timer(db: Session, todo: models.Todo) -> models.TimeEntry:
    """タスクの計測を開始する。

    「同時に作業するタスクは 1 つ」という時間計測の原則に従い、
    他に稼働中のタイマーがあれば先に止める。
    """
    now = _utcnow()
    for running in _running_entries(db):
        _stop_entry(running, now)

    entry = models.TimeEntry(todo_id=todo.id, started_at=now)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def active_timer(db: Session) -> models.TimeEntry | None:
    """現在稼働中のタイマー（無ければ None）。同時稼働は 1 つに制限している。"""
    return db.scalars(
        select(models.TimeEntry).where(models.TimeEntry.ended_at.is_(None))
    ).first()


def stop_timer(db: Session, todo: models.Todo) -> models.TimeEntry | None:
    """指定タスクの稼働中タイマーを停止する。無ければ None。"""
    stmt = (
        select(models.TimeEntry)
        .where(models.TimeEntry.todo_id == todo.id)
        .where(models.TimeEntry.ended_at.is_(None))
    )
    entry = db.scalars(stmt).first()
    if entry is None:
        return None
    _stop_entry(entry, _utcnow())
    db.commit()
    db.refresh(entry)
    return entry


# ---------------------------------------------------------------- Stats
def _entry_seconds(entry: models.TimeEntry, now: datetime) -> int:
    """確定済みは duration_seconds、稼働中は現在までの経過秒。"""
    if entry.duration_seconds is not None:
        return entry.duration_seconds
    return int((now - _as_aware(entry.started_at)).total_seconds())


def stats_by_tag(db: Session) -> list[schemas.TagStat]:
    now = _utcnow()
    totals: dict[str, int] = {}
    task_ids: dict[str, set[int]] = {}
    for entry in db.scalars(select(models.TimeEntry)).all():
        tag = entry.todo.tag
        totals[tag] = totals.get(tag, 0) + _entry_seconds(entry, now)
        task_ids.setdefault(tag, set()).add(entry.todo_id)
    return [
        schemas.TagStat(tag=tag, total_seconds=secs, task_count=len(task_ids[tag]))
        for tag, secs in sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    ]


def stats_by_task(db: Session) -> list[schemas.TaskStat]:
    now = _utcnow()
    totals: dict[int, int] = {}
    for entry in db.scalars(select(models.TimeEntry)).all():
        totals[entry.todo_id] = totals.get(entry.todo_id, 0) + _entry_seconds(entry, now)
    result: list[schemas.TaskStat] = []
    for todo_id, secs in totals.items():
        todo = db.get(models.Todo, todo_id)
        if todo is None:
            continue
        result.append(
            schemas.TaskStat(todo_id=todo_id, title=todo.title, tag=todo.tag, total_seconds=secs)
        )
    result.sort(key=lambda s: s.total_seconds, reverse=True)
    return result
