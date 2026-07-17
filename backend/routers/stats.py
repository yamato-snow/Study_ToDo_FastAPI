"""時間集計エンドポイント（タグ別 / タスク別）。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/by-tag", response_model=list[schemas.TagStat])
def by_tag(db: Session = Depends(get_db)):
    """タグ（カテゴリ）ごとの合計作業時間。"""
    return crud.stats_by_tag(db)


@router.get("/by-task", response_model=list[schemas.TaskStat])
def by_task(db: Session = Depends(get_db)):
    """タスクごとの合計作業時間。"""
    return crud.stats_by_task(db)
