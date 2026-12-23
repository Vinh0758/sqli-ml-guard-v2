"""Keep V10 high flags and learn a supplementary threshold on development only."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ev = runpy.run_path(str(ROOT / "scripts/118_evaluate_v11.py"))
train = ev["train"]
from sqliguard.http_priority import queues


def supplement(pos, neg, base_pos, base_neg):
    remaining = int(.05 * len(neg)) - base_neg.sum(1)
    if remaining.min() < 0:
        raise ValueError("Existing rule exceeds development budget")
    lower = max(np.sort(neg[~row])[-1-budget] for row, budget in zip(base_neg, remaining))
    eligible = pos[(pos > lower) & (~base_pos).any(0)]
    return float(eligible.min()) if len(eligible) else None


def main():
    rule = json.loads((ROOT / "reports/v10_selection.json").read_text())
    model = joblib.load(train["MODEL"])

    def scores(d, starts=None):
        if d["hashes"].tolist() != rule["hashes"]:
            raise ValueError("Base weights changed")
        x = d["cnn"], d["lr"]
        values = model.predict_proba(train["inputs"](*x))[:, 1]
        if starts is not None:
            values = np.maximum.reduceat(values, starts)
        return values, queues(*x, rule["selected"], starts)[0]

    with np.load(train["DATA"] / "v10/dev.npz") as p, np.load(train["DATA"] / "v9/http.npz") as n:
        pos, bp = scores(p)
        neg, bn = scores(n, n["starts"])
    cutoff = supplement(pos, neg, bp, bn)
    result = dict(cutoff=cutoff)
    if cutoff is not None:
        result.update(tp=(bp | (pos >= cutoff)).sum(1).tolist(), fp=(bn | (neg >= cutoff)).sum(1).tolist())
    print(result, flush=True)
    (ROOT / "reports/v12_selection.json").write_text(json.dumps(result, indent=2)+"\n")
    if cutoff is None:
        return
    report = {}
    for name in ("http", "params", "kaggle", "rb", "mendeley"):
        with np.load(train["DATA"] / f"v11/{name}.npz") as d:
            values, base = scores(d, d["starts"])
            pred = base | (values >= cutoff)
            report[name] = ev["metrics"](d["y"], pred.mean(0), d["ids"])
    (ROOT / "reports/v12_evaluation.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
