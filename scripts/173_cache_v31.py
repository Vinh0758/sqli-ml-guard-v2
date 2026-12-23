"""Cache aligned V30 features locally. Check against locked survey counts."""
import json
from pathlib import Path
import runpy

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
v = runpy.run_path(str(ROOT / "scripts/171_train_v30.py"))
from sqliguard.dataio import group_key

OUT = ROOT / "data/processed/v31"
cfg = json.loads((ROOT / "reports/v30_training.json").read_text())


def models():
    return (v["read_model"](v["OUT"] / "stack.joblib", cfg["sha256"]),
            v["read_model"](v["v29"]["OUT"] / "svm.joblib", cfg["svm_sha256"]))


@threadpool_limits.wrap(limits=2)
def main():
    model, svm = models()
    ref = json.loads((ROOT / "reports/v30_results.json").read_text())
    shape = v["cache"]["prior"]["shape"]
    OUT.mkdir(exist_ok=True, parents=True)
    for name, rows in v["cache"]["datasets"]():
        if name == "train":
            break
        with np.load(v["v28"]["folder"] / f"{name}.npz") as d:
            y, ids, split = d["y"], d["ids"], d["split"]
            np.testing.assert_array_equal(y, [label for _, label in rows])
            groups = [json.dumps(sorted(shape(group_key(t)) for t in a)) for a, _ in rows]
            np.testing.assert_array_equal(ids, np.unique(groups, return_inverse=True)[1])
            x = v["features"](d["x"], v["v29"]["scores"](svm, rows))
        if name != "dev":
            pred = model.predict_proba(x)[:, 1] >= cfg["threshold"]
            if dict(tp=int(pred[y == 1].sum()), fp=int(pred[y == 0].sum())) != ref[name]["v30"]:
                raise ValueError("V30 mismatch")
        np.savez(OUT / f"{name}.npz", x=x, y=y, ids=ids, split=split)
        print(name, len(y), flush=True)


if __name__ == "__main__":
    main()
