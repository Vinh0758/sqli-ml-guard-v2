from unittest.mock import Mock

import pytest
import torch

from sqliguard.baseline import baselines
from sqliguard.cascade import Result
from sqliguard.explain import explain
from sqliguard.normalize import normalize


@pytest.mark.parametrize("text", ["abababab", "Ab%61ba", "", "ab", "unknown"])
def test_sum_matches_logit(text):
    _, lr = next(baselines())
    lr.fit(["ababab", "abaaba", "cccbbb", "cccccc"], [1, 1, 0, 0])
    model = Mock(lr=lr)
    model.classify.return_value = [Result(1, "lr", .8)]
    report = explain(model, text)
    assert report.intercept + sum(s.value for s in report.spans) == pytest.approx(
        lr.decision_function([text])[0])
    assert len(report.spans) == len(normalize(text))


def test_occlusion_uses_unknown_and_keeps_original_route(monkeypatch):
    model = Mock(vocab={"a": 2})
    model.classify.return_value = [Result(1, "cnn", .75)]
    fn = Mock(return_value=(torch.tensor([.25, .875]), None))
    monkeypatch.setattr("sqliguard.explain.predict", fn)
    report = explain(model, "aaaaaa")
    model.classify.assert_called_once_with(["aaaaaa"])
    assert [x.tolist() for x in fn.call_args.args[1]] == [[1]*5+[2], [2]*5+[1]]
    assert [(s.start, s.end, s.value) for s in report.spans] == [(0,5,.5), (5,6,-.125)]


def test_limit_before_model_call():
    model = Mock()
    with pytest.raises(ValueError):
        explain(model, "a"*1001)
    model.classify.assert_not_called()
