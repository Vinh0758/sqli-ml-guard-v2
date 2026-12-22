"""Demo server assembly for both integration paths."""
from pathlib import Path

import joblib
import torch
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .cascade import Cascade
from .charcnn import load_checkpoint
from .config import Settings
from .events import Events
from .middleware import SQLiGuardMiddleware


def protect(app, models: Path, source, settings=None):
    settings = settings or Settings()
    model = record = None
    if settings.mode != "off":
        torch.set_num_threads(2)
        cnn, vocab = load_checkpoint(models / "kaggle_charcnn.pt")
        model = Cascade(joblib.load(models / "kaggle_lr.joblib"), cnn, vocab, .2, .8)
        record = Events(settings, source).record
    app.add_middleware(SQLiGuardMiddleware, settings=settings, model=model, record=record)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    return app
