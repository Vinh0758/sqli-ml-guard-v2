from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import torch

scripts = Path(__file__).resolve().parents[1] / "scripts"
train = runpy.run_path(str(scripts / "150_train_v23.py"))
evaluate = runpy.run_path(str(scripts / "151_evaluate_v23.py"))


def test_template_weights_preserve_each_source_class_total():
    frame = pd.DataFrame(dict(source=["x"]*4+["y"]*2, Label=[0, 0, 0, 1, 0, 0],
                              template=["a", "a", "b", "a", "a", "a"]), index=[12, 4, 7, 3, 5, 6])
    ref = train["train"]["weights"](frame.source)
    for power in (.25, .5, 1.):
        w = train["reweight"](frame, power)
        assert w[0] == w[1] < w[2]
        for idx in frame.groupby(["source", "Label"]).indices.values():
            torch.testing.assert_close(w[idx].sum(), ref[idx].sum())
    torch.testing.assert_close(w[0]+w[1], w[2])
    torch.testing.assert_close(train["reweight"](frame, 0), ref)


def test_paired_counts_not_just_net_difference():
    a = np.array([True, False, False, True, True])
    b = np.array([False, True, True, False, True])
    y = np.array([1, 1, 0, 0, 0])
    assert evaluate["transitions"](a, b, y) == dict(extra_tp=1, lost_tp=1, extra_fp=1, removed_fp=1)
