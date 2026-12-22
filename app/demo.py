"""Local shop demonstration. Run python app/demo.py."""
from pathlib import Path
import sys

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.runtime import protect


def shop():
    app = FastAPI(title="SQLi Guard Demo")

    @app.get("/")
    def home():
        return HTMLResponse(Path(__file__).with_name("shop.html").read_text("utf8"))

    @app.get("/products")
    def products(q: str = ""):
        names = ["Laptop", "Điện thoại", "Chuột không dây", "Bàn phím", "Màn hình"]
        return [name for name in names if q.casefold() in name.casefold()]

    @app.post("/feedback")
    def feedback(body: dict):
        return {"received": bool(body.get("comment"))}

    return app


def create_app():
    return protect(shop(), ROOT / "models", "middleware")


if __name__ == "__main__":
    uvicorn.run(create_app(), host="127.0.0.1", port=8767, access_log=False)
