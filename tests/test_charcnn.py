import torch
from torch.nn.utils.rnn import pad_sequence

from sqliguard.charcnn import ATTACKS, CharCNN, encode, loss, vocabulary


def test_vocab_reserved_ids():
    vocab = vocabulary(["A"])
    assert vocab == {"a": 2}
    assert encode("Az", vocab).tolist() == [2, 1]
    assert encode("", vocab).tolist() == [1]


def test_prediction_independent_of_padding():
    model = CharCNN(1).eval()
    short = torch.tensor([2])
    batch = pad_sequence([short, torch.ones(21, dtype=torch.long)], batch_first=True)
    for alone, together in zip(model(short[None]), model(batch)):
        torch.testing.assert_close(alone[0], together[0])


def test_auxiliary_loss_ignores_benign():
    scores = torch.zeros(2, requires_grad=True)
    types = torch.zeros(2, len(ATTACKS), requires_grad=True)
    labels = torch.tensor([0, 1])
    loss((scores, types), labels, torch.tensor([-1, 2])).backward()
    assert not types.grad[0].any()
    assert types.grad[1].any()
    assert torch.isfinite(loss((scores, types), labels*0, torch.tensor([-1, -1])))
