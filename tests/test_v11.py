import runpy
from pathlib import Path

import numpy as np
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
rescue = runpy.run_path(str(SCRIPTS / "120_rescue_v12.py"))
train = rescue["train"]


def test_seed_order():
    x = np.array([[.1, .3], [.9, .6], [.5, .7]])
    lr = np.array([.2, .4])
    np.testing.assert_allclose(train["inputs"](x, lr), train["inputs"](x[::-1], lr))


def test_tied_negatives():
    result = train["select"](np.array([.4, .8]), np.array([.4]*20), {})
    assert (result["tp"], result["fp"]) == (1, 0)


def test_no_extra_alert_when_budget_exceeded():
    fn = rescue["supplement"]
    pos = np.zeros((3, 1), bool)
    neg = np.zeros((3, 20), bool)
    assert fn(np.array([.3]), np.full(20, .4), pos, neg) is None
    assert fn(np.array([.5]), np.full(20, .4), pos, neg) == .5
    neg[0, :2] = True
    with pytest.raises(ValueError):
        fn(np.array([.5]), np.full(20, .4), pos, neg)


def test_no_false_alarm_estimate_on_positive_only_data():
    result = rescue["ev"]["metrics"](np.ones(2), np.array([1., 0.]), np.zeros(2))
    assert set(result) == {"recall"}
    assert result["recall"]["ci95"] == [.5, .5]


def test_query_conflict():
    collect = runpy.run_path(str(SCRIPTS / "119_modsec_wp.py"))["collect"]
    _, groups = collect([("GET", "/?a=blue&b=red", "normal"),
                         ("GET", "/?b=red&a=blue", "sqli"),
                         ("POST", "/?a=green", "normal")])
    assert list(groups.values()) == [([], "mixed")]
