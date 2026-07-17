"""作業時間の計測（タイマー打刻）エンドポイント。"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/todos/{todo_id}/timer", tags=["timer"])

# 稼働状況の照会用（パスパラメータを取らないので別ルーターにする）
active_router = APIRouter(tags=["timer"])


@active_router.get("/active-timer", response_model=schemas.TimeEntryRead | None)
def get_active_timer(db: Session = Depends(get_db)):
    """現在計測中のタイマー。何も動いていなければ null。"""
    return crud.active_timer(db)


def _get_or_404(db: Session, todo_id: int):
    todo = crud.get_todo(db, todo_id)
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")
    return todo


@router.post("/start", response_model=schemas.TimeEntryRead, status_code=status.HTTP_201_CREATED)
def start_timer(todo_id: int, db: Session = Depends(get_db)):
    """計測開始。稼働中の他タイマーは自動停止する。"""
    todo = _get_or_404(db, todo_id)
    return crud.start_timer(db, todo)


@router.post("/stop", response_model=schemas.TimeEntryRead)
def stop_timer(todo_id: int, db: Session = Depends(get_db)):
    todo = _get_or_404(db, todo_id)
    entry = crud.stop_timer(db, todo)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No running timer for this todo",
        )
    return entry
