"""Learn bounded role offsets from single-field development requests only."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
prep = runpy.run_path(str(ROOT / "scripts/156_context_v25.py"))
from sqliguard.context_calibration import apply, fit_offsets


def fit(d, keep, penalty):
    starts = d["starts"]
    mask = keep & (np.diff(np.r_[starts, len(d["margin"])]) == 1)
    idx = starts[mask]
    return fit_offsets(d["margin"][idx], d["roles"][idx], d["y"][mask], d["ids"][mask], penalty)


def predict(d, offsets):
    return apply(d["margin"], d["roles"], d["starts"], offsets)


def main():
    with np.load(prep["OUT"] / "dev.npz") as f:
        d = dict(f)
    y = d["y"]
    trials = []
    for penalty in (.5, 2., 8., 32., 128.):
        pred = np.zeros(len(y), dtype=bool)
        loss = []
        for fold in range(5):
            test = d["split"] == fold
            if np.intersect1d(d["ids"][test], d["ids"][~test]).size:
                raise ValueError("Group leakage")
            offsets = fit(d, ~test, penalty)
            pred[test] = predict(d, offsets)[test]
            adjusted = d["margin"] + np.array([offsets.get(r, 0.) for r in d["roles"]])
            z = np.maximum.reduceat(adjusted, d["starts"])[test]
            loss.extend(np.logaddexp(0, (1-2*y[test])*z))
        trials.append(dict(penalty=penalty, loss=float(np.mean(loss)),
                           tp=int(pred[y == 1].sum()), fp=int(pred[y == 0].sum())))
    valid = [r for r in trials if r["fp"] <= 13]
    chosen = min(valid or trials, key=lambda r: (r["fp"] if not valid else 0, -r["tp"], r["loss"]))
    offsets = fit(d, np.ones(len(y), dtype=bool), chosen["penalty"])
    single = np.diff(np.r_[d["starts"], len(d["margin"])]) == 1
    roles = d["roles"][d["starts"]]
    support = {str(r): [int((single & (roles == r) & (y == label)).sum()) for label in (0, 1)]
               for r in np.unique(roles)}
    report = dict(trials=trials, selected=chosen, meets_budget=bool(valid), offsets=offsets, support=support)
    print(report)
    (ROOT / "reports/v25_selection.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
