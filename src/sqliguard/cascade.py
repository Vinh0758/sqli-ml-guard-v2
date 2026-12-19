"""Route uncertain LR scores to Char-CNN without running it on other rows."""
from dataclasses import dataclass

import numpy as np

from .charcnn import ATTACKS, encode, predict


@dataclass(frozen=True)
class Result:
    label: int
    source: str
    score: float
    attack_type: str | None = None


class Cascade:
    def __init__(self, lr, cnn, vocab, low, high):
        if not 0 <= low < 0.5 < high <= 1:
            raise ValueError("Expected 0 <= low < 0.5 < high <= 1")
        self.lr, self.cnn, self.vocab = lr, cnn, vocab
        self.low, self.high = low, high

    def classify(self, texts):
        if not texts:
            return []
        scores = self.lr.predict_proba(texts)[:, 1]
        output = [Result(int(p >= .5), "lr", float(p)) for p in scores]
        idx = np.flatnonzero((scores >= self.low) & (scores <= self.high))
        if len(idx):
            encoded = [encode(texts[i], self.vocab) for i in idx]
            probs, kinds = predict(self.cnn, encoded)
            for i, p, kind in zip(idx, probs.tolist(), kinds.tolist(), strict=True):
                label = int(p >= .5)
                output[i] = Result(label, "cnn", p, ATTACKS[kind] if label else None)
        return output
