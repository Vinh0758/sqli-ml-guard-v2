"""Class-preserving group reweighting and label consistency checks."""
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from .stability34 import operating_point


def inventory(groups, y):
    if groups.shape != y.shape or y.ndim != 1 or not len(y) or not np.isin(y, [0, 1]).all():
        raise ValueError("Invalid label data")
    _, ids, size = np.unique(groups, return_inverse=True, return_counts=True)
    positive = np.bincount(ids, weights=y)
    mixed = (positive > 0) & (positive < size)
    return dict(rows=len(y), groups=len(size), largest=int(size.max()),
                repeated_rows=int((size-1).sum()), mixed_groups=int(mixed.sum()),
                mixed_rows=int(size[mixed].sum()))


def weights(groups, y, power):
    if not 0 <= power <= 1 or groups.shape != y.shape or set(y) != {0, 1}:
        raise ValueError("Invalid group weighting")
    result = np.ones(len(y))
    for label in (0, 1):
        mask = y == label
        _, ids, size = np.unique(groups[mask], return_inverse=True, return_counts=True)
        w = size[ids].astype(float)**(-power)
        result[mask] = w/w.mean()
    return result


def fit(x, y, groups, splits, power):
    model = ExtraTreesClassifier(n_estimators=256, random_state=42, max_depth=6, min_samples_leaf=5)
    oof = np.zeros((len(splits), len(y)))
    for scores, split in zip(oof, splits):
        for i in range(5):
            val = split == i
            if np.intersect1d(groups[val], groups[~val]).size:
                raise ValueError("Group leakage")
            w = weights(groups[~val], y[~val], power)
            model.fit(x[~val], y[~val], sample_weight=w)
            scores[val] = model.predict_proba(x[val])[:, 1]
    model.fit(x, y, sample_weight=weights(groups, y, power))
    return model, operating_point(oof, model.predict_proba(x)[:, 1], y)
