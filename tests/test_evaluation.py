import numpy as np
import pytest
from sqliguard.evaluation import grouped


def test_group_resampling_and_paired_difference():
    result = grouped([1, 0, 1], {"svm": [1, 1, 0], "cascade": [1, 1, 0]}, ["a"]*3)
    assert result["svm"]["f1"]["ci95"] == [.5, .5]
    assert result["svm"]["accuracy"]["value"] == pytest.approx(1/3)
    assert result["cascade_minus_svm_f1"]["ci95"] == [0, 0]


def test_no_invented_score_for_missing_class():
    result = grouped([0, 0], {"lr": [0, 0]}, ["a", "b"])
    assert result["lr"]["recall"] == dict(value=None, ci95=None, valid_repeats=0)
    assert result["lr"]["fpr"]["value"] == 0


def test_metrics_match_direct_calculation():
    data = grouped([1, 1, 0, 0], {"lr": np.array([1, 0, 0, 0])}, ["a","a","b","c"])
    assert data["lr"]["f1"]["value"] == pytest.approx(2/3)
    assert data["lr"]["precision"]["value"] == 1
    assert data["lr"]["recall"]["value"] == .5
    assert data["lr"]["fpr"]["value"] == 0


def test_invalid_input():
    with pytest.raises(ValueError):
        grouped([1], {"cnn": [2]}, ["a"])
