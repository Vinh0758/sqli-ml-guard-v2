from pathlib import Path
import runpy

import numpy as np
import pytest

from sqliguard.stability34 import operating_point, partitions, rank


def test_group_separation_and_leakage():
    ids = np.repeat(np.arange(100), 2)
    y = ids % 2
    splits = partitions(y, ids, ids % 5)
    assert len(splits) == 3
    for split in splits:
        np.testing.assert_array_equal(split[::2], split[1::2])
    with pytest.raises(ValueError, match="leakage"):
        partitions(y, ids, np.arange(len(ids)) % 5)


def test_budget_in_all_splits_and_refit():
    y = np.array([0, 0, 0, 1, 1])
    oof = np.array([[.1, .2, .3, .6, .9], [.5, .5, .1, .4, .8]])
    refit = np.array([.2, .4, .7, .8, .9])
    result = operating_point(oof, refit, y, budget=1)
    assert result["threshold"] > .5
    assert result["unstable"] == 1
    assert result["tp"] == [2, 1]
    assert max(result["fp"]) <= 1
    assert sum(refit[y == 0] >= result["threshold"]) <= 1


def test_worst_split_first():
    def score(tp):
        return rank(dict(tp=tp, fp=[6]*3, unstable=0))
    assert score([9, 9, 9]) > score([8, 11, 11])


def test_paired_groups():
    paired = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/182_evaluate_v34.py"))["paired"]
    old = np.array([True, False, False])
    result = paired(old, ~old, np.zeros(3))
    assert result["added"] == 2 and result["removed"] == 1
    np.testing.assert_allclose(result["ci95_pp"], [100/3]*2)
    assert paired(old[:0], old[:0], old[:0]) is None
