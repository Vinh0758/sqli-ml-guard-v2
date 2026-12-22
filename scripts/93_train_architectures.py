"""Matched exploratory comparison on a fixed family-stratified V6 subset."""
from pathlib import Path
import hashlib
import json
import sys

import pandas as pd
import torch
from torch.nn.utils.rnn import pad_sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.charcnn import ATTACKS, encode, vocabulary, loss, predict
from sqliguard.sequence import build

OUT = ROOT / "models/architectures"


def main():
    torch.set_num_threads(2)
    OUT.mkdir(parents=True, exist_ok=True)
    path = ROOT / "data/processed/v6/train.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != json.loads((ROOT / "reports/v6_split.json").read_text())["train_sha256"]:
        raise ValueError("Wrong training split")
    frame = pd.read_csv(path, keep_default_na=False)
    data = pd.concat([block.sample(n=min(len(block), max(100, round(len(block)*.12))), random_state=42)
                      for _, block in frame.groupby("type")])
    vocab = vocabulary(data.Sentence)
    x = [encode(s, vocab) for s in data.Sentence]
    y = torch.tensor(data.Label.tolist())
    family = torch.tensor([ATTACKS.index(t) if t in ATTACKS else -1 for t in data.type])
    report = dict(seed=42, train_sha256=digest, rows=len(data), families=data.type.value_counts().to_dict(),
                  epochs=3, lr=.003, runs={})
    for kind in ("cnn", "transformer", "bilstm"):
        torch.manual_seed(42)
        model = build(len(vocab), kind)
        opt = torch.optim.AdamW(model.parameters(), lr=report["lr"])
        history = []
        for epoch in range(report["epochs"]):
            model.train()
            order = sorted(torch.randperm(len(x), generator=torch.Generator().manual_seed(42+epoch)).tolist(),
                           key=lambda j: len(x[j]))
            batches = torch.tensor(order).split(64)
            total = 0.
            for b in torch.randperm(len(batches), generator=torch.Generator().manual_seed(42+epoch)).tolist():
                idx = batches[b]
                opt.zero_grad()
                inputs = pad_sequence([x[j] for j in idx.tolist()], batch_first=True)
                cost = loss(model(inputs), y[idx], family[idx])
                cost.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
                opt.step()
                total += cost.item()*len(idx)
            history.append(total/len(x))
            print(kind, epoch+1, history[-1], flush=True)
        path = OUT / f"{kind}.pt"
        torch.save(dict(weights=model.state_dict(), vocab=vocab, attacks=ATTACKS), path)
        restored = build(len(vocab), kind)
        restored.load_state_dict(torch.load(path, weights_only=True)["weights"])
        torch.testing.assert_close(predict(model, x[:32]), predict(restored, x[:32]))
        report["runs"][kind] = dict(loss=history, params=sum(p.numel() for p in model.parameters()),
                                    sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        (ROOT / "reports/architecture_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
