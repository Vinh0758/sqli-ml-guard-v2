"""Fit score ensembles on V9 fit groups. Select on disjoint development rows."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
from sqliguard.triage import features, SOURCES

DATA = ROOT / "data/processed"
MODEL = ROOT / "models/v11/stack.joblib"


def inputs(cnn, lr):
    x = features(cnn, lr)
    c = x[:, :, 0]
    return np.column_stack([c.mean(0), x[0, :, 1], c.std(0), np.median(c, axis=0)])


def select(pos, neg, valid):
    if not len(pos) or not len(neg):
        raise ValueError("Missing HTTP class")
    # Highest recall under a 5% empirical HTTP false alarm budget.
    lower = np.nextafter(np.sort(neg)[-1-int(.05*len(neg))], np.inf)
    eligible = pos[pos >= lower]
    cutoff = float(eligible.min() if len(eligible) else lower)
    counts = {}
    for source, (y, scores) in valid.items():
        pred = scores >= cutoff
        counts[source] = dict(tp=int(pred[y == 1].sum()), tn=int((~pred[y == 0]).sum()),
                              positive=int(y.sum()), negative=int((1-y).sum()))
    return dict(cutoff=cutoff, tp=int((pos >= cutoff).sum()), fp=int((neg >= cutoff).sum()),
                validation=counts)


def rank(row):
    # Give equal weight to HTTP recall and source-macro balanced accuracy.
    values = row["validation"].values()
    macro = np.mean([(r["tp"]/r["positive"] + r["tn"]/r["negative"])/2 for r in values])
    return (row["tp"]/row["positive"] + macro, -row["fp"])


@threadpool_limits.wrap(limits=2)
def main():
    hashes = json.loads((ROOT / "reports/v10_selection.json").read_text())["hashes"]

    def read(path):
        with np.load(DATA / path) as f:
            if f["hashes"].tolist() != hashes:
                raise ValueError("Base weights changed")
            return dict(f)

    train, labels, weights, valid = [], [], [], {}
    for name in SOURCES:
        d = read(f"v9/{name}.npz")
        x, y, mask = inputs(d["cnn"], d["lr"]), d["y"], d["fit"]
        if any(set(y[m]) != {0, 1} for m in (mask, ~mask)):
            raise ValueError("Need binary fit and validation")
        train.append(x[mask])
        labels.append(y[mask])
        weights.append(np.full(mask.sum(), 1/mask.sum()))
        valid[name] = y[~mask], x[~mask]
    x, y = np.vstack(train), np.concatenate(labels)
    w = np.concatenate(weights)*len(y)/len(weights)
    p, n = read("v10/dev.npz"), read("v9/http.npz")
    if not np.all(p["y"] == 1):
        raise ValueError("Positive request labels changed")
    trials, best = [], None
    for balanced in (False, True):
        for leaves in (0, 3, 7, 15, 31):
            model = (HistGradientBoostingClassifier(max_leaf_nodes=leaves, max_iter=120,
                     l2_regularization=2, early_stopping=False, random_state=42)
                     if leaves else LogisticRegression(max_iter=500, random_state=42))
            model.fit(x, y, sample_weight=w if balanced else None)

            def predict(a):
                return model.predict_proba(a)[:, 1]

            pos = predict(inputs(p["cnn"], p["lr"]))
            neg = np.maximum.reduceat(predict(inputs(n["cnn"], n["lr"])), n["starts"])
            row = select(pos, neg, {k: (z, predict(a)) for k, (z, a) in valid.items()})
            row.update(leaves=leaves, equal_sources=balanced, positive=len(pos), negative=len(neg))
            trials.append(row)
            if best is None or rank(row) > rank(best):
                best, winner = row, model
    MODEL.parent.mkdir(exist_ok=True, parents=True)
    joblib.dump(winner, MODEL)
    print(len(y), best)
    result = dict(hashes=hashes, fit=len(y), selected=best, trials=trials)
    (ROOT / "reports/v11_selection.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
