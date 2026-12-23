from pathlib import Path
import runpy

import numpy as np
import torch

evaluation = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/144_evaluate_v21.py"))
from sqliguard.hybrid import Hybrid, LIMIT
from sqliguard.tiny_transformer import encode, score


def test_byte_window():
    x = encode(["a"*128+"X"+"z"*128, "á"*128], LIMIT)
    assert x.shape == (2, 256)
    assert x[0].tolist() == [98]*128 + [123]*128
    assert (x[1] != 0).all()


def test_masked_pooling_and_gradients():
    net = Hybrid()
    texts = ["", "hi", "áo xanh", "x"*257]
    out = net(encode(texts, LIMIT))
    assert torch.isfinite(out).all()
    out.sum().backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in net.parameters())
    np.testing.assert_allclose(score(net, texts, LIMIT),
                               [score(net, [t], LIMIT)[0] for t in texts], atol=1e-5)


def test_length_boundaries():
    rows = evaluation["breakdown"](np.array([1, 0, 1, 0]), np.array([128, 129, 256, 257]),
                                   {"v21": np.array([True, True, False, False])})
    assert rows["short"]["positive"] == rows["long"]["negative"] == 1
    assert rows["middle"]["v21"] == {"tp": 0, "fp": 1}
