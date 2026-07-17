"""タスク（Todo）の CRUD エンドポイント。"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db
from ..tags import DEFAULT_TAGS

router = APIRouter(prefix="/todos", tags=["todos"])


def _get_or_404(db: Session, todo_id: int):
    todo = crud.get_todo(db, todo_id)
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")
    return todo


@router.get("", response_model=list[schemas.TodoRead])
def list_todos(
    completed: bool | None = None,
    tag: str | None = None,
    db: Session = Depends(get_db),
):
    return crud.list_todos(db, completed=completed, tag=tag)


@router.post("", response_model=schemas.TodoRead, status_code=status.HTTP_201_CREATED)
def create_todo(data: schemas.TodoCreate, db: Session = Depends(get_db)):
    return crud.create_todo(db, data)


@router.get("/{todo_id}", response_model=schemas.TodoRead)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, todo_id)


@router.patch("/{todo_id}", response_model=schemas.TodoRead)
def update_todo(todo_id: int, data: schemas.TodoUpdate, db: Session = Depends(get_db)):
    todo = _get_or_404(db, todo_id)
    return crud.update_todo(db, todo, data)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    todo = _get_or_404(db, todo_id)
    crud.delete_todo(db, todo)
