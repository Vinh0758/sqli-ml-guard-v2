from pathlib import Path
import runpy

import numpy as np

evaluation = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/170_evaluate_v29.py"))


def test_score_each_request_once():
    class Model:
        def decision_function(self, fields):
            return np.array([float(t) for t in fields])

    rows = [(["-3", "-1"], 0), (["1"], 1), (["2", "0"], 1)]
    np.testing.assert_array_equal(evaluation["v29"]["scores"](Model(), rows), [-1, 1, 2])


def test_transitions_exclude_negative_rows():
    y = np.array([1, 1, 0, 0])
    old = np.array([True, False, False, True])
    out = evaluation["summary"](y, dict(v27=old, v28=old, v29=~old))
    assert out["new_vs_27"] == out["lost_vs_27"] == 1
    assert out["v29"] == dict(tp=1, fp=1)
