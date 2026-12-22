from pathlib import Path
import runpy

import pandas as pd
import pytest

scripts = Path(__file__).parents[1] / "scripts"
select_extra = runpy.run_path(str(scripts / "90_expand_v6.py"))["select_extra"]


def test_cap_templates_exclude_reserved_and_balance():
    pool = pd.DataFrame({"key": list(range(50)), "Label": [0]*25 + [1]*25,
                         "shape": ["a"]*25 + ["b"]*18 + ["c"]*7})
    selected = select_extra(pool, {0, 1, 25})
    assert selected.Label.value_counts().to_dict() == {0: 12, 1: 12}
    assert not {0, 1, 25}.intersection(selected.key)
    assert selected.groupby("shape").size().max() <= 12
    assert len(select_extra(pool, set(), limit=5)) == 10


def test_fail_on_empty_class():
    pool = pd.DataFrame({"key": [1, 2], "Label": [0, 1], "shape": ["a", "b"]})
    with pytest.raises(ValueError, match="Both classes"):
        select_extra(pool, {2})
