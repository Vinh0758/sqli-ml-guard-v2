from unittest.mock import Mock

import numpy as np
import pytest
import torch

from sqliguard import cascade


def make(scores):
    lr = Mock()
    lr.predict_proba.return_value = np.array([[1-p, p] for p in scores])
    return cascade.Cascade(lr, None, {"x": 2}, .2, .8)


def test_routes_boundaries_in_order(monkeypatch):
    predictor = Mock(return_value=(torch.tensor([.5, .1]), torch.tensor([0, 1])))
    monkeypatch.setattr(cascade, "predict", predictor)
    out = make([.2, .99, .8, .01]).classify(["x", "a", "xx", "b"])
    assert [r.label for r in out] == [1, 1, 0, 0]
    assert [r.source for r in out] == ["cnn", "lr", "cnn", "lr"]
    assert [r.attack_type for r in out] == [cascade.ATTACKS[0], None, None, None]
    assert [x.tolist() for x in predictor.call_args.args[1]] == [[2], [2, 2]]


def test_skip_unneeded_models(monkeypatch):
    predictor = Mock()
    monkeypatch.setattr(cascade, "predict", predictor)
    model = make([.01, .99])
    assert model.classify([]) == []
    model.lr.predict_proba.assert_not_called()
    assert [r.label for r in model.classify(["a", "b"])] == [0, 1]
    predictor.assert_not_called()


@pytest.mark.parametrize("bounds", [(-1, .9), (.3, .4), (.6, .9), (.1, 1.1)])
def test_invalid_bounds(bounds):
    with pytest.raises(ValueError):
        cascade.Cascade(None, None, None, *bounds)
