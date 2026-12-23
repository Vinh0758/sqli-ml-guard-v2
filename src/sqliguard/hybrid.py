"""V21 byte CNN with separate local and contextual pooling."""
import torch
from torch import nn

LIMIT = 256


class Hybrid(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding = nn.Embedding(257, 12, padding_idx=0)
        self.local = nn.Sequential(nn.Conv1d(12, 24, 7, stride=2, padding=3), nn.GELU())
        self.mix = nn.Conv1d(24, 24, 3, padding=1)
        self.position = nn.Parameter(torch.randn(1, LIMIT//8, 24)*.02)
        self.context = nn.TransformerEncoderLayer(24, 2, 48, dropout=.1,
                                                 activation="gelu", batch_first=True)
        self.head = nn.Sequential(nn.Dropout(.1), nn.Linear(72, 1))

    def forward(self, tokens):
        pad = tokens[:, ::2].eq(0)
        pad[:, 0] = False
        x = self.local(self.embedding(tokens).transpose(1, 2))
        x = x.masked_fill(pad[:, None], 0)
        x = x + torch.nn.functional.gelu(self.mix(x))
        x = x.masked_fill(pad[:, None], -torch.inf)
        local_peak = x.amax(2)
        # Pool four adjacent CNN features per attention token.
        z = torch.nn.functional.max_pool1d(x, 4, 4).transpose(1, 2)
        mask = pad[:, ::4]
        z = z.masked_fill(mask.unsqueeze(-1), 0) + self.position[:, :z.shape[1]]
        z = self.context(z, src_key_padding_mask=mask)
        avg = z.masked_fill(mask.unsqueeze(-1), 0).sum(1)/(~mask).sum(1, keepdim=True)
        peak = z.masked_fill(mask.unsqueeze(-1), -torch.inf).amax(1)
        return self.head(torch.cat([local_peak, avg, peak], 1)).squeeze(1)
