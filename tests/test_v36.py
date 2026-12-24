from pathlib import Path
import runpy

import numpy as np
import pytest

from sqliguard.balance35 import fit
from sqliguard.dataio import group_key

http = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/185_http_v36.py"))


def test_linked_queries_stay_together():
    rows = [(["room 1"], 0), (["room 2", "green"], 0), (["green", "tea"], 0),
            (["blue"], 0), (["red"], 0), (["yellow"], 0)]
    left, right, n = http["split_rows"](rows)
    assert n == 4
    assert sorted([*left, *right]) == list(range(len(rows)))
    keys = lambda idx: {group_key(t) for i in idx for t in rows[i][0]}
    assert not keys(left).intersection(keys(right))


@pytest.mark.parametrize("extra,weight", [(np.zeros((1, 5)), 1.), (np.zeros((0, 6)), 1.),
                                          (np.zeros((1, 6)), 0.), (np.full((1, 6), np.nan), .5)])
def test_reject_bad_supplement(extra, weight):
    with pytest.raises(ValueError, match="Invalid supplemental"):
        fit(np.zeros((20, 6)), np.arange(20) % 2, np.arange(20), [np.arange(20) % 5],
            .25, normal=extra, normal_weight=weight)
