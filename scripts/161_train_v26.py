"""Use only the old HTTP development split to learn V26 and calibrate V13."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
cache = runpy.run_path(str(ROOT / "scripts/160_scores_v26.py"))
from sqliguard.disagreement import fit, probability, calibration, decide, choose_cutoff


def select(x, y, groups, split):
    trials = []
    for penalty in (.01, .1, 1., 10., 100.):
        p = np.zeros(len(y))
        for fold in range(5):
            valid = split == fold
            if not valid.any() or np.intersect1d(groups[valid], groups[~valid]).size:
                raise ValueError("Invalid grouped folds")
            model = fit(x[~valid], y[~valid], penalty)
            p[valid] = probability(x[valid], model)
        stats = calibration(y, p)
        trials.append((stats["brier"], penalty, p, stats))
    _, penalty, p, stats = min(trials, key=lambda a: a[0])
    result = dict(penalty=penalty, oof=stats, model=fit(x, y, penalty),
                  trials=[dict(penalty=r, brier=b) for b, r, _, _ in trials])
    return result, p


def main():
    with np.load(cache["OUT"] / "dev.npz") as d:
        x, y, groups, split = (d[k] for k in ("x", "y", "ids", "split"))
    if (len(y), y.sum(), x.shape[1]) != (495, 151, 5) or set(split) != set(range(5)):
        raise ValueError("Unexpected development split")
    baseline, _ = select(x[:, :1], y, groups, split)
    ensemble, p = select(x, y, groups, split)
    cutoff = choose_cutoff(x, y, p)
    pred = decide(x, p, cutoff)
    final = decide(x, probability(x, ensemble["model"]), cutoff)
    report = dict(columns=["v13", "v18_char", "v18_word", "v22", "v23"],
                  v13=baseline, v26=ensemble, cutoff=cutoff)
    for name, a in (("oof", pred), ("refit", final)):
        report[name] = dict(tp=int(a[y == 1].sum()), fp=int(a[y == 0].sum()))
    print(report["oof"], report["refit"], cutoff, ensemble["model"])
    (ROOT / "reports/v26_selection.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
