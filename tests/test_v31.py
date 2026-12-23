from pathlib import Path
import runpy

import numpy as np
import pytest

from sqliguard.stack31 import fit_augmented, rank, sample_extra


def test_screen_reserves_test():
    screen = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/174_clinc_v31.py"))["screen"]
    data = dict(test=[("room 12", "a")], oos_test=[], val=[], oos_val=[],
                train=[("room 23", "a"), ("old", "a"), ("new", "a")])
    assert screen(data, lambda k: k == "old")["train"] == ["new"]


def test_sample_no_replacement():
    x = np.arange(60).reshape(10, 6)
    a = sample_extra(x, 6)
    np.testing.assert_array_equal(a[:3], x[::-1][:3])
    np.testing.assert_array_equal(a, sample_extra(x, 6))
    assert len(np.unique(a[:, 0])) == 6
    with pytest.raises(ValueError):
        sample_extra(x, 11)


def test_target_before_fp():
    def score(tp, fp):
        return rank(dict(tp=tp, fp=fp, added=64), 113)
    assert score(113, 5) > score(114, 6) > score(112, 0)


def test_augmented_folds():
    x = np.random.default_rng(42).normal(size=(100, 6))
    ids = np.arange(100)
    extra = np.zeros((4, 6))
    with pytest.raises(ValueError, match="Invalid weight"):
        fit_augmented(x, ids % 2, ids, ids % 5, extra, weight=0.)
    with pytest.raises(ValueError, match="Group leakage"):
        fit_augmented(x, ids % 2, ids*0, ids % 5, extra)
    model, trials = fit_augmented(x, ids % 2, ids, ids % 5, extra)
    scores = model.predict_proba(x[::2])[:, 1]
    for row in trials:
        assert row["fp"] <= row["budget"]
        assert sum(scores >= row["threshold"]) <= row["budget"]
