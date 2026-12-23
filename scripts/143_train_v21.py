"""Train the V21 hybrid with the same optimizer and split as V20."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
training = runpy.run_path(str(ROOT / "scripts/140_train_v20.py"))
from sqliguard.hybrid import Hybrid, LIMIT

if __name__ == "__main__":
    training["main"](Hybrid, LIMIT, ROOT / "models/v21")
