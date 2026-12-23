from pathlib import Path
import runpy

import numpy as np
import pytest
import torch

selection = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/141_select_v20.py"))
from sqliguard.tiny_transformer import TinyTransformer, encode, score, LIMIT


def test_bytes_and_padding():
    x = encode(["", "á", "a"*64+"X"+"z"*64, "\0"])
    assert x.shape == (4, LIMIT)
    assert not x[0].any()
    assert x[1, :2].tolist() == [b+1 for b in "á".encode()]
    assert x[2].tolist() == [98]*64 + [123]*64
    assert x[3, 0] == 1


def test_eval_is_finite_and_batch_independent():
    net = TinyTransformer()
    texts = ["", "a", "áo xanh", "long "*60]
    values = score(net, texts)
    assert np.isfinite(values).all()
    np.testing.assert_allclose(values, [score(net, [s])[0] for s in texts], atol=1e-5)


def test_cutoff_strict_on_ties():
    pos, neg = np.array([1., 2., 3.]), np.array([1., 1., 2.])
    assert selection["select"](pos, neg, 1) == dict(tp=2, fp=1, cutoff=2.)
    assert selection["select"](pos, neg, 0)["tp"] == 1
    with pytest.raises(ValueError):
        selection["select"](pos, neg, 3)
