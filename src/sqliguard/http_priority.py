"""Select two nested HTTP alert queues on development rows only."""
import numpy as np
from scipy.special import expit
from .triage import features


def score(cnn, lr, weight, starts=None):
    if not 0 <= weight <= 1:
        raise ValueError("Invalid LR weight")
    x = features(cnn, lr)
    values = expit(x @ np.array([1-weight, weight]))
    if starts is None:
        return values
    if (not len(starts) or starts[0] != 0 or starts[-1] >= len(lr)
            or np.any(np.diff(starts) <= 0)):
        raise ValueError("Invalid request boundaries")
    return np.maximum.reduceat(values, starts, axis=1)


def choose(positive, negative):
    # Separate sources supply the two labels. Do not fit a probability model.
    trials = []
    for w in np.linspace(0, 1, 21):
        pos = score(*positive, weight=w)
        neg = score(negative[0], negative[1], w, negative[2])
        if not pos.shape[1] or not neg.shape[1]:
            raise ValueError("Missing class")
        thresholds = np.arange(1, 1001)/1000
        rows = {}
        for key, cap in (("all", .12), ("high", .05)):
            max_fp = int(cap * neg.shape[1])
            boundary = np.sort(neg, axis=1)[:, -1-max_fp].max()
            valid = thresholds[thresholds > boundary]
            if not len(valid):
                break
            cutoff = float(valid[0])
            tp = (pos >= cutoff).sum(1)
            fp = (neg >= cutoff).sum(1)
            rows[key] = dict(cutoff=cutoff, tp=tp.tolist(), fp=fp.tolist(), cap=cap)
        else:
            trials.append(dict(weight=float(w), **rows))
    if not trials:
        raise ValueError("No feasible thresholds")
    def rank(t):
        return (sum(t["all"]["tp"]), sum(t["high"]["tp"]),
                -sum(t["all"]["fp"]), -sum(t["high"]["fp"]), -t["weight"])
    return max(trials, key=rank), trials


def queues(cnn, lr, rule, starts=None):
    values = score(cnn, lr, rule["weight"], starts)
    low, high = rule["all"]["cutoff"], rule["high"]["cutoff"]
    if not 0 <= low <= high <= 1:
        raise ValueError("Non-nested cutoffs")
    return values >= high, (values >= low) & (values < high)
