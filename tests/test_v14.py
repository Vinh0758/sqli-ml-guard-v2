from pathlib import Path
import runpy

import numpy as np
import pytest

train = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/126_train_v14.py"))


class Fixed:
    def predict_proba(self, x):
        return np.column_stack([1-x[:, 1], x[:, 1]])


def test_request_priority_only_uses_alerting_fields():
    x = np.array([[-1, .9], [0, .4], [-.2, .8], [.01, .1], [.3, .7]])
    scores = train["priority"](x, Fixed(), np.array([0, 2, 3]))
    np.testing.assert_allclose(scores, [.4, -1, .7])
    high = scores >= .7
    review = (scores >= 0) & ~high
    assert (high | review).tolist() == [True, False, True]
    assert not (high & review).any()


def test_cutoff_preserves_detected_positive_controls():
    controls = [np.array([-1., .8, .2]), np.array([.3])]
    t = train["cutoff"](controls)
    assert t == .2
    for scores in controls:
        np.testing.assert_array_equal(scores >= t, scores >= 0)
    with pytest.raises(ValueError):
        train["cutoff"]([np.array([-1.])])


def test_relaxed_budget_rounds_up_and_keeps_one():
    scores = np.linspace(.01, .99, 101)
    assert train["cutoff"]([scores], relaxed=True) == scores[2]
    assert train["cutoff"]([np.array([.3])], relaxed=True) == .3
