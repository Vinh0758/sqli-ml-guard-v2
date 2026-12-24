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


def fit(x, y, groups, splits, power, *, normal=None, normal_weight=1.):
    model = ExtraTreesClassifier(n_estimators=256, random_state=42, max_depth=6, min_samples_leaf=5)
    if normal is not None and (normal.ndim != 2 or normal.shape[1] != x.shape[1]
                               or not len(normal) or not np.isfinite(normal).all()
                               or not 0 < normal_weight <= 1):
        raise ValueError("Invalid supplemental data")

    def learn(mask):
        features, labels = x[mask], y[mask]
        w = weights(groups[mask], labels, power)
        if normal is not None:
            features = np.vstack([features, normal])
            labels = np.r_[labels, np.zeros(len(normal), dtype=int)]
            w = np.r_[w, np.full(len(normal), normal_weight)]
        model.fit(features, labels, sample_weight=w)

    oof = np.zeros((len(splits), len(y)))
    for scores, split in zip(oof, splits):
        for i in range(5):
            val = split == i
            if np.intersect1d(groups[val], groups[~val]).size:
                raise ValueError("Group leakage")
            learn(~val)
            scores[val] = model.predict_proba(x[val])[:, 1]
    learn(np.ones(len(y), dtype=bool))
    return model, operating_point(oof, model.predict_proba(x)[:, 1], y)
