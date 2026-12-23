from pathlib import Path
import runpy

import numpy as np
import pytest

select = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/133_select_v17.py"))


def test_budget_with_ties_and_floor():
    scores = np.array([.93, .93, .98])
    for budget in range(5):
        t = select["cutoff"](scores, budget)
        assert t >= .9 and (scores >= t).sum() <= budget
    assert select["cutoff"](np.array([-.3]), 0, 0.) == 0
    with pytest.raises(ValueError):
        select["cutoff"](np.array([np.nan]), 0)


def test_structural_features_are_aligned():
    x = select["train"]["features"](["", "áo xanh", "chair 30"])
    assert x.shape[0] == 3 and np.isfinite(x).all()
    assert x[:, 0].tolist() == [0, 7, 8]


def test_negative_margin_and_budget():
    scores = np.array([-.8, -.6, -.6])
    t = select["cutoff"](scores, 0, -10.)
    assert -.6 < t < 0 and not (scores >= t).any()


def test_selection_invariants():
    import json
    for version in ("17", "17_low", "18", "18_low"):
        path = select["ROOT"] / f"reports/v{version}_selection.json"
        data = json.loads(path.read_text())
        assert all(row["fp"] <= row["budget"] <= 4 for row in data["trials"])
        assert data["selected"] == max(data["trials"], key=lambda r: (r["tp"], -r["fp"], r["cutoff"]))
