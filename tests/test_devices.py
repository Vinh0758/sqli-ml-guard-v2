import runpy
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqliguard.devices import Devices


def test_single_use(tmp_path, monkeypatch):
    devices = Devices(tmp_path / "devices.db")
    code = devices.issue()
    with ThreadPoolExecutor(4) as pool:
        assert sum(map(bool, pool.map(devices.pair, [code]*4))) == 1
    stale = devices.issue()
    monkeypatch.setattr("sqliguard.devices.time.time", lambda: 9999999999)
    assert devices.pair(stale) is None


def test_access(tmp_path):
    class Store:
        def snapshot(self):
            return {"counts": {"log": 3}, "recent": [
                {"id": 4, "ts": "today", "action": "log", "secret": "private"}]}

    create = runpy.run_path(str(Path(__file__).parents[1] / "web/dashboard.py"))["create_app"]
    app = create(Store(), "test", Devices(tmp_path / "devices.db"))
    admin = {"auth": ("admin", "test"), "headers": {"X-Guard-Admin": "1"}}
    with TestClient(app, base_url="http://127.0.0.1") as client:
        issue = "/api/devices/code"
        pair = "/api/extension/pair"
        summary = "/api/extension/summary"
        assert client.post(issue).status_code == 401
        assert client.post(issue, auth=admin["auth"]).status_code == 403
        old = client.post(issue, **admin).json()
        code = client.post(issue, **admin).json()
        assert client.post(pair, json=old).status_code == 401
        result = client.post(pair, json=code).json()
        assert client.post(pair, json=code).status_code == 401
        headers = {"Authorization": "Bearer " + result["token"]}
        assert client.get(summary, **admin).status_code == 401
        assert client.get("/api/summary", headers=headers).status_code == 401
        assert client.get("/api/devices", headers=headers).status_code == 401
        assert "token" not in client.get("/api/devices", **admin).text
        data = client.get(summary, headers=headers).json()
        assert data["counts"]["log"] == 3
        assert "secret" not in data["recent"][0]
        assert client.delete("/api/devices/" + str(result["id"]), **admin).is_success
        assert client.get(summary, headers=headers).status_code == 401
