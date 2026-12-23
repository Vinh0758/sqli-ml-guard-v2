"""Choose a supplementary review detector without access to external surveys."""
import hashlib
import json
import sys
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/132_train_v17.py"))
base, v = train["base"], train["v"]


def cutoff(scores, budget, floor=.9):
    if budget < 0 or not np.isfinite(scores).all():
        raise ValueError("Invalid budget or scores")
    if len(scores) <= budget:
        return floor
    return max(floor, float(np.nextafter(np.sort(scores)[-budget-1], np.inf)))


def predict(model, texts):
    if isinstance(model, tuple):
        vec, svc = model
        return svc.decision_function(vec.transform(texts))
    return model.predict_proba(train["features"](texts))[:, 1]


def original(texts, starts, bundle, mono):
    cnn, lr = v["ev"]["v8"]["score"](texts, bundle)
    margin = base["design"](dict(cnn=cnn, lr=lr), mono)[:, 0]
    return np.maximum.reduceat(margin, starts) >= 0


@threadpool_limits.wrap(limits=2)
def main(version=17, relaxed=False):
    torch.set_num_threads(2)
    p = runpy.run_path(str(ROOT / "scripts/113_http_v10.py"))["development"]()[0]
    n = runpy.run_path(str(ROOT / "scripts/110_http_dev.py"))["development"]()[0]
    if len(p) != 151 or len(n) != 344 or not all(y == 1 for _, y in p):
        raise ValueError("Unexpected HTTP split")
    rows = [[t] for t, _ in p]+n
    texts = [t for a in rows for t in a]
    starts = np.cumsum([0]+[len(a) for a in rows[:-1]])
    bundle = v["ev"]["v8"]["models"]()
    if bundle[-1] != base["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    alerts = original(texts, starts, bundle, joblib.load(v["MODEL"]))
    pos = np.arange(len(rows)) < len(p)
    if (alerts[pos].sum(), alerts[~pos].sum()) != (87, 13):
        raise ValueError("V13 mismatch")
    if version not in (17, 18):
        raise ValueError("Unknown experiment")
    trials = []
    for leaves in ((7, 31, 63) if version == 17 else ("char", "char_wb")):
        path = ROOT / f"models/v{version}/{leaves}.joblib"
        model = joblib.load(path)
        scores = np.maximum.reduceat(predict(model, texts), starts)
        for budget in range(5):
            floor = (.0 if version == 17 else -10.) if relaxed else (.9 if version == 17 else 0.)
            t = cutoff(scores[~alerts & ~pos], budget, floor)
            rescued = ~alerts & (scores >= t)
            trials.append(dict(leaves=leaves, budget=budget, cutoff=t,
                tp=int(rescued[pos].sum()), fp=int(rescued[~pos].sum()),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    selected = max(trials, key=lambda r: (r["tp"], -r["fp"], r["cutoff"]))
    print(selected)
    suffix = "_low" if relaxed else ""
    (ROOT / f"reports/v{version}{suffix}_selection.json").write_text(json.dumps(dict(
        selected=selected, trials=trials), indent=2)+"\n")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 17, '--low' in sys.argv)
