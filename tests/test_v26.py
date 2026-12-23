import numpy as np
import pytest

from sqliguard.disagreement import calibration, choose_cutoff, conflict, decide, fit, probability


def test_disagreement_only_and_negative_ties():
    x = np.array([[1, 1], [-1, -1], [1, -1], [-1, 1], [-1, 1]])
    y = np.array([1, 0, 0, 1, 1])
    p = np.array([.01, .99, .6, .6, .8])
    assert conflict(x).tolist() == [False, False, True, True, True]
    t = choose_cutoff(x, y, p, 0)
    assert t == .8
    assert decide(x, p, t).tolist() == [True, False, False, False, True]
    with pytest.raises(ValueError):
        choose_cutoff(x, 1-y, p, 0)


def test_monotonic_calibrator_handles_constant_columns():
    x = np.array([[-1., 1], [2., 1], [1., 1], [-2., 1]])
    y = np.array([0, 1, 1, 0])
    model = fit(x, y, .1)
    assert min(model["weights"]) >= 0
    assert (probability(x, model) >= .5).tolist() == y.tolist()
    with pytest.raises(ValueError):
        fit(x, y*0, .1)


def test_calibration_endpoints_and_bin_error():
    y = np.array([0, 1])
    assert calibration(y, y)["ece"] == 0
    assert calibration(y, 1-y)["brier"] == 1
    assert calibration(y, np.full(2, .5))["ece"] == 0
    with pytest.raises(ValueError):
        calibration(y, np.array([np.nan, 0.]))


def test_supplement_never_duplicates_primary_or_unanimous_negatives():
    from pathlib import Path
    import runpy
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    queue = runpy.run_path(str(scripts / "163_review_v26.py"))
    x = np.array([[1., -1], [-1, -1], [-1, 1], [-1, 1]])
    p = np.array([.99, .99, .90, .95])
    y = np.array([0, 0, 0, 1])
    cutoff = queue["threshold"](x, y, [p])
    assert .90 < cutoff < .95
    assert queue["review"](x, p, cutoff).tolist() == [False, False, False, True]


def test_report_counts_reconcile():
    from pathlib import Path
    import json
    reports = Path(__file__).resolve().parents[1] / "reports"
    result = json.loads((reports / "v26_http.json").read_text())
    queue = json.loads((reports / "v26_review.json").read_text())["sources"]
    for name, row in result.items():
        for metric, tp, fp in (("recall", "extra_tp", "lost_tp"), ("fpr", "extra_fp", "removed_fp")):
            if metric not in row["v13"]:
                continue
            before = row["v13"][metric]["count"]
            assert row["v26"][metric]["count"] == before + row["changes"][tp] - row["changes"][fp]
            assert queue[name]["combined"][metric]["count"] == before + queue[name][tp]
