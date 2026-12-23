"""Refit the grouped V28 stack with the raw SVM score from V29."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
prev = runpy.run_path(str(ROOT / "scripts/170_evaluate_v29.py"))
v29, v28 = prev["v29"], prev["v28"]
cache = v29["cache"]
from sqliguard.dataio import group_key
from sqliguard.stack28 import train

OUT = ROOT / "models/v30"


def read_model(path, sha):
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError("Unexpected checkpoint")
    return joblib.load(path)


def features(x, score):
    if x.shape != (len(score), 5) or score.ndim != 1:
        raise ValueError("Unaligned scores")
    data = np.column_stack((x, score))
    if not np.isfinite(data).all():
        raise ValueError("Nonfinite scores")
    return data


@threadpool_limits.wrap(limits=2)
def main():
    ref = json.loads((ROOT / "reports/v29_training.json").read_text())
    svm = read_model(v29["OUT"] / "svm.joblib", ref["sha256"])
    previous = json.loads((ROOT / "reports/v29_results.json").read_text())["sources"]
    prior = cache["prior"]
    seen = set()
    OUT.mkdir(exist_ok=True, parents=True)
    results = {}
    for name, rows in cache["datasets"]():
        seen.update(prior["digest"](group_key(t)).hex() for a, _ in rows for t in a)
        if name == "train":
            continue
        with np.load(v28["folder"] / f"{name}.npz") as d:
            y, ids, split = d["y"], d["ids"], d["split"]
            np.testing.assert_array_equal(y, [label for _, label in rows])
            groups = [json.dumps(sorted(prior["shape"](group_key(t)) for t in a)) for a, _ in rows]
            np.testing.assert_array_equal(ids, np.unique(groups, return_inverse=True)[1])
            x = features(d["x"], v29["scores"](svm, rows))
        if name == "dev":
            model, threshold, oof = train(x, y, ids, split, budget=6)
            path = OUT / "stack.joblib"
            joblib.dump(model, path)
            config = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          svm_sha256=ref["sha256"], threshold=threshold,
                          oof_tp=int(sum(oof[y == 1] >= threshold)),
                          oof_fp=int(sum(oof[y == 0] >= threshold)))
            (ROOT / "reports/v30_training.json").write_text(json.dumps(config, indent=2)+"\n")
            print(config, flush=True)
            continue
        pred = model.predict_proba(x)[:, 1] >= threshold
        old = x[:, -1] >= ref["threshold"]
        if dict(tp=int(old[y == 1].sum()), fp=int(old[y == 0].sum())) != previous[name]["v29"]:
            raise ValueError("V29 mismatch")
        results[name] = dict(v28=previous[name]["v28"], n_pos=int(y.sum()), n_neg=int(sum(y == 0)),
                             v29=previous[name]["v29"], v30=dict(tp=int(pred[y == 1].sum()),
                             fp=int(pred[y == 0].sum())), gained=int(sum(pred & ~old & (y == 1))),
                             lost=int(sum(old & ~pred & (y == 1))))
        print(name, results[name], flush=True)
    (OUT / "prior.txt").write_text("\n".join(sorted(seen)))
    (ROOT / "reports/v30_results.json").write_text(json.dumps(results, indent=2)+"\n")


if __name__ == "__main__":
    main()
