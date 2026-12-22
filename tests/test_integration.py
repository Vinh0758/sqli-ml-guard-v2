import runpy
from pathlib import Path
from types import SimpleNamespace

import httpx
from fastapi.testclient import TestClient

from sqliguard.middleware import SQLiGuardMiddleware

ROOT = Path(__file__).resolve().parents[1]
proxy = runpy.run_path(str(ROOT / "app/proxy.py"))["proxy"]
dashboard = runpy.run_path(str(ROOT / "web/dashboard.py"))["create_app"]


def test_upstream_is_fixed_and_redirect_not_followed():
    seen = []

    async def backend(req):
        seen.append(req)
        return httpx.Response(302, headers={"location": "/login", "connection": "close"},
                              stream=httpx.ByteStream(b"redirect"))

    client = TestClient(proxy(8770, httpx.MockTransport(backend)))
    r = client.post("/shop?q=a&q=b", json={"name": "demo"},
                    headers={"x-forwarded-host": "other"}, follow_redirects=False)
    assert r.status_code == 302 and len(seen) == 1
    assert str(seen[0].url) == "http://127.0.0.1:8770/shop?q=a&q=b"
    assert "x-forwarded-host" not in seen[0].headers
    assert seen[0].content == r.request.content
    assert "connection" not in r.headers


def test_dashboard_authentication():
    store = SimpleNamespace(snapshot=lambda: {"counts": {}, "recent": []})
    client = TestClient(dashboard(store, "test-only"), base_url="http://127.0.0.1")
    assert client.get("/").status_code == 401
    assert client.get("/api/summary", auth=("admin", "bad")).status_code == 401
    r = client.get("/api/summary", auth=("admin", "test-only"))
    assert r.json() == store.snapshot() and r.headers["cache-control"] == "no-store"


def test_blocked_event_omits_content_even_when_database_down():
    stored = []

    def write(method, event):
        stored.append(event)
        raise RuntimeError()

    model = SimpleNamespace(classify=lambda values: [
        SimpleNamespace(score=.9, source="lr", attack_type=None)])
    app = SQLiGuardMiddleware(proxy(8770), mode="block", model=model, record=write)
    assert TestClient(app).get("/?x=private").status_code == 403
    assert stored[0]["action"] == "block" and "private" not in str(stored)
