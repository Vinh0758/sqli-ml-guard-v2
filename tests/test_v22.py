from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import torch

scripts = Path(__file__).resolve().parents[1] / "scripts"
train = runpy.run_path(str(scripts / "146_train_v22.py"))
survey = runpy.run_path(str(scripts / "148_wamm.py"))


def test_equal_source_mass():
    w = train["weights"](["a", "a", "a", "b"])
    torch.testing.assert_close(w.mean(), torch.tensor(1.))
    torch.testing.assert_close(w[:3].sum(), w[3])


def test_soft_loss_changes_gradient():
    x = torch.zeros(2, requires_grad=True)
    y = torch.ones(2)
    soft = torch.tensor([-4., 4.])
    loss = train["objective"](x, y, soft, torch.ones_like(y), True)
    loss.backward()
    assert x.grad[0] > x.grad[1] and torch.isfinite(x.grad).all()


def test_subset_limits_and_seed():
    frame = pd.DataFrame(dict(source=["a"]*12002, Label=[0]*12001+[1]))
    idx = train["teacher"]["sample"](frame)
    assert len(idx) == len(set(idx)) == 12001 and idx[-1] == 12001
    np.testing.assert_array_equal(idx, train["teacher"]["sample"](frame))


def test_wamm_scope_and_conflicts():
    records = [("GET /?a=red HTTP/1.1", "SQL Injection"),
               ("GET /?b=red HTTP/1.1", "Normal"),
               ("GET /?b=blue HTTP/1.1", "Normal"),
               ("GET / HTTP/1.1", "Normal"),
               ("GET /?q=chair HTTP/1.1", "Other")]
    rows, counts = survey["clean"](records, lambda k: False)
    assert rows == [(["blue"], 0)]
    assert counts["mixed"] == counts["out_of_scope"] == 1
