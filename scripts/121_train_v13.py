"""Constrained monotone score fusion, development data only."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
ev = runpy.run_path(str(ROOT / "scripts/118_evaluate_v11.py"))
train = ev["train"]
from sqliguard.triage import features, SOURCES

MODEL = ROOT / "models/v13/mono.joblib"


def inputs(d):
    return features(d["cnn"], d["lr"]).mean(0)


def blend(x, correction, alpha):
    return .05*x[:, 0] + .95*x[:, 1] + alpha*correction


def threshold(pos, neg):
    cutoff = np.sort(pos)[-87]
    if (neg >= cutoff).sum() > 13:
        return None
    return float(cutoff)


@threadpool_limits.wrap(limits=2)
def main():
    ref = json.loads((ROOT / "reports/v10_selection.json").read_text())

    def read(file):
        with np.load(train["DATA"] / file) as f:
            if f["hashes"].tolist() != ref["hashes"]:
                raise ValueError("Base model mismatch")
            return dict(f)

    xs, ys, ws, valid = [], [], [], {}
    for name in SOURCES:
        d = read(f"v9/{name}.npz")
        x, y, m = inputs(d), d["y"], d["fit"]
        xs.append(x[m])
        ys.append(y[m])
        ws.append(np.full(m.sum(), 1/m.sum()))
        valid[name] = x[~m], y[~m]
    x, y = np.vstack(xs), np.concatenate(ys)
    w = np.concatenate(ws)*len(y)/len(ws)
    p, n = read("v10/dev.npz"), read("v9/http.npz")
    if len(p["y"]) != 151 or not np.all(p["y"] == 1) or len(n["starts"]) != 344:
        raise ValueError("Unexpected HTTP split")
    a, b = inputs(p), inputs(n)
    trials, best = [], None
    for equal in (False, True):
        for leaves in (3, 7, 15, 31):
            model = HistGradientBoostingClassifier(monotonic_cst=[1, 1], max_leaf_nodes=leaves,
                max_iter=100, l2_regularization=2, early_stopping=False, random_state=42)
            model.fit(x, y, sample_weight=w if equal else None)
            ca, cb = model.decision_function(a), model.decision_function(b)
            cv = {k: model.decision_function(v) for k, (v, _) in valid.items()}
            for alpha in (0, .01, .025, .05, .1, .2, .4, .8, 1.6):
                if alpha == 0 and (equal or leaves != 3):
                    continue
                pos = blend(a, ca, alpha)
                neg = np.maximum.reduceat(blend(b, cb, alpha), n["starts"])
                t = threshold(pos, neg)
                row = dict(equal=equal, leaves=leaves, alpha=alpha, cutoff=t)
                trials.append(row)
                if t is None:
                    continue
                scores = []
                for k, (v, z) in valid.items():
                    pred = blend(v, cv[k], alpha) >= t
                    scores.append((pred[z == 1].mean() + (~pred[z == 0]).mean())/2)
                row.update(tp=int((pos >= t).sum()), fp=int((neg >= t).sum()),
                           macro_balanced_accuracy=float(np.mean(scores)))
                rank = (row["macro_balanced_accuracy"], -row["fp"], -alpha)
                if best is None or rank > best:
                    best, winner, selected = rank, model, row
    if best is None:
        raise ValueError("No feasible candidate")
    MODEL.parent.mkdir(exist_ok=True, parents=True)
    joblib.dump(winner, MODEL)
    result = dict(hashes=ref["hashes"], fit=len(y), selected=selected, trials=trials)
    (ROOT / "reports/v13_selection.json").write_text(json.dumps(result, indent=2)+"\n")
    print(selected)


if __name__ == "__main__":
    main()
