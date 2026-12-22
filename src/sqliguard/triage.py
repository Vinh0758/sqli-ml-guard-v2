"""Research-only V9 triage. Preserve all V8 alerts in the combined queue."""
import numpy as np
from scipy.special import expit, logit
from sklearn.linear_model import LogisticRegression

BASE = .15
MAX_DROP = .02
SOURCES = ("kaggle", "rb", "mendeley")


def features(cnn, lr):
    if cnn.shape != (3, len(lr)) or not len(lr):
        raise ValueError("Expected three aligned seeds")
    x = np.stack([cnn, np.broadcast_to(lr, cnn.shape)], axis=-1)
    if not np.isfinite(x).all() or x.min() < 0 or x.max() > 1:
        raise ValueError("Invalid scores")
    return logit(np.clip(x, 1e-6, 1-1e-6))


def fit(dev):
    if set(dev) != set(SOURCES):
        raise ValueError("Missing development source")
    xs, ys, weights = [], [], []
    for name in SOURCES:
        y, cnn, lr = dev[name]
        if set(np.unique(y)) != {0, 1} or len(y) != len(lr):
            raise ValueError("Need aligned binary labels")
        xs.append(features(cnn, lr).reshape(-1, 2))
        ys.append(np.tile(y, 3))
        # Each source has the same total weight, independently of its size.
        weights.append(np.full(3*len(y), 1000/(3*len(y))))
    model = LogisticRegression(max_iter=500, random_state=42)
    model.fit(np.vstack(xs), np.concatenate(ys), sample_weight=np.concatenate(weights))
    return dict(coef=model.coef_[0].tolist(), intercept=float(model.intercept_[0]))


def probability(x, model):
    return expit(x @ np.asarray(model["coef"]) + model["intercept"])


def levels(cnn, adjusted, cutoff, starts=None):
    # Require both conditions on the SAME field before aggregating a request.
    any_alert = cnn >= BASE
    high = any_alert & (adjusted >= cutoff)
    if starts is not None:
        any_alert = np.logical_or.reduceat(any_alert, starts, axis=1)
        high = np.logical_or.reduceat(high, starts, axis=1)
    return high, any_alert & ~high


def select(dev, http, model):
    if set(dev) != set(SOURCES):
        raise ValueError("Incomplete selection set")
    data = {}
    for name, (y, cnn, lr) in dev.items():
        if set(np.unique(y)) != {0, 1} or len(y) != len(lr):
            raise ValueError("Invalid selection labels")
        data[name] = (y, cnn, probability(features(cnn, lr), model), None)
    cnn, lr, starts = http
    if not len(starts) or starts[0] != 0 or starts[-1] >= len(lr) or np.any(np.diff(starts) <= 0):
        raise ValueError("Invalid request boundaries")
    data["http"] = (np.zeros(len(starts), dtype=int), cnn, probability(features(cnn, lr), model), starts)
    trials = []
    for cutoff in np.linspace(0, 1, 101):
        stats = {}
        for name, (y, scores, adjusted, boundaries) in data.items():
            high, review = levels(scores, adjusted, cutoff, boundaries)
            drop = review[:, y == 1].mean(1) if y.any() else np.zeros(3)
            if drop.max() > MAX_DROP:
                break
            stats[name] = dict(fpr=high[:, y == 0].mean(1).tolist(),
                               recall_drop=drop.tolist() if y.any() else None)
        else:
            trials.append(dict(cutoff=float(cutoff), sources=stats,
                               macro_fpr=float(np.mean([s["fpr"] for s in stats.values()])),
                               mean_drop=float(np.mean([stats[k]["recall_drop"] for k in SOURCES]))))
    selected = min(trials, key=lambda t: (t["macro_fpr"], t["mean_drop"], t["cutoff"]))
    return dict(selected=selected, baseline=trials[0], feasible=len(trials),
                max_drop=MAX_DROP, base=BASE)
