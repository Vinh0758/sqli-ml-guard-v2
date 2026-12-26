"""Dev-only selection of a V30 stack augmented with proxy negatives."""
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier

from .stack28 import cutoff


def sample_extra(x, n):
    if n < 2 or n > len(x) or not np.isfinite(x).all():
        raise ValueError("Invalid sample")
    order = np.argsort(-x[:, -1], kind="stable")
    hard = n // 2
    random = np.random.default_rng(42).choice(order[hard:], n-hard, replace=False)
    return x[np.r_[order[:hard], random]]


def fit_augmented(x, y, groups, split, extra, weight=1., *, estimator=None):
    if not 0 < weight <= 1:
        raise ValueError("Invalid weight")
    if set(split) != set(range(5)) or set(y) != {0, 1} or x.shape[1] != extra.shape[1]:
        raise ValueError("Invalid training data")
    model = estimator
    if model is None:
        model = ExtraTreesClassifier(n_estimators=256, min_samples_leaf=5, random_state=42)

    def fit(mask):
        weights = np.r_[np.ones(mask.sum()), np.full(len(extra), weight)]
        model.fit(np.vstack([x[mask], extra]), np.r_[y[mask], np.zeros(len(extra), dtype=int)],
                  sample_weight=weights)

    oof = np.zeros(len(y))
    for k in range(5):
        val = split == k
        if np.intersect1d(groups[val], groups[~val]).size:
            raise ValueError("Group leakage")
        fit(~val)
        oof[val] = model.predict_proba(x[val])[:, 1]
    fit(np.ones(len(y), dtype=bool))
    refit = model.predict_proba(x)[:, 1]
    trials = []
    for budget in range(7):
        threshold = max(cutoff(p, y, budget) for p in (oof, refit))
        trials.append(dict(threshold=threshold, budget=budget,
                           tp=int(sum(oof[y == 1] >= threshold)),
                           fp=int(sum(oof[y == 0] >= threshold))))
    return model, trials


def rank(row, target):
    return min(row["tp"], target), -row["fp"], row["tp"], -row["added"]
