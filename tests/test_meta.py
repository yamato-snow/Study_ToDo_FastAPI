"""メタ的なエンドポイントのテスト。"""


def test_root_ok(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "docs" in res.json()


def test_tags_endpoint_returns_presets(client):
    res = client.get("/tags")
    assert res.status_code == 200
    tags = res.json()["tags"]
    assert "コーディング" in tags
    assert "その他" in tags
