from pathlib import Path
import runpy

import pandas as pd
import pytest
import torch

from sqliguard.sequence import build

scripts = Path(__file__).resolve().parents[1] / "scripts"


@pytest.mark.parametrize("kind", ["cnn", "bilstm", "transformer"])
def test_padding_invariance(kind):
    net = build(8, kind).eval()
    with torch.inference_mode():
        alone = net(torch.tensor([[2]]))
        batched = net(torch.tensor([[2, 0, 0, 0, 0], [3, 4, 5, 6, 7]]))
        for x, y in zip(alone, batched):
            torch.testing.assert_close(x[0], y[0], atol=1e-5, rtol=1e-5)


def test_external_filter():
    survey = runpy.run_path(str(scripts / "95_external_superviz.py"))
    frame = pd.DataFrame({"full_query": ["same", "same", "old", "oldish", "new", "new", "other"],
                          "label": [1, 0, 0, 1, 0, 0, 1]})
    result, stats = survey["filter_groups"](frame, {"old"}, lambda key: key[:3])
    assert result.full_query.tolist() == ["new", "other"]
    assert stats["mixed_rows"] == 2
    assert stats["key_overlap"] == 1
    assert stats["shape_overlap"] == 2
