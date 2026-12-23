"""Evaluate the fixed quarantine experiment even if a control wins on dev."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
evaluation = runpy.run_path(str(ROOT / "scripts/151_evaluate_v23.py"))

if __name__ == "__main__":
    evaluation["main"](ROOT / "models/v24", ("control", "random", "quarantine"), "quarantine")
