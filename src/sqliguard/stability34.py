"""Select one operating point under repeated grouped development splits."""
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import StratifiedGroupKFold

from .stack28 import cutoff


def partitions(y, groups, original):
    if (y.ndim != 1 or y.shape != groups.shape or y.shape != original.shape
            or set(original) != set(range(5)) or set(y) != {0, 1}):
        raise ValueError("Invalid grouped data")
    splits = [original]
    for seed in (43, 44):
        cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        fold = np.full(len(y), -1)
        for i, (_, val) in enumerate(cv.split(np.zeros(len(y)), y, groups)):
            fold[val] = i
        splits.append(fold)
    for split in splits:
        for i in range(5):
            mask = split == i
            if (np.intersect1d(groups[mask], groups[~mask]).size
                    or set(y[mask]) != {0, 1}):
                raise ValueError("Group leakage or missing class")
    return splits


def operating_point(oof, refit, y, budget=6):
    if oof.ndim != 2 or oof.shape[1:] != y.shape or refit.shape != y.shape or not len(oof):
        raise ValueError("Unaligned scores")
    threshold = max(cutoff(p, y, budget) for p in [*oof, refit])
    pred = oof >= threshold
    return dict(threshold=threshold, tp=pred[:, y == 1].sum(1).tolist(),
                fp=pred[:, y == 0].sum(1).tolist(),
                unstable=int(np.sum(pred.any(0) != pred.all(0))))


def fit(x, y, splits, depth, leaf):
    model = ExtraTreesClassifier(n_estimators=256, random_state=42,
                                 max_depth=depth, min_samples_leaf=leaf)
    oof = np.zeros((len(splits), len(y)))
    for scores, split in zip(oof, splits):
        for i in range(5):
            val = split == i
            model.fit(x[~val], y[~val])
            scores[val] = model.predict_proba(x[val])[:, 1]
    model.fit(x, y)
    return model, operating_point(oof, model.predict_proba(x)[:, 1], y)


def rank(row):
    return min(row["tp"]), -max(row["fp"]), -row["unstable"], sum(row["tp"])
