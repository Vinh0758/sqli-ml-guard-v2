import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sqliguard.stack31 import fit_augmented
from sqliguard.reliability40 import intervals


def test_fixed_forest_budget():
    x = np.random.default_rng(42).normal(size=(60, 6))
    model = RandomForestClassifier(n_estimators=5, random_state=42)
    result, trials = fit_augmented(x, np.arange(60) % 2, np.arange(60),
                                   np.arange(60) % 5, x[:0], estimator=model)
    assert result is model
    assert trials[2]["budget"] == 2
    assert trials[2]["fp"] <= 2


def test_paired_names_and_direction():
    point = np.array([[0.] * 4, [1.] * 4])
    draws = point[None]
    assert intervals(point, draws)["v31b"] == intervals(point, draws, "v42")["v42"]
    assert intervals(point, draws, "v42")["v42_minus_v31"]["f1"]["estimate"] == 1
