from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import pytest

from sqliguard.charcnn import ATTACKS

scripts = Path(__file__).parents[1] / "scripts"
sampling_weights = runpy.run_path(str(scripts / "83_train_v4.py"))["sampling_weights"]
evaluate = runpy.run_path(str(scripts / "84_evaluate_v4.py"))["evaluate"]


def test_sampling_preserves_expected_binary_balance():
    families = ["benign"] * 4 + list(ATTACKS) + [ATTACKS[-1]] * 50
    frame = pd.DataFrame({"type": families, "Label": [int(t != "benign") for t in families]})
    weights = sampling_weights(frame)
    assert weights[:4].sum().item() == 4
    assert weights[4:].sum().item() == pytest.approx(len(frame) - 4)
    assert weights[4] > weights[-1]
    with pytest.raises(ValueError):
        sampling_weights(frame.drop(index=4))


def test_detection_and_family_prediction_are_separate():
    stats = evaluate(np.array([0, 1, 1]), np.array(["benign", ATTACKS[0], ATTACKS[0]]),
                     np.array([.5, .9, .1]), np.array([0, 1, 0]))
    assert stats["fp"] == stats["fn"] == 1
    assert stats["families"][ATTACKS[0]] == dict(n=2, missed=1, recall=.5, correct_type=0)
    assert stats["families"][ATTACKS[1]]["recall"] is None
