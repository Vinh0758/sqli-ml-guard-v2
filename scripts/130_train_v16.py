"""Bounded neural correction of the locked V13 margin on development groups."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/126_train_v14.py"))
MODEL = ROOT / "models/v16/neural.joblib"


def correction(model, x):
    return 2*model.predict_proba(x)[:, 1]-1


def adjust(pairs, gate):
    # In gated mode only lower scores for MLP probabilities below 0.01.
    return [(m, np.minimum(c+.98, 0)*50 if gate else c) for m, c in pairs]


def threshold(pairs, scale, relaxed=False):
    # Only the second experiment permits a 1% relative loss on Mendeley.
    limits = []
    for i, (margin, change) in enumerate(pairs):
        count = int((margin >= 0).sum())
        if relaxed and i == 2:
            count -= count // 100
        if not count:
            raise ValueError("No detected development positives")
        limits.append(np.sort(margin + scale*change)[-count])
    return float(min(limits))


@threadpool_limits.wrap(limits=2)
def main():
    assert tuple(base['v']['SOURCES']) == ('kaggle', 'rb', 'mendeley')
    mono = joblib.load(base["v"]["MODEL"])

    def load(path):
        d = base["read"](path)
        return base["design"](d, mono), d

    xs, ys, pos, neg = [], [], [], []
    for name in base["v"]["SOURCES"]:
        x, d = load(f"v9/{name}.npz")
        y, m = d["y"], d["fit"]
        xs.append(x[m])
        ys.append(y[m])
        pos.append(x[~m & (y == 1)])
        neg.append(x[~m & (y == 0)])
    es, _ = load("v14/es.npz")
    jp, _ = load("v14/jp.npz")
    http, p = load("v10/dev.npz")
    normal, n = load("v9/http.npz")
    if not np.all(p["y"] == 1) or len(http) != 151 or len(n["starts"]) != 344:
        raise ValueError("HTTP split mismatch")
    pos.append(http)
    neg.extend([jp, normal])
    trials, best = [], None
    for use_es in (False, True):
        x = np.vstack(xs + ([es] if use_es else []))
        y = np.concatenate(ys + ([np.zeros(len(es), dtype=int)] if use_es else []))
        for layers in ((8,), (24, 8), (32, 16, 8)):
            model = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=layers,
                random_state=42, max_iter=120, batch_size=512, tol=.0002, alpha=.01))
            model.fit(x, y)
            positive = [(a[:, 0], correction(model, a)) for a in pos]
            negative = [(a[:, 0], correction(model, a)) for a in neg]
            for gate in (False, True):
                for relaxed in (False, True):
                    for scale in (0., .025, .05, .1, .2, .4, .8, 1.6, 3.2):
                        t = threshold(adjust(positive, gate), scale, relaxed) if scale or relaxed else 0.
                        alarms = [m+scale*c >= t for m, c in adjust(negative, gate)]
                        alarms[-1] = np.logical_or.reduceat(alarms[-1], n["starts"])
                        row = dict(gate=gate, relaxed=relaxed, es=use_es, layers=list(layers), scale=scale, cutoff=t,
                                   tp=[int((m+scale*c >= t).sum()) for m, c in adjust(positive, gate)],
                                   fp=[int(a.sum()) for a in alarms], n=[len(a) for a in alarms])
                        trials.append(row)
                        if row["fp"][-1] > 13:
                            continue
                        rank = (float(np.mean([a.mean() for a in alarms])), scale, use_es)
                        if best is None or rank < best:
                            best, winner, selected = rank, model, row
    MODEL.parent.mkdir(exist_ok=True, parents=True)
    joblib.dump(winner, MODEL)
    result = dict(selected=selected, trials=trials, sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest())
    (ROOT / "reports/v16_selection.json").write_text(json.dumps(result, indent=2)+"\n")
    print(selected)


if __name__ == "__main__":
    main()
