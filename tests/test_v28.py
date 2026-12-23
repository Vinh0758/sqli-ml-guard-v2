import numpy as np
import pytest

from sqliguard.stack28 import cutoff, train


def test_tied_negatives_stay_within_budget():
    p = np.array([.3, .5, .5, .8])
    y = np.array([0, 0, 0, 1])
    assert (p >= cutoff(p, y, 1)).tolist() == [False, False, False, True]
    with pytest.raises(ValueError):
        cutoff(p, y, 3)


def test_group_leakage():
    with pytest.raises(ValueError, match="Group leakage"):
        train(np.ones((10, 5)), np.arange(10) % 2, np.zeros(10), np.arange(10) % 5)


def test_budget_on_both_predictions():
    x = np.random.default_rng(42).normal(size=(100, 5))
    ids = np.arange(100)
    y = ids % 2
    model, threshold, oof = train(x, y, ids, ids % 5)
    for p in (oof, model.predict_proba(x)[:, 1]):
        assert (p[y == 0] >= threshold).sum() <= 6
