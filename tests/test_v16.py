from pathlib import Path
import runpy

import numpy as np
import pytest

v = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/130_train_v16.py"))


def test_gate_only_lowers_confident_negatives():
    m = np.zeros(4)
    c = np.array([-1., -.98, -.5, 1.])
    _, delta = v["adjust"]([(m, c)], True)[0]
    np.testing.assert_allclose(delta, [-1., 0., 0., 0.])


def test_relaxation_only_affects_mendeley():
    p = (np.arange(100, dtype=float), np.zeros(100))
    q = (np.arange(100, dtype=float)+3, np.zeros(100))
    assert v["threshold"]([q, q, p, q], 1.) == 0
    assert v["threshold"]([q, q, p, q], 1., True) == 1
    assert v["threshold"]([q, q, q, p], 1., True) == 0
    with pytest.raises(ValueError):
        v["threshold"]([(np.array([-1]), np.array([1]))], 1.)
