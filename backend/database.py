"""データベース接続の設定。

デフォルトはローカルの SQLite ファイル (todo.db) を使うので、
clone したあと追加のミドルウェア無しですぐ動きます。
PostgreSQL 等を使いたい場合は環境変数 DATABASE_URL を設定してください。

例:
    DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/todo
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

# 既定値: プロジェクト直下の SQLite ファイル
DEFAULT_SQLITE_PATH = Path(__file__).resolve().parent.parent / "todo.db"
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH}")

# SQLite は同一スレッド制約があるため connect_args を渡す
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """全 ORM モデルの基底クラス。"""


def get_db():
    """リクエストごとに DB セッションを払い出す FastAPI 依存性。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
