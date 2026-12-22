"""Read-only monitoring for one self-hosted installation."""
import os
from pathlib import Path
import secrets
import sys

import uvicorn
from fastapi import Body, Header, Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.middleware.trustedhost import TrustedHostMiddleware

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.config import Settings
from sqliguard.devices import Devices
from sqliguard.events import Events


def password():
    value = os.getenv("GUARD_ADMIN_PASSWORD")
    if value:
        return value
    file = ROOT / "data/interim/dashboard.key"
    file.parent.mkdir(parents=True, exist_ok=True)
    if not file.exists():
        with file.open("x", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(24))
    return file.read_text("ascii").strip()


def create_app(store, secret, devices=None):
    if not secret:
        raise ValueError("Missing dashboard password")

    def authorize(creds: HTTPBasicCredentials = Depends(HTTPBasic())):
        if creds.username != "admin" or not secrets.compare_digest(
                creds.password.encode(), secret.encode()):
            raise HTTPException(401, "Unauthorized", headers={"WWW-Authenticate": "Basic"})

    devices = devices or Devices(ROOT / "data/interim/devices.db")
    admin = [Depends(authorize)]
    app = FastAPI( docs_url=None, redoc_url=None,
                  openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.get("/", dependencies=admin)
    def index():
        return HTMLResponse(Path(__file__).with_name("dashboard.html").read_text("utf8"))

    @app.get("/api/summary", dependencies=admin)
    def summary():
        try:
            return store.snapshot()
        except Exception:
            raise HTTPException(503, "Event store unavailable") from None

    def mutation(x_guard_admin: str = Header("")):
        if x_guard_admin != "1":
            raise HTTPException(403)

    @app.get("/api/devices", dependencies=admin)
    def listing():
        return devices.listing()

    @app.post("/api/devices/code", dependencies=admin + [Depends(mutation)])
    def issue():
        return {"code": devices.issue()}

    @app.delete("/api/devices/{device}", dependencies=admin + [Depends(mutation)])
    def revoke(device: int):
        devices.revoke(device)
        return {"revoked": device}

    @app.post("/api/extension/pair")
    def pair(code: str = Body(embed=True, min_length=16, max_length=16)):
        result = devices.pair(code)
        if not result:
            raise HTTPException(401)
        return result

    @app.get("/api/extension/summary")
    def extension(authorization: str = Header("")):
        if not authorization.startswith("Bearer ") or not devices.valid(authorization[7:]):
            raise HTTPException(401)
        data = summary()
        return {"counts": {k: data["counts"].get(k, 0) for k in ("log", "block", "incomplete")},
                "recent": [{k: row[k] for k in ("id", "ts", "action")}
                           for row in data["recent"][:5]]}

    return app


if __name__ == "__main__":
    uvicorn.run(create_app(Events(Settings(), "dashboard"), password()),
                host="127.0.0.1", port=8768, access_log=False)
