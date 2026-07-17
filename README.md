# Todo & Time Tracker

タスクに**タグ（カテゴリ）を付けて**管理し、**作業時間を計測**して、
「どのタスク・どのタグに、どれだけ時間を使ったか」を可視化する TODO アプリです。

コーディング / 文書作成 / 企画 / ビジネス … と業務が多岐にわたる働き方
（例: FDE = Forward Deployed Engineer）でも、時間の使い方を振り返れます。

- **バックエンド**: FastAPI + SQLAlchemy (ORM)
- **フロントエンド**: Streamlit
- **DB**: 既定は SQLite（clone してすぐ動く）。環境変数で PostgreSQL 等にも切替可能。

もとは [PostgreSQL と FastAPI で作る TODO アプリケーション](https://zenn.dev/tirimen/articles/7b5861c40e8a77) のサンプルを土台に、
時間計測とタグ集計の機能を追加してリファクタリングしたものです。

## 主な機能

- タスクの追加 / 一覧 / 更新 / 完了 / 削除（ID ベースの REST API）
- タスクへのタグ付け
- ワンクリックの**作業タイマー**（開始 / 停止）。同時に走るタイマーは 1 つに制限
- **ダッシュボード**: タグ別・タスク別の累計作業時間を棒グラフで表示

## セットアップ

```bash
# 1. 仮想環境
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. 依存パッケージ
pip install --upgrade pip
pip install -r requirements.txt
```

## 起動方法

ターミナルを 2 つ開きます。

**1) バックエンド（FastAPI）** — プロジェクト直下で:

```bash
uvicorn backend.main:app --reload
```

- API ドキュメント（Swagger UI）: http://127.0.0.1:8000/docs
- 起動時に SQLite のテーブルが自動作成されます（`todo.db`）。

**2) フロントエンド（Streamlit）**:

```bash
streamlit run frontend/app.py
```

## 開発・テスト

開発用の依存（pytest / ruff / freezegun など）を入れます。

```bash
pip install -r requirements-dev.txt
```

**テスト**（既定は SQLite、カバレッジ付き）:

```bash
pytest --cov=backend --cov-report=term-missing
```

- 結合テスト（API×DB）＋ `freezegun` による**時間計算の決定的ユニットテスト**を含みます。
- 環境変数 `TEST_DATABASE_URL` を渡すと、PostgreSQL 等の外部 DB に対して同じテストを実行できます（SQL 方言差の検出用）。

**Lint / Format**（Ruff、設定は `pyproject.toml`）:

```bash
ruff check .
ruff format --check .
```

## CI

`.github/workflows/ci.yml` で、Pull Request と `main` への push 時に以下を実行します。

- **lint**: `ruff check` + `ruff format --check`
- **test**: Python 3.11 / 3.12 で SQLite に対して pytest（カバレッジ 90% 下限）
- **test-postgres**: PostgreSQL 16 サービスコンテナに対して pytest（本番相当 DB での回帰検出）

## API 概要

| メソッド | パス | 説明 |
| --- | --- | --- |
| `GET` | `/todos` | 一覧（`?completed=`, `?tag=` で絞り込み） |
| `POST` | `/todos` | 追加 |
| `GET` | `/todos/{id}` | 1 件取得 |
| `PATCH` | `/todos/{id}` | 部分更新（完了フラグなど） |
| `DELETE` | `/todos/{id}` | 削除 |
| `POST` | `/todos/{id}/timer/start` | 計測開始 |
| `POST` | `/todos/{id}/timer/stop` | 計測停止 |
| `GET` | `/active-timer` | 現在計測中のタイマー |
| `GET` | `/stats/by-tag` | タグ別の累計時間 |
| `GET` | `/stats/by-task` | タスク別の累計時間 |
| `GET` | `/tags` | タグ候補一覧 |

## PostgreSQL を使う場合

環境変数 `DATABASE_URL` を設定するだけで切り替わります。

```bash
export DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/todo"
# psycopg2-binary のインストールも必要
pip install psycopg2-binary
```

## ディレクトリ構成

```
backend/
  main.py         # FastAPI エントリポイント
  database.py     # DB 接続（SQLite 既定）
  models.py       # ORM モデル（Todo / TimeEntry）
  schemas.py      # Pydantic スキーマ
  crud.py         # データアクセス・集計ロジック
  tags.py         # タグのプリセット
  routers/        # todos / timer / stats
frontend/
  app.py          # Streamlit UI（タスク管理＋ダッシュボード）
tests/            # pytest（結合テスト＋時間計算の決定的テスト）
.github/workflows/
  ci.yml          # lint / test / test-postgres
pyproject.toml    # Ruff・pytest・coverage 設定
requirements.txt      # 実行用
requirements-dev.txt  # 開発・テスト・CI 用
```
