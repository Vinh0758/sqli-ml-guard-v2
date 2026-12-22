"""Select a routing interval using only the development partition."""
import numpy as np

V2 = (.20, .80)
GRID = [(a,b) for a in (.005,.01,.025,.05,.1,.15,.2,.3)
        for b in (.7,.8,.9,.95,.99)]


def route(scores, band):
    low, high = band
    first, deep = scores.T
    use = (first >= low) & (first <= high)
    return (np.where(use, deep, first) >= .5).astype(int), use


def dev_mask(groups):
    # First hex digit from SHA256(group key), fixed before selection.
    return np.array([int(g[0], 16) < 8 for g in groups])


def choose(dev):
    if not dev:
        raise ValueError("Empty calibration data")
    trials = []
    for band in GRID:
        values, calls = [], 0
        for scores, labels in dev:
            if set(np.unique(labels)) != {0,1}:
                raise ValueError("Both classes required")
            pred, use = route(scores, band)
            tp = np.sum(pred * labels)
            values.append(float(2*tp/(pred.sum()+labels.sum())))
            calls += int(use.sum())
        trials.append((float(np.mean(values)), -calls, band))
    return max(trials)[2]


def load_candidate(models):
    """Load an offline candidate only after verifying its two V2 weights."""
    import hashlib
    import json
    import joblib
    from .cascade import Cascade
    from .charcnn import load_checkpoint

    config = json.loads((models/"v3/routing.json").read_text("utf8"))
    if config["weights"] != "v2" or config["version"] != "v3":
        raise ValueError("Unexpected version")
    for name in ["lr.joblib","charcnn.pt"]:
        if hashlib.sha256((models/"v2"/name).read_bytes()).hexdigest() != config["sha256"][name]:
            raise ValueError("Checkpoint mismatch")
    net, vocab = load_checkpoint(models/"v2/charcnn.pt")
    return Cascade(joblib.load(models/"v2/lr.joblib"),net,vocab,config["low"],config["high"])
