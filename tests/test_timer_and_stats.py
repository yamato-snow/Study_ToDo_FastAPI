"""タイマー打刻と集計の結合テスト（API 経由の振る舞い）。"""


def test_start_stop_flow(make_todo, client):
    todo = make_todo()
    start = client.post(f"/todos/{todo['id']}/timer/start")
    assert start.status_code == 201
    assert start.json()["ended_at"] is None

    stop = client.post(f"/todos/{todo['id']}/timer/stop")
    assert stop.status_code == 200
    body = stop.json()
    assert body["ended_at"] is not None
    assert body["duration_seconds"] is not None and body["duration_seconds"] >= 0


def test_stop_without_running_is_400(make_todo, client):
    todo = make_todo()
    assert client.post(f"/todos/{todo['id']}/timer/stop").status_code == 400


def test_starting_new_timer_stops_previous(make_todo, client):
    a = make_todo(title="A")
    b = make_todo(title="B")
    client.post(f"/todos/{a['id']}/timer/start")
    client.post(f"/todos/{b['id']}/timer/start")  # A は自動停止するはず
    assert client.post(f"/todos/{a['id']}/timer/stop").status_code == 400  # 既に停止済み
    assert client.post(f"/todos/{b['id']}/timer/stop").status_code == 200


def test_active_timer_endpoint(make_todo, client):
    assert client.get("/active-timer").json() is None
    todo = make_todo()
    client.post(f"/todos/{todo['id']}/timer/start")
    active = client.get("/active-timer").json()
    assert active["todo_id"] == todo["id"]
    client.post(f"/todos/{todo['id']}/timer/stop")
    assert client.get("/active-timer").json() is None


def test_timer_start_stop_404(client):
    assert client.post("/todos/999/timer/start").status_code == 404
    assert client.post("/todos/999/timer/stop").status_code == 404


def test_stats_shapes(make_todo, client):
    coding = make_todo(title="実装", tag="コーディング")
    doc = make_todo(title="ドキュメント", tag="文書作成")
    for todo in (coding, doc):
        client.post(f"/todos/{todo['id']}/timer/start")
        client.post(f"/todos/{todo['id']}/timer/stop")

    by_tag = client.get("/stats/by-tag").json()
    assert {"コーディング", "文書作成"} <= {r["tag"] for r in by_tag}
    assert all(r["task_count"] == 1 for r in by_tag)

    by_task = client.get("/stats/by-task").json()
    assert {r["title"] for r in by_task} == {"実装", "ドキュメント"}


def test_deleting_todo_removes_time_entries(make_todo, client):
    todo = make_todo()
    client.post(f"/todos/{todo['id']}/timer/start")
    client.post(f"/todos/{todo['id']}/timer/stop")
    client.delete(f"/todos/{todo['id']}")
    assert client.get("/stats/by-task").json() == []
