"""Report undefined metrics explicitly for single-class surveys."""
import numpy as np


def metrics(y, pred):
    y, pred = np.asarray(y), np.asarray(pred)
    if (y.ndim != 1 or not len(y) or y.shape != pred.shape or
            not np.isin(y, [0, 1]).all() or not np.isin(pred, [0, 1]).all()):
        raise ValueError("Expected aligned binary labels")
    tp = int(np.sum((y == 1) & (pred == 1)))
    fp = int(np.sum((y == 0) & (pred == 1)))
    fn, tn = int(sum(y == 1))-tp, int(sum(y == 0))-fp
    both = bool((tp+fn) and (tn+fp))
    return dict(tp=tp, fp=fp, fn=fn, tn=tn,
                recall=tp/(tp+fn) if tp+fn else None,
                fpr=fp/(fp+tn) if fp+tn else None,
                precision=tp/(tp+fp) if both and tp+fp else None,
                f1=2*tp/(2*tp+fp+fn) if both else None)


def macro(rows):
    paired = [r for r in rows if r["recall"] is not None and r["fpr"] is not None]
    if not paired:
        raise ValueError("No two-class surveys")
    return {k: float(np.mean([r[k] for r in paired])) if all(r[k] is not None for r in paired)
            else None for k in ("precision", "recall", "f1", "fpr")}
