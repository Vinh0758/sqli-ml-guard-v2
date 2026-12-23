"""Train a second-stage priority model. Preserve V13 alerts for review."""
import json
import sys
from pathlib import Path
import runpy

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
prep = runpy.run_path(str(ROOT / "scripts/125_cache_v14.py"))
v = prep["v"]
DATA = ROOT / "data/processed"
MODEL = ROOT / "models/v14/priority.joblib"
REF = json.loads((ROOT / "reports/v13_selection.json").read_text())


def read(path):
    with np.load(DATA / path) as d:
        if d["hashes"].tolist() != REF["hashes"]:
            raise ValueError("Base scores changed")
        return dict(d)


def design(d, mono):
    x = v["inputs"](d)
    r = REF["selected"]
    margin = v["blend"](x, mono.decision_function(x), r["alpha"]) - r["cutoff"]
    return np.column_stack([margin, x, d["cnn"].std(0)])


def priority(x, model, starts=None):
    scores = np.where(x[:, 0] >= 0, model.predict_proba(x)[:, 1], -1.)
    return scores if starts is None else np.maximum.reduceat(scores, starts)


def cutoff(dev, relaxed=False):
    # V15 permits a small queue for manual review, retaining at least one high.
    minima = []
    for scores in dev:
        detected = scores[scores >= 0]
        if not len(detected):
            raise ValueError("No positive controls")
        budget = min(len(detected)-1, int(np.ceil(.01*len(detected)))) if relaxed else 0
        minima.append(np.sort(detected)[budget])
    return float(min(minima))


@threadpool_limits.wrap(limits=2)
def main(version=14):
    if version not in (14, 15):
        raise ValueError("Invalid version")
    mono = joblib.load(v["MODEL"])
    xs, ys, controls = [], [], []
    for name in v["SOURCES"]:
        d = read(f"v9/{name}.npz")
        x, m, y = design(d, mono), d["fit"], d["y"]
        xs.append(x[m])
        ys.append(y[m])
        controls.append(x[~m & (y == 1)])
    es, jp = [design(read(f"v14/{name}.npz"), mono) for name in ("es", "jp")]
    pos, neg = read("v10/dev.npz"), read("v9/http.npz")
    if not np.all(pos["y"] == 1):
        raise ValueError("Unexpected HTTP labels")
    controls.append(design(pos, mono))
    normal = design(neg, mono)
    x = np.vstack(xs + [es])
    y = np.concatenate(ys + [np.zeros(len(es), dtype=int)])
    trials, best = [], None
    for weight in (0., .1, .5, 1., 3.):
        weights = np.ones(len(x))
        weights[-len(es):] = weight
        for leaves in (3, 7, 15):
            model = HistGradientBoostingClassifier(max_leaf_nodes=leaves, max_iter=120,
                l2_regularization=2, early_stopping=False, random_state=42)
            active = weights > 0
            model.fit(x[active], y[active], sample_weight=weights[active])
            scores = [priority(a, model) for a in controls]
            t = cutoff(scores, relaxed=version == 15)
            http = priority(normal, model, neg["starts"])
            shopping = priority(jp, model)
            row = dict(positive_review=[int(((a >= 0) & (a < t)).sum()) for a in scores],
                       weight=weight, leaves=leaves, cutoff=t, http_tp=int((scores[-1] >= t).sum()),
                       http_fp=int((http >= t).sum()), jp_high=int((shopping >= t).sum()))
            trials.append(row)
            rank = (row["jp_high"], row["http_fp"], weight, leaves)
            if best is None or rank < best:
                best, winner, selected = rank, model, row
    target = ROOT / f"models/v{version}/priority.joblib"
    target.parent.mkdir(exist_ok=True, parents=True)
    joblib.dump(winner, target)
    result = dict(fit=len(y)-len(es), weak_es=len(es), selected=selected, trials=trials)
    (ROOT / f"reports/v{version}_selection.json").write_text(json.dumps(result, indent=2)+"\n")
    print(selected)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 14)
