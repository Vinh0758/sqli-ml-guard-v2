"""Character CNN with binary and conditional attack-type heads."""
import torch
from torch import nn
from torch.nn.utils.rnn import pad_sequence

from .labeling import TYPES
from .normalize import normalize

ATTACKS = TYPES[1:]


def vocabulary(texts):
    chars = sorted(set("".join(normalize(s) for s in texts)))
    return {c: i for i, c in enumerate(chars, 2)}


def encode(text, vocab):
    return torch.tensor([vocab.get(c, 1) for c in normalize(text)] or [1])


class CharCNN(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.embed = nn.Embedding(vocab_size + 2, 24, padding_idx=0)
        self.convs = nn.ModuleList(nn.Conv1d(24, 32, k, padding=k//2) for k in (3, 5, 7))
        self.drop = nn.Dropout(0.2)
        self.binary = nn.Linear(96, 1)
        self.kind = nn.Linear(96, len(ATTACKS))

    def forward(self, tokens):
        x = self.embed(tokens).transpose(1, 2)
        mask = tokens.eq(0).unsqueeze(1)
        features = [conv(x).relu().masked_fill(mask, 0).amax(2) for conv in self.convs]
        pooled = self.drop(torch.cat(features, 1))
        return self.binary(pooled).squeeze(1), self.kind(pooled)


def loss(outputs, labels, kinds):
    logits, type_logits = outputs
    result = nn.functional.binary_cross_entropy_with_logits(logits, labels.float())
    positive = labels.eq(1)
    if positive.any():
        result = result + 0.3 * nn.functional.cross_entropy(type_logits[positive], kinds[positive])
    return result


@torch.inference_mode()
def predict(model, encoded):
    model.eval()
    parts = [model(pad_sequence(encoded[i:i+64], batch_first=True))
             for i in range(0, len(encoded), 64)]
    binary, kinds = (torch.cat(tensors) for tensors in zip(*parts))
    return binary.sigmoid(), kinds.argmax(1)


def load_checkpoint(path):
    state = torch.load(path, map_location="cpu", weights_only=True)
    if state["attacks"] != ATTACKS:
        raise ValueError("Attack labels changed")
    model = CharCNN(len(state["vocab"]))
    model.load_state_dict(state["weights"])
    return model.eval(), state["vocab"]
