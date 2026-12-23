"""Offline UTF-8 classifier for the V20 experiment."""
import numpy as np
import torch
from torch import nn

LIMIT = 128


def encode(texts, limit=LIMIT):
    x = np.zeros((len(texts), limit), dtype=np.int64)
    for i, text in enumerate(texts):
        b = text.encode("utf8")
        if len(b) > limit:
            b = b[:limit//2] + b[-limit//2:]
        x[i, :len(b)] = np.frombuffer(b, dtype=np.uint8).astype(np.int64) + 1
    return torch.from_numpy(x)


class TinyTransformer(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding = nn.Embedding(257, 12, padding_idx=0)
        self.patch = nn.Conv1d(12, 24, 7, stride=4, padding=3)
        self.pos = nn.Parameter(torch.randn(1, LIMIT//4, 24)*.02)
        self.block = nn.TransformerEncoderLayer(24, 2, 48, dropout=.1,
                                               activation="gelu", batch_first=True)
        self.head = nn.Linear(48, 1)

    def forward(self, tokens):
        pad = tokens[:, ::4].eq(0)
        pad[:, 0] = False
        x = self.patch(self.embedding(tokens).transpose(1, 2)).transpose(1, 2)
        x = self.block(x+self.pos, src_key_padding_mask=pad)
        mask = pad.unsqueeze(-1)
        avg = x.masked_fill(mask, 0).sum(1)/(~mask).sum(1)
        peak = x.masked_fill(mask, -torch.inf).amax(1)
        return self.head(torch.cat([avg, peak], 1)).squeeze(1)


@torch.inference_mode()
def score(model, texts, limit=LIMIT):
    model.eval()
    return torch.cat([model(encode(texts[i:i+512], limit)) for i in range(0, len(texts), 512)]).numpy()
