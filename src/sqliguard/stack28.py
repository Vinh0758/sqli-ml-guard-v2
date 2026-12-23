"""Fit a nonlinear classifier on five fixed margins using grouped folds."""
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier


def cutoff(scores, labels, budget):
    neg = np.sort(scores[labels == 0])
    if not 0 <= budget < len(neg) or not np.isfinite(scores).all():
        raise ValueError("Invalid budget or scores")
    return float(np.nextafter(neg[-budget-1], np.inf))


def train(x, y, groups, split, budget=6):
    if set(split) != set(range(5)) or set(y) != {0, 1}:
        raise ValueError("Unexpected folds or labels")
    model = ExtraTreesClassifier(n_estimators=256, min_samples_leaf=5, random_state=42)
    oof = np.zeros(len(y))
    for k in range(5):
        val = split == k
        if np.intersect1d(groups[val], groups[~val]).size:
            raise ValueError("Group leakage")
        model.fit(x[~val], y[~val])
        oof[val] = model.predict_proba(x[val])[:, 1]
    model.fit(x, y)
    threshold = max(cutoff(p, y, budget) for p in (oof, model.predict_proba(x)[:, 1]))
    return model, threshold, oof
