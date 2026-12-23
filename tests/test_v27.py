import numpy as np
import pytest

from sqliguard.lazy_review import route
from sqliguard.disagreement import conflict, probability


@pytest.mark.parametrize("weight", [0., 2.])
def test_matches_full_review(weight):
    model = dict(weights=[0., 1., 1., 1., weight], intercept=3.)
    x = np.random.default_rng(42).normal(size=(500, 5))
    expected = np.where(x[:, 0] >= 0, 1, np.where(
        conflict(x) & (probability(x, model) >= .9), 2, 0))
    for lazy in (True, False):
        np.testing.assert_array_equal(
            [route(row.__getitem__, model, .9, lazy=lazy) for row in x], expected)


@pytest.mark.parametrize("values,bias,result", [
    ([0], 0, 1), ([-1]*4, 0, 0), ([-1, 0, -1, -1], 3, 2),
    ([-1]*4+[0], 3, 2), ([-1]*5, 3, 0)])
def test_required_scores(values, bias, result):
    calls = []

    def read(i):
        calls.append(i)
        return values[i]

    assert route(read, dict(weights=[0.]*5, intercept=bias), .9) == result
    assert calls == list(range(len(values)))


def test_invalid_margin():
    with pytest.raises(ValueError):
        route(lambda i: np.nan, dict(weights=[0.]*5, intercept=0.), .9)
