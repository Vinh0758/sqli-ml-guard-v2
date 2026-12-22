"""Development-only selection of a common operating point across seeds."""
import numpy as np

LIMITS = {"kaggle": .01, "rb": .005, "mendeley": .05}
WEIGHTS = (0., .1, .25, .5, .75, 1.)
THRESHOLDS = (.01, .025, .05, .1, .15, .2, .25, .3, .35, .4, .45, .5,
              .55, .6, .65, .7, .75, .8, .85, .9, .95, .975, .99)


def blend(cnn, lr, weight):
    return (1-weight)*cnn + weight*lr


def select(dev, limits=None):
    limits = LIMITS if limits is None else limits
    if not dev or set(dev) != set(limits):
        raise ValueError("Missing development source")
    for y, cnn, lr in dev.values():
        if (set(np.unique(y)) != {0, 1} or cnn.shape != (3, len(y)) or lr.shape != y.shape
                or not np.isfinite(cnn).all() or not np.isfinite(lr).all()):
            raise ValueError("Bad development data")
    trials = []
    for weight in WEIGHTS:
        scores = {k: blend(cnn, lr, weight) for k, (_, cnn, lr) in dev.items()}
        for threshold in THRESHOLDS:
            by_source = {}
            for source, (y, _, _) in dev.items():
                pred = scores[source] >= threshold
                recall = pred[:, y == 1].mean(axis=1)
                fpr = pred[:, y == 0].mean(axis=1)
                if fpr.max() > limits[source]:
                    break
                by_source[source] = dict(n=len(y), recall=recall.tolist(), fpr=fpr.tolist())
            else:
                trials.append(dict(lr_weight=weight, threshold=threshold, sources=by_source,
                    recall=float(np.mean([r["recall"] for r in by_source.values()])),
                    fpr=float(np.mean([r["fpr"] for r in by_source.values()]))))
    if not trials:
        raise ValueError("No candidate respects every source and seed limit")
    def rank(t):
        return (t["recall"], -t["fpr"], -t["lr_weight"], t["threshold"])
    return dict(limits=limits, feasible=len(trials), selected=max(trials, key=rank),
                by_weight=[max([t for t in trials if t["lr_weight"] == w], key=rank, default=None)
                           for w in WEIGHTS])
