"""FastAPI アプリのエントリポイント。

起動:
    uvicorn backend.main:app --reload

起動後、http://127.0.0.1:8000/docs で Swagger UI が開けます。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import stats, timer, todos
from .tags import DEFAULT_TAGS

# 学習用途向け: 起動時にテーブルを自動作成する
# （本番運用なら Alembic 等のマイグレーションに置き換える）
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Todo & Time Tracker API",
    description="タスクにタグを付け、作業時間を計測・集計できる TODO アプリの API。",
    version="2.0.0",
)

# フロントエンド（Streamlit 等）からの呼び出しを許可
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(todos.router)
app.include_router(timer.router)
app.include_router(timer.active_router)
app.include_router(stats.router)


@app.get("/", tags=["meta"])
def root():
    return {"name": "Todo & Time Tracker API", "docs": "/docs"}


@app.get("/tags", tags=["meta"])
def list_tags():
    """フロントエンドで候補表示するためのタグ一覧。"""
    return {"tags": DEFAULT_TAGS}
