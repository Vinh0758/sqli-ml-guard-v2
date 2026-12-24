"""Compare morphology subsets on development only, with V30 as control."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
prep = runpy.run_path(str(ROOT / "scripts/177_structure_v33.py"))
from sqliguard.stack28 import train

OUT = ROOT / "models/v33"
ARMS = {"control": [], "composition": [1, 2, 3, 4], "runs": [0, 5, 6], "all": list(range(7))}


def design(x, extra, arm):
    return np.column_stack([x, extra[:, ARMS[arm]]])


@threadpool_limits.wrap(limits=2)
def main():
    trials = {}
    models = {}
    with np.load(prep["OUT"] / "dev.npz") as d:
        y = d["y"]
        for arm in ARMS:
            x = design(d["x"], d["extra"], arm)
            model, threshold, p = train(x, y, d["ids"], d["split"], budget=6)
            trials[arm] = dict(threshold=threshold, tp=int(sum(p[y == 1] >= threshold)),
                               fp=int(sum(p[y == 0] >= threshold)))
            models[arm] = model
    if trials["control"]["threshold"] != prep["cache"]["cfg"]["threshold"]:
        raise ValueError("Control mismatch")
    arm = max((k for k in trials if k != "control"),
              key=lambda k: (trials[k]["tp"], -trials[k]["fp"], -len(ARMS[k])))
    OUT.mkdir(exist_ok=True, parents=True)
    path = OUT / "stack.joblib"
    joblib.dump(models[arm], path)
    out = dict(selected=arm, trials=trials, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(out)
    (ROOT / "reports/v33_training.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
