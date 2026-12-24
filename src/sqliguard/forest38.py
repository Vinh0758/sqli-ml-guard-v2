"""Fast single-request scoring for fitted binary ExtraTrees classifiers."""
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier


class PackedForest:
    """Traverse the trees in parallel, then add leaf probabilities in estimator order."""

    def __init__(self, model):
        if (not isinstance(model, ExtraTreesClassifier) or getattr(model, "n_outputs_", 0) != 1
                or not np.array_equal(model.classes_, [0, 1])):
            raise ValueError("Expected a fitted binary ExtraTrees classifier with labels 0, 1")
        self.width = model.n_features_in_
        trees = [est.tree_ for est in model.estimators_]
        self.depth = max(t.max_depth for t in trees)
        self.roots = np.cumsum([0]+[t.node_count for t in trees[:-1]], dtype=np.intp)
        self.feature = np.maximum(0, np.concatenate([t.feature for t in trees]))
        self.threshold = np.concatenate([t.threshold for t in trees])
        self.left, self.right = [
            np.concatenate([np.where(child < 0, np.arange(t.node_count), child) + root
                            for root, t in zip(self.roots, trees)
                            for child in [getattr(t, attr)]])
            for attr in ("children_left", "children_right")]
        values = np.concatenate([t.value[:, 0, :] for t in trees])
        if not np.allclose(values.sum(axis=1), 1):
            raise ValueError("Expected normalized class probabilities")
        self.positive = values[:, 1].copy()

    def score(self, margins):
        with np.errstate(over="ignore"):
            x = np.asarray(margins, dtype=np.float32)
        if x.shape != (self.width,) or not np.isfinite(x).all():
            raise ValueError("Expected one finite feature vector")
        nodes = self.roots
        for _ in range(self.depth):
            left = x[self.feature[nodes]] <= self.threshold[nodes]
            nodes = np.where(left, self.left[nodes], self.right[nodes])
        return float(np.cumsum(self.positive[nodes])[-1] / len(nodes))
