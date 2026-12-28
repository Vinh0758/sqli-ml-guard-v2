import runpy
import sys
from pathlib import Path

import numpy as np
import pandas as pd

scripts = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(scripts))
try:
    study = runpy.run_path(str(scripts / "203_weights_v45.py"))
finally:
    sys.path.pop(0)


def test_prefix_is_a_word_and_only_normal_rows_count():
    keys = pd.Series(["select a", "select(b)", "selection", "select x", "name"])
    y = np.array([0, 0, 0, 1, 0])
    pred = np.array([1, 0, 1, 1, 1])
    result = study["evaluate"]({"mendeley": (None, y)}, keys, {"mendeley": pred})
    assert result["normal_groups"] == {"select": dict(n=2, fp=1), "other": dict(n=2, fp=2)}
    assert result["mendeley"] == dict(tn=1, fp=3, fn=0, tp=1)


def test_no_normal_rows():
    result = study["split_fp"](pd.Series(["select"]), np.array([1]), np.array([1]))
    assert all(group == dict(n=0, fp=0) for group in result.values())
