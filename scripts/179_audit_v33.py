"""Evaluate locked V33 and recurring misses. Persist aggregates only."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/178_train_v33.py"))
prep = train["prep"]
base = prep["base"]
v = prep["cache"]["v"]
prev = v["prev"]


def load():
    cfg = json.loads((ROOT / "reports/v33_training.json").read_text())
    model = v["read_model"](train["OUT"] / "stack.joblib", cfg["sha256"])
    arm = cfg["selected"]

    def predict(x, extra):
        p = model.predict_proba(train["design"](x, extra, arm))[:, 1]
        return p >= cfg["trials"][arm]["threshold"]

    return predict


def main():
    predict = load()
    models = base["load"]()
    stack, cutoff, _ = v["v28"]["fit"]()
    svm_cutoff = json.loads((ROOT / "reports/v29_training.json").read_text())["threshold"]
    rule, limit = prev["bench"]["config"]()
    ref = json.loads((ROOT / "reports/v32_results.json").read_text())["sources"]
    out = {}
    for name, old in ref.items():
        with np.load(prep["OUT"] / f"{name}.npz") as d:
            x, y, ids, extra = d["x"], d["y"], d["ids"], d["extra"]
        pred = predict(x, extra)
        levels = base["route"](x, models)
        if base["audit"](y, levels) != old:
            raise ValueError("V32 mismatch")
        old27 = np.array([prev["v27"]["route"](r.__getitem__, rule, limit) for r in x[:, :5]]) > 0
        old28 = stack.predict_proba(x[:, :5])[:, 1] >= cutoff
        pos = y == 1
        recurring = pos & ~old27 & ~old28 & (x[:, -1] < svm_cutoff) & (levels == 0)
        groups, sizes = np.unique(ids[recurring], return_counts=True)
        recovered = recurring & pred
        row = dict(tp=int(pred[pos].sum()), fp=int(pred[~pos].sum()),
                   gained=int((pos & pred & (levels == 0)).sum()),
                   lost=int((pos & ~pred & (levels > 0)).sum()),
                   recurring=int(recurring.sum()), groups=len(groups),
                   largest=int(sizes.max(initial=0)), recovered=int(recovered.sum()),
                   recovered_groups=len(np.unique(ids[recovered])))
        out[name] = row
        print(name, *row.values())
    (ROOT / "reports/v33_results.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
