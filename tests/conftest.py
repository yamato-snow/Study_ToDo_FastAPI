"""pytest 共通フィクスチャ。

既定ではメモリ上の SQLite を使い、テストごとに使い捨てる。
環境変数 TEST_DATABASE_URL を渡すと外部 DB（例: CI の PostgreSQL）に対して
同じテストを実行できる（SQL 方言差の検出用）。
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base, get_db
from backend.main import app

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite://")


@pytest.fixture()
def db_engine():
    """テストごとに空のスキーマを用意し、終了時に破棄する。"""
    if TEST_DATABASE_URL.startswith("sqlite"):
        engine = create_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        engine = create_engine(TEST_DATABASE_URL)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def session_factory(db_engine):
    return sessionmaker(autocommit=False, autoflush=False, bind=db_engine)


@pytest.fixture()
def db_session(session_factory):
    """crud 層を直接叩くユニットテスト用のセッション。"""
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(session_factory):
    """API 結合テスト用の TestClient（get_db を差し替える）。"""

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def make_todo(client):
    """テスト用タスクを作るファクトリ。overrides で任意フィールドを上書き。"""

    def _make(**overrides):
        payload = {"title": "サンプル", "tag": "コーディング", "priority": 0}
        payload.update(overrides)
        res = client.post("/todos", json=payload)
        assert res.status_code == 201, res.text
        return res.json()

    return _make
