import numpy as np
import pytest

from sqliguard.reliability40 import bootstrap, intervals, rates


def test_paired_resampling_keeps_group_members_together():
    y = [1, 0, 1, 0]
    p = [[1, 1], [0, 0], [0, 1], [1, 0]]
    counts, draws = bootstrap(y, p, [1, 1, 2, 2], np.random.default_rng(42), 131)
    assert counts.tolist() == [[1, 1, 1, 1], [2, 0, 0, 2]]
    assert set(draws[:, 0, 1]) == {0, .5, 1}
    np.testing.assert_array_equal(draws[:, 0, 1], 1-draws[:, 0, 3])
    report = intervals(rates(counts), draws)
    assert report["v31b_minus_v31"]["recall"]["estimate"] == .5
    assert report["v31b_minus_v31"]["fpr"]["estimate"] == -.5


def test_identical_models_zero_paired_difference():
    counts, draws = bootstrap([0, 1, 0, 1], [[0, 0], [1, 1], [0, 0], [0, 0]],
                              [1, 2, 3, 4], np.random.default_rng(42), 200)
    delta = intervals(rates(counts), draws)["v31b_minus_v31"]
    assert delta["f1"]["ci95"] == [0., 0.]
    assert 0 < delta["f1"]["valid"] < 200


def test_positive_only_and_malformed_inputs():
    counts, draws = bootstrap([1, 1], [[0, 1], [1, 1]], [1, 2], np.random.default_rng(42), 100)
    row = intervals(rates(counts), draws)["v31"]
    assert row["precision"] is row["f1"] is row["fpr"] is None
    assert row["recall"]["estimate"] == .5
    with pytest.raises(ValueError):
        bootstrap([1], [[1, 2]], [1], np.random.default_rng(42))
