"""Local shop demonstration. Run python app/demo.py."""
from pathlib import Path
import sys

import joblib
import torch
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.cascade import Cascade
from sqliguard.charcnn import load_checkpoint
from sqliguard.config import Settings
from sqliguard.middleware import SQLiGuardMiddleware


def create_app():
    settings = Settings()
    model = None
    if settings.mode != "off":
        torch.set_num_threads(2)
        cnn, vocab = load_checkpoint(ROOT / "models/kaggle_charcnn.pt")
        model = Cascade(joblib.load(ROOT / "models/kaggle_lr.joblib"), cnn, vocab, .2, .8)
    app = FastAPI(title="SQLi Guard Demo")
    app.add_middleware(SQLiGuardMiddleware, settings=settings, model=model)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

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


if __name__ == "__main__":
    uvicorn.run(create_app(), host="127.0.0.1", port=8767, access_log=False)
