"""Audit priority and review queues at frozen V30 and V31b cutoffs."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
cache = runpy.run_path(str(ROOT / "scripts/173_cache_v31.py"))
from sqliguard.review32 import audit, counts, levels


def load():
    cfg = json.loads((ROOT / "reports/v31b_training.json").read_text())
    a, _ = cache["models"]()
    b = cache["v"]["read_model"](ROOT / "models/v31b/stack.joblib", cfg["sha256"])
    return a, b, cache["cfg"]["threshold"], cfg["selected"]["threshold"]


def route(x, models):
    a, b, left, right = models
    return levels(a.predict_proba(x)[:, 1], b.predict_proba(x)[:, 1], left, right)


def main():
    models = load()
    ref = json.loads((ROOT / "reports/v31b_results.json").read_text())
    out = dict(v30=models[2], v31b=models[3], sources={}, clinc={})
    for name, old in ref["sources"].items():
        with np.load(cache["OUT"] / f"{name}.npz") as d:
            row = audit(d["y"], route(d["x"], models))
        for key, label in (("tp", "sqli"), ("fp", "normal")):
            r = old[key]
            if (row[label]["priority"] != r["v30"] - r["removed"]
                    or row[label]["review"] != r["added"] + r["removed"]
                    or row[label]["n"] != r["n"]):
                raise ValueError("Unexpected baseline")
        out["sources"][name] = row
        print(name, row)
    with np.load(cache["OUT"] / "clinc.npz") as d:
        for part in ref["clinc"]:
            out["clinc"][part] = counts(route(d[part], models))
    (ROOT / "reports/v32_results.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
