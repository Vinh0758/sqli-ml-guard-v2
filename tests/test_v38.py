import numpy as np
import pytest
from sklearn.ensemble import ExtraTreesClassifier
from sqliguard.forest38 import PackedForest


def test_exact_scores_and_split_boundaries():
    x = np.random.default_rng(42).normal(size=(120, 6))
    y = np.arange(len(x)) % 2
    model = ExtraTreesClassifier(n_estimators=19, min_samples_leaf=3, random_state=42)
    model.fit(x, y, sample_weight=np.linspace(.1, 1., len(x)))
    packed = PackedForest(model)
    probes = list(x)
    for est in model.estimators_:
        i = est.tree_.feature[0]
        threshold = np.float32(est.tree_.threshold[0])
        for offset in (-np.inf, threshold, np.inf):
            row = np.zeros(6)
            row[i] = np.nextafter(threshold, np.float32(offset))
            probes.append(row)
    np.testing.assert_array_equal([packed.score(row) for row in probes],
                                  model.predict_proba(np.array(probes))[:, 1])


def test_root_leaves_and_invalid_inputs():
    model = ExtraTreesClassifier(n_estimators=3, random_state=42).fit([[0], [0]], [0, 1])
    packed = PackedForest(model)
    assert packed.score([0]) == .5
    for row in ([0, 1], [np.inf], [np.nan], [[0]], [1e100]):
        with pytest.raises(ValueError):
            packed.score(row)
    with pytest.raises(ValueError):
        PackedForest(ExtraTreesClassifier())
    with pytest.raises(ValueError):
        PackedForest(model.fit([[0], [1]], [1, 2]))
