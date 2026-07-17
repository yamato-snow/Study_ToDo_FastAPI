"""タイマー打刻と時間集計のテスト。"""


def _create(client, **overrides):
    payload = {"title": "作業", "tag": "コーディング", "priority": 0}
    payload.update(overrides)
    return client.post("/todos", json=payload).json()


def test_start_stop_records_duration(client):
    todo = _create(client)
    start = client.post(f"/todos/{todo['id']}/timer/start")
    assert start.status_code == 201
    assert start.json()["ended_at"] is None

    stop = client.post(f"/todos/{todo['id']}/timer/stop")
    assert stop.status_code == 200
    body = stop.json()
    assert body["ended_at"] is not None
    assert body["duration_seconds"] is not None
    assert body["duration_seconds"] >= 0


def test_stop_without_running_is_400(client):
    todo = _create(client)
    assert client.post(f"/todos/{todo['id']}/timer/stop").status_code == 400


def test_starting_new_timer_stops_previous(client):
    a = _create(client, title="A")
    b = _create(client, title="B")
    client.post(f"/todos/{a['id']}/timer/start")
    client.post(f"/todos/{b['id']}/timer/start")  # A は自動停止するはず
    # A を停止しようとしても稼働中でないので 400
    assert client.post(f"/todos/{a['id']}/timer/stop").status_code == 400
    # B は稼働中なので停止できる
    assert client.post(f"/todos/{b['id']}/timer/stop").status_code == 200


def test_stats_by_tag_and_task(client):
    coding = _create(client, title="実装", tag="コーディング")
    doc = _create(client, title="ドキュメント", tag="文書作成")
    for todo in (coding, doc):
        client.post(f"/todos/{todo['id']}/timer/start")
        client.post(f"/todos/{todo['id']}/timer/stop")

    by_tag = client.get("/stats/by-tag").json()
    tags = {row["tag"] for row in by_tag}
    assert {"コーディング", "文書作成"} <= tags
    for row in by_tag:
        assert row["total_seconds"] >= 0
        assert row["task_count"] == 1

    by_task = client.get("/stats/by-task").json()
    assert len(by_task) == 2
    titles = {row["title"] for row in by_task}
    assert {"実装", "ドキュメント"} == titles


def test_deleting_todo_removes_time_entries(client):
    todo = _create(client)
    client.post(f"/todos/{todo['id']}/timer/start")
    client.post(f"/todos/{todo['id']}/timer/stop")
    client.delete(f"/todos/{todo['id']}")
    # 集計にもう出てこない
    assert client.get("/stats/by-task").json() == []
