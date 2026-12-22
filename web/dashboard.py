"""Read-only monitoring for one self-hosted installation."""
import os
from pathlib import Path
import secrets
import sys

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.middleware.trustedhost import TrustedHostMiddleware

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.config import Settings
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


def create_app(store, secret):
    if not secret:
        raise ValueError("Missing dashboard password")

    def authorize(creds: HTTPBasicCredentials = Depends(HTTPBasic())):
        if creds.username != "admin" or not secrets.compare_digest(
                creds.password.encode(), secret.encode()):
            raise HTTPException(401, "Unauthorized", headers={"WWW-Authenticate": "Basic"})

    app = FastAPI(dependencies=[Depends(authorize)], docs_url=None, redoc_url=None,
                  openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.get("/")
    def index():
        return HTMLResponse(Path(__file__).with_name("dashboard.html").read_text("utf8"))

    @app.get("/api/summary")
    def summary():
        try:
            return store.snapshot()
        except Exception:
            raise HTTPException(503, "Event store unavailable") from None

    return app


if __name__ == "__main__":
    uvicorn.run(create_app(Events(Settings(), "dashboard"), password()),
                host="127.0.0.1", port=8768, access_log=False)
