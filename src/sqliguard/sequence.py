"""Experimental character classifiers. Never loaded by the running services."""
import torch
from torch import nn
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence
from .charcnn import ATTACKS, CharCNN


class SequenceClassifier(nn.Module):
    def __init__(self, size, kind):
        super().__init__()
        self.embed = nn.Embedding(size + 2, 24, padding_idx=0)
        self.local = nn.Conv1d(24, 32, 5, padding=2)
        self.kind = kind
        if kind == "bilstm":
            self.encoder = nn.LSTM(32, 16, bidirectional=True, batch_first=True)
        elif kind == "transformer":
            self.encoder = nn.TransformerEncoderLayer(32, 4, 64, .1, batch_first=True)
        else:
            raise ValueError(kind)
        self.dropout = nn.Dropout(.2)
        self.binary = nn.Linear(32, 1)
        self.family = nn.Linear(32, len(ATTACKS))

    def forward(self, tokens):
        mask = tokens.eq(0)
        features = self.local(self.embed(tokens).transpose(1, 2)).relu()
        features = features.masked_fill(mask[:, None], 0)
        x = nn.functional.max_pool1d(features, 4, ceil_mode=True).transpose(1, 2)
        lengths = ((~mask).sum(1) + 3) // 4
        pos = torch.arange(x.size(1), device=x.device)
        padding = pos[None] >= lengths[:, None]
        if self.kind == "bilstm":
            seq = pack_padded_sequence(x, lengths.cpu(), batch_first=True, enforce_sorted=False)
            x = pad_packed_sequence(self.encoder(seq)[0], batch_first=True, total_length=x.size(1))[0]
        else:
            phase = pos[:, None] / (10000 ** (torch.arange(16, device=x.device) / 16))
            x = self.encoder(x + torch.cat([phase.sin(), phase.cos()], 1), src_key_padding_mask=padding)
        pooled = self.dropout(x.masked_fill(padding[:, :, None], -torch.inf).amax(1))
        return self.binary(pooled).squeeze(1), self.family(pooled)


def build(size, kind):
    return CharCNN(size) if kind == "cnn" else SequenceClassifier(size, kind)
