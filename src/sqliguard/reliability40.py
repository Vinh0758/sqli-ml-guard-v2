"""Paired cluster bootstrap for two binary classifiers on the same requests."""
import numpy as np

NAMES = ("precision", "recall", "f1", "fpr")


def rates(counts):
    tp, fp, fn, tn = np.moveaxis(counts, -1, 0)
    numer = np.stack((tp, tp, 2*tp, fp), axis=-1)
    denom = np.stack((tp+fp, tp+fn, 2*tp+fp+fn, fp+tn), axis=-1)
    result = np.full(numer.shape, np.nan)
    np.divide(numer, denom, out=result, where=denom > 0)
    both = (tp+fn > 0) & (tn+fp > 0)
    for j in (0, 2):
        result[..., j] = np.where(both, result[..., j], np.nan)
    return result


def bootstrap(y, predictions, groups, rng, repeats=5000):
    y, p, groups = map(np.asarray, (y, predictions, groups))
    if (y.ndim != 1 or not len(y) or groups.shape != y.shape or p.shape != (len(y), 2)
            or not np.isin(y, [0, 1]).all() or not np.isin(p, [0, 1]).all() or repeats < 1):
        raise ValueError("Invalid paired survey")
    _, ids = np.unique(groups, return_inverse=True)
    labels = y[:, None].astype(bool)
    p = p.astype(bool)
    rows = np.stack((labels & p, ~labels & p, labels & ~p, ~labels & ~p), axis=-1)
    n = int(ids.max()+1)
    blocks = np.zeros((n, 2, 4), dtype=np.int64)
    np.add.at(blocks, ids, rows)
    draws = np.empty((repeats, 2, 4))
    for start in range(0, repeats, 64):
        idx = rng.integers(n, size=(min(64, repeats-start), n))
        draws[start:start+len(idx)] = rates(blocks[idx].sum(axis=1))
    for j in (0, 2):
        if not (labels.any() and (~labels).any()):
            draws[:, :, j] = np.nan
    return blocks.sum(axis=0), draws


def intervals(point, draws, candidate="v31b"):
    result = {}
    for name, values, samples in (("v31", point[0], draws[:, 0]),
                                  (candidate, point[1], draws[:, 1]),
                                  (candidate+"_minus_v31", point[1]-point[0], draws[:, 1]-draws[:, 0])):
        result[name] = {}
        for i, metric in enumerate(NAMES):
            valid = samples[np.isfinite(samples[:, i]), i]
            if not np.isfinite(values[i]) or not len(valid):
                result[name][metric] = None
            else:
                result[name][metric] = dict(estimate=float(values[i]), valid=len(valid),
                                             ci95=np.percentile(valid, [2.5, 97.5]).tolist())
    return result
