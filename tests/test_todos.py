"""Todo CRUD の基本動作テスト。"""


def _create(client, **overrides):
    payload = {"title": "サンプル", "tag": "コーディング", "priority": 1}
    payload.update(overrides)
    return client.post("/todos", json=payload)


def test_create_and_get(client):
    res = _create(client, title="設計する")
    assert res.status_code == 201
    todo = res.json()
    assert todo["title"] == "設計する"
    assert todo["completed"] is False
    assert todo["id"] > 0

    got = client.get(f"/todos/{todo['id']}")
    assert got.status_code == 200
    assert got.json()["title"] == "設計する"


def test_list_and_filter(client):
    _create(client, title="A", tag="コーディング")
    _create(client, title="B", tag="文書作成")
    assert len(client.get("/todos").json()) == 2
    assert len(client.get("/todos", params={"tag": "文書作成"}).json()) == 1


def test_update_marks_completed(client):
    todo_id = _create(client).json()["id"]
    res = client.patch(f"/todos/{todo_id}", json={"completed": True})
    assert res.status_code == 200
    assert res.json()["completed"] is True

    done = client.get("/todos", params={"completed": True}).json()
    assert len(done) == 1


def test_delete(client):
    todo_id = _create(client).json()["id"]
    assert client.delete(f"/todos/{todo_id}").status_code == 204
    assert client.get(f"/todos/{todo_id}").status_code == 404


def test_invalid_payload_rejected(client):
    # title は空文字不可
    assert _create(client, title="").status_code == 422
