from pathlib import Path
import runpy

import numpy as np

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/121_train_v13.py"))


def test_budget_includes_ties():
    pos = np.arange(151)
    neg = np.zeros(344)
    neg[:13] = 64
    assert module["threshold"](pos, neg) == 64
    neg[13] = 64
    assert module["threshold"](pos, neg) is None


def test_correction_is_monotone():
    x = np.array([[0., 0.], [1., 0.], [1., 1.]])
    assert np.all(np.diff(module["blend"](x, np.array([-1., 0., 1.]), .4)) > 0)


def test_selected_model_preserves_development_budget():
    import json
    selection = json.loads((module["ROOT"] / "reports/v13_selection.json").read_text())
    assert len(selection["trials"]) == 65
    row = selection["selected"]
    assert row["tp"] >= 87 and row["fp"] <= 13
    assert row["macro_balanced_accuracy"] == max(t["macro_balanced_accuracy"]
        for t in selection["trials"] if t["cutoff"] is not None)
