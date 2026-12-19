"""Mô hình đối chứng và khoảng tin cậy bootstrap theo nhóm."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

from .normalize import normalize


def baselines():
    for name, clf in [
        ("lr", LogisticRegression(max_iter=2000, random_state=42)),
        ("svm", LinearSVC(dual=True, max_iter=5000, random_state=42)),
    ]:
        yield name, make_pipeline(
            TfidfVectorizer(analyzer="char", ngram_range=(3, 5), preprocessor=normalize),
            clf,
        )


def evaluate(y, pred, keys, repeats=2000):
    _, group = np.unique(keys, return_inverse=True)
    counts = np.zeros((group.max() + 1, 4), dtype=int)
    np.add.at(counts, (group, 2 * np.asarray(y) + np.asarray(pred)), 1)
    rng = np.random.default_rng(42)
    total = counts.sum(axis=0)
    samples = np.array([counts[rng.integers(len(counts), size=len(counts))].sum(axis=0)
                        for _ in range(repeats)])
    tn, fp, fn, tp = np.vstack([total, samples]).T
    result = dict(zip(("tn", "fp", "fn", "tp"), total.tolist()))
    for metric, numerator, denominator in [
        ("precision", tp, tp + fp), ("recall", tp, tp + fn),
        ("f1", 2 * tp, 2 * tp + fp + fn), ("fpr", fp, fp + tn),
        ("accuracy", tp + tn, tp + tn + fp + fn),
    ]:
        values = numerator / np.maximum(denominator, 1)
        result[metric] = {"value": float(values[0]),
                          "ci95": np.quantile(values[1:], [.025, .975]).tolist()}
    return result
