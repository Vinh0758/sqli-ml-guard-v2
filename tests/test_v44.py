import runpy
import sys
from pathlib import Path

import numpy as np
import pandas as pd

scripts = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(scripts))
try:
    study = runpy.run_path(str(scripts / "202_validate_v44.py"))
finally:
    sys.path.pop(0)


def test_exclude_seen_empty_conflicting_and_duplicate_keys():
    frame = pd.DataFrame({"Sentence": ["Seen", " ", "X1", "x2", "ok", "OK"],
                          "Label": [0, 0, 0, 1, 0, 0]})
    assert study["clean"](frame, {"seen"}).Sentence.tolist() == ["ok"]


def test_paired_changes_even_when_total_errors_match():
    out = study["compare"](np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1]),
                           np.array([1, 0, 1, 0]))
    assert out["fixed"] == out["regressed"] == 2
    assert out["baseline"] == out["v43"] == dict(tn=1, fp=1, fn=1, tp=1)
