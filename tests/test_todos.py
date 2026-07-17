"""Todo CRUD の結合テスト（ハッピーパス・境界値・バリデーション）。"""

import pytest


def test_create_and_get(make_todo, client):
    todo = make_todo(title="設計する")
    assert todo["title"] == "設計する"
    assert todo["completed"] is False
    assert todo["id"] > 0

    got = client.get(f"/todos/{todo['id']}")
    assert got.status_code == 200
    assert got.json()["title"] == "設計する"


def test_default_tag_is_other(client):
    res = client.post("/todos", json={"title": "タグ省略"})
    assert res.status_code == 201
    assert res.json()["tag"] == "その他"


def test_empty_list(client):
    assert client.get("/todos").json() == []


def test_list_and_filter_by_tag(make_todo, client):
    make_todo(title="A", tag="コーディング")
    make_todo(title="B", tag="文書作成")
    assert len(client.get("/todos").json()) == 2
    assert len(client.get("/todos", params={"tag": "文書作成"}).json()) == 1


def test_combined_filter_completed_and_tag(make_todo, client):
    a = make_todo(title="A", tag="コーディング")
    make_todo(title="B", tag="コーディング")
    client.patch(f"/todos/{a['id']}", json={"completed": True})
    # 完了 かつ コーディング → a のみ
    res = client.get("/todos", params={"completed": True, "tag": "コーディング"}).json()
    assert [t["title"] for t in res] == ["A"]


def test_update_marks_completed(make_todo, client):
    todo = make_todo()
    res = client.patch(f"/todos/{todo['id']}", json={"completed": True})
    assert res.status_code == 200
    assert res.json()["completed"] is True
    assert len(client.get("/todos", params={"completed": True}).json()) == 1


def test_partial_update_keeps_other_fields(make_todo, client):
    todo = make_todo(title="元タイトル", priority=3)
    client.patch(f"/todos/{todo['id']}", json={"tag": "会議"})
    got = client.get(f"/todos/{todo['id']}").json()
    assert got["tag"] == "会議"
    assert got["title"] == "元タイトル"  # 変更していないフィールドは保持
    assert got["priority"] == 3


def test_delete(make_todo, client):
    todo = make_todo()
    assert client.delete(f"/todos/{todo['id']}").status_code == 204
    assert client.get(f"/todos/{todo['id']}").status_code == 404


# ---------------------------------------------------------------- 境界値・バリデーション
def test_empty_title_rejected(client):
    assert client.post("/todos", json={"title": ""}).status_code == 422


def test_title_length_boundary(client):
    assert client.post("/todos", json={"title": "あ" * 100}).status_code == 201
    assert client.post("/todos", json={"title": "あ" * 101}).status_code == 422


def test_negative_priority_rejected(client):
    assert client.post("/todos", json={"title": "x", "priority": -1}).status_code == 422


@pytest.mark.parametrize("method,path", [("get", "/todos/999"), ("delete", "/todos/999")])
def test_missing_todo_is_404(client, method, path):
    assert getattr(client, method)(path).status_code == 404


def test_update_missing_todo_is_404(client):
    assert client.patch("/todos/999", json={"completed": True}).status_code == 404
