from pathlib import Path
import runpy

import numpy as np
import pytest

from sqliguard.triage import SOURCES, features, fit, levels, select

scripts = Path(__file__).parents[1] / "scripts"
clean = runpy.run_path(str(scripts / "110_http_dev.py"))["clean"]
evaluate = runpy.run_path(str(scripts / "112_evaluate_v9.py"))["evaluate"]


def test_request_requires_same_field_and_preserves_all_alerts():
    scores = np.array([[.16, .1, .4, .1, .15]])
    adjusted = np.array([[.4, .95, .8, .4, .59]])
    high, review = levels(scores, adjusted, .59, np.array([0, 2, 3, 4]))
    assert high.tolist() == [[False, True, False, True]]
    assert review.tolist() == [[True, False, False, False]]


def test_selection_respects_each_seed():
    y = np.array([0, 1])
    cnn = np.array([[.2, .9], [.2, .9], [.2, .4]])
    lr = np.array([.2, .5])
    data = {k: (y, cnn, lr) for k in SOURCES}
    config = select(data, (cnn[:, :1], lr[:1], np.array([0])), fit(data))
    assert config["selected"]["macro_fpr"] == 0.
    assert config["selected"]["mean_drop"] == 0.
    with pytest.raises(ValueError):
        select(data, (cnn, lr, np.array([1])), fit(data))
    with pytest.raises(ValueError):
        features(cnn, np.array([np.nan, .9]))


def test_normal_queries_exclude_any_prior_field_and_collapse_variants():
    rows = clean(["/?a=one1&b=two", "/?b=two&a=one9", "/?a=other&b=old", None, "/"],
                 lambda k: k == "old")
    assert rows == [["one1", "two"]]


def test_single_class_survey_has_no_brier_and_counts_deferred_cases():
    y = np.ones(3, dtype=int)
    cnn = np.array([[.1, .15, .9]]*3)
    cfg = {"mapping": {"coef": [1., 0.], "intercept": 0.}, "selected": {"cutoff": .59}}
    result = evaluate(y, cnn, np.zeros(3), cfg)
    assert result["mean"] == {"high_tp": 1, "high_fp": 0, "review_tp": 1,
                              "review_fp": 0, "missed": 1}
