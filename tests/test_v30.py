from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import pytest

survey = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/172_url_v30.py"))


def test_sixth_column_is_continuous():
    features = survey["v"]["features"]
    x = np.zeros((2, 5))
    s = np.array([-.8, .2])
    np.testing.assert_array_equal(features(x, s)[:, 5], s)
    for invalid in (s[:1], np.array([np.nan, 0])):
        with pytest.raises(ValueError):
            features(x, invalid)


def test_values_only():
    values = survey["values"]
    assert values("/page?q=red+tea&q=green#ignored") == ["red tea", "green"]
    assert values("/path#fragment?q=hello") == []
    assert values("?q=" + "a"*1001) == []


def test_drop_conflicts_and_prior_values():
    frame = pd.DataFrame(dict(url=["?a=red", "?b=red", "?a=blue", "?a=blue&b=old"],
                              label=[1, 0, 1, 0]))
    rows, counts = survey["collect"](frame, lambda k: k == "old")
    assert rows == [(["blue"], 1)]
    assert counts["conflicting_groups"] == counts["prior_overlap"] == 1
