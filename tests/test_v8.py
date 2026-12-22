from pathlib import Path
import runpy

import numpy as np
import pytest

from sqliguard.selection import blend, select

results = runpy.run_path(str(Path(__file__).parents[1] / "scripts/108_evaluate_v8.py"))["results"]


def test_caps_apply_to_every_seed():
    y = np.array([0, 1])
    cnn = np.array([[0., .4], [0., .4], [.6, .4]])
    lr = np.array([.2, .8])
    config = select({"demo": (y, cnn, lr)}, {"demo": 0.})
    chosen = config["selected"]
    assert chosen["lr_weight"] > 0
    assert chosen["recall"] == 1
    assert max(chosen["sources"]["demo"]["fpr"]) == 0
    assert np.all((blend(cnn, lr, chosen["lr_weight"]) >= chosen["threshold"]) == y)


def test_invalid_and_infeasible_inputs():
    scores = (np.array([0, 1]), np.ones((3, 2)), np.ones(2))
    with pytest.raises(ValueError, match="No candidate"):
        select({"demo": scores}, {"demo": .01})
    with pytest.raises(ValueError, match="Missing"):
        select({"demo": scores})
    with pytest.raises(ValueError, match="Bad development"):
        select({"demo": (np.ones(2), *scores[1:])}, {"demo": .1})


def test_blend_fields_before_request_max_and_omit_single_class_f1():
    rule = dict(selected=dict(lr_weight=.5, threshold=.6), by_weight=[None, None])
    cnn = np.array([[.9, 0., .7]]*3)
    lr = np.array([0., .9, .5])
    row = results((cnn, lr), np.array([0, 1]), rule, starts=np.array([0, 2]))
    assert row["selected"]["mean"]["f1"] == 1
    single = results((cnn, lr), np.ones(3), rule)
    assert "f1" not in single["selected"]["mean"]
    assert single["selected"]["runs"][0]["fpr"] is None
