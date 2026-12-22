"""Grouped uncertainty for aggregate binary metrics, with paired comparisons."""
import numpy as np


def ratio(a, b):
    return np.divide(a, b, out=np.full(a.shape, np.nan), where=b != 0)


def interval(values):
    valid = values[1:][np.isfinite(values[1:])]
    return {"value": float(values[0]) if np.isfinite(values[0]) else None,
            "ci95": np.quantile(valid, [.025, .975]).tolist() if len(valid) else None,
            "valid_repeats": len(valid)}


def grouped(y, predictions, keys, repeats=2000):
    """Resample group IDs jointly for all models. Exclude undefined ratios."""
    _, idx = np.unique(keys, return_inverse=True)
    if not len(idx) or not predictions:
        raise ValueError("Empty data")
    y = np.asarray(y)
    if y.shape != idx.shape or not np.isin(y, [0, 1]).all():
        raise ValueError("Invalid targets")
    counts = np.zeros((idx.max()+1, len(predictions), 4), dtype=np.int64)
    for j, pred in enumerate(predictions.values()):
        p = np.asarray(pred)
        if p.shape != y.shape or not np.isin(p, [0, 1]).all():
            raise ValueError("Invalid predictions")
        np.add.at(counts[:, j, :], (idx, 2*y.astype(int)+p.astype(int)), 1)
    # Groups with identical confusion counts are exchangeable in the bootstrap.
    patterns, frequencies = np.unique(counts.reshape(len(counts), -1), axis=0,
                                      return_counts=True)
    rng = np.random.default_rng(42)
    samples = rng.multinomial(len(counts), frequencies/len(counts), size=repeats)
    draws = np.vstack([frequencies, samples]) @ patterns
    out, f1 = {}, {}
    for j, name in enumerate(predictions):
        tn, fp, fn, tp = draws[:, 4*j:4*j+4].T
        f1[name] = ratio(2*tp, 2*tp+fp+fn)
        out[name] = dict(tn=int(tn[0]), fp=int(fp[0]), fn=int(fn[0]), tp=int(tp[0]),
                         precision=interval(ratio(tp, tp+fp)),
                         recall=interval(ratio(tp, tp+fn)),
                         fpr=interval(ratio(fp, tn+fp)), f1=interval(f1[name]),
                         accuracy=interval(ratio(tp+tn, tn+fp+fn+tp)))
    if "svm" in f1 and "cascade" in f1:
        out["cascade_minus_svm_f1"] = interval(f1["cascade"]-f1["svm"])
    pairs = {k: interval(f1["new_"+k]-f1[k]) for k in f1 if "new_"+k in f1}
    if pairs:
        out["paired_changes"] = pairs
    return out
