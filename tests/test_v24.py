from pathlib import Path
import runpy

import numpy as np
import pytest
import torch

exclude = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/153_train_v24.py"))["exclude"]


def test_exclusion_preserves_weight_and_original():
    base = torch.tensor([2., 2., 1., 1.])
    eligible = np.array([True, True, False, False])
    w = exclude(base, eligible, np.array([True, False, False, False]))
    torch.testing.assert_close(w, torch.tensor([0., 4., 1., 1.]))
    assert w.sum() == base.sum() and base[0] == 2


def test_invalid_exclusions():
    mask = np.array([True, False])
    for dropped in (mask, ~mask):
        with pytest.raises(ValueError):
            exclude(torch.ones(2), mask, dropped)
