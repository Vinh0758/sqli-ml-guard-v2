from pathlib import Path
import runpy

import pandas as pd
import pytest

scripts = Path(__file__).parents[1] / "scripts"
split = runpy.run_path(str(scripts / "72_split_v2.py"))
evaluation = runpy.run_path(str(scripts / "87_evaluate_v5.py"))


def test_expanding_training_limit_keeps_dev_and_template_boundary():
    rows = []
    for n in range(1, 55):
        for label, kind, prefix in [("No", "None_Type", "x"), ("Yes", "Booleanbased", "y")]:
            rows.append((prefix + "." * n, label, kind))
    frame = pd.DataFrame(rows, columns=["SQL_Query", "Vulnerability_Status", "Injection_Type"])
    small, dev, _ = split["rb_split"](frame, set(), limit=2)
    full, same, _ = split["rb_split"](frame, set(), limit=None)
    pd.testing.assert_frame_equal(dev, same)
    assert set(small.key) < set(full.key)
    assert not set(full["shape"]).intersection(dev["shape"])


def test_three_seed_statistics_do_not_mix_arms():
    data = {run: dict(fp=int(run[-2:]), fn=int(run.startswith("control")), f1=.9)
            for run in evaluation["RUNS"]}
    summary = evaluation["summarize"](data)
    assert summary["expanded"]["fp"] == {"mean": 43, "sd": 1}
    assert summary["control"]["fn"]["mean"] == 1
    assert summary["expanded"]["fn"]["mean"] == 0
    del data["expanded_44"]
    with pytest.raises(KeyError):
        evaluation["summarize"](data)
