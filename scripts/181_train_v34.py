"""Freeze V34 on six base scores from dev, without raw composition ratios."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
audit = runpy.run_path(str(ROOT / "scripts/179_audit_v33.py"))
from sqliguard.stability34 import partitions, fit, rank

DATA = audit["prep"]["OUT"]
PATH = ROOT / "models/v34/stack.joblib"


@threadpool_limits.wrap(limits=2)
def main():
    with np.load(DATA / "dev.npz") as d:
        x, y = d["x"], d["y"]
        splits = partitions(y, d["ids"], d["split"])
    trials = {}
    models = {}
    for depth, leaf in [(None, 5), (4, 5), (6, 5), (6, 10), (8, 10), (8, 15)]:
        name = "control" if depth is None else f"d{depth}_leaf{leaf}"
        models[name], row = fit(x, y, splits, depth, leaf)
        trials[name] = row
        print(name, row, flush=True)
    selected = max((k for k in trials if k != "control"), key=lambda k: rank(trials[k]))
    PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(models[selected], PATH)
    report = dict(selected=selected, trials=trials, sha256=hashlib.sha256(PATH.read_bytes()).hexdigest())
    (ROOT / "reports/v34_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
