"""Fit a constrained HTTP review rule on development requests only."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def requests(values, starts):
    return np.maximum.reduceat(values, starts)


def supplement(d, weight, penalty):
    return requests(weight*d["word"] + (1-weight)*d["char"] +
                    penalty*np.minimum(d["adjusted"], 0.), d["starts"])


def predict(d, rule):
    high = requests(d["adjusted"], d["starts"]) >= 0
    original = requests(d["original"], d["starts"]) >= 0
    extra = supplement(d, rule["weight"], rule["penalty"]) >= rule["cutoff"]
    return high, (original | extra) & ~high


def choose(d, buffer=0.):
    y = d["y"].astype(bool)
    baseline = requests(d["original"], d["starts"]) >= 0
    if (y.sum(), (~y).sum(), baseline[y].sum(), baseline[~y].sum()) != (151, 344, 87, 13):
        raise ValueError("Development split mismatch")
    trials = []
    for weight in np.linspace(0, 1, 21):
        for penalty in (0., .025, .05, .1, .2, .4, .8, 1.6):
            scores = supplement(d, weight, penalty)
            boundary = scores[~baseline & ~y].max()
            valid = scores[~baseline & y & (scores > boundary+buffer)]
            # Tightest cutoff that preserves every eligible positive.
            cutoff = float(valid.min()) if len(valid) else float(np.nextafter(boundary+buffer, np.inf))
            trials.append(dict(weight=float(weight), penalty=penalty, cutoff=cutoff,
                               extra=int(len(valid)), gap=float(cutoff-boundary)))
    return max(trials, key=lambda t: (t["extra"], t["gap"]/(1+t["penalty"]))), trials


if __name__ == "__main__":
    with np.load(ROOT / "data/processed/v19/dev.npz") as d:
        selected, trials = choose(dict(d))
        conservative, _ = choose(dict(d), .1)
    print(selected, conservative)
    (ROOT / "reports/v19_selection.json").write_text(json.dumps(dict(
        selected=selected, conservative=conservative, trials=trials), indent=2)+"\n")
