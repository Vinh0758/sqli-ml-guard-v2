"""Fine-tune the V2 CNN with bounded family balancing on training rows only."""
from pathlib import Path
import hashlib
import json
import sys

import pandas as pd
import torch
from torch.nn.utils.rnn import pad_sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.charcnn import ATTACKS, encode, load_checkpoint, loss, predict
from sqliguard.dataio import group_key


def sampling_weights(frame):
    counts = frame.type.value_counts()
    positive = frame.Label.eq(1)
    if set(frame.loc[positive, "type"]) != set(ATTACKS) or not frame.loc[~positive, "type"].eq("benign").all():
        raise ValueError("Unexpected training labels")
    weights = (counts[ATTACKS].median() / frame.type.map(counts)).pow(.5).clip(.5, 3.)
    weights.loc[~positive] = 1.
    weights.loc[positive] /= weights.loc[positive].mean()
    return torch.tensor(weights.to_numpy(), dtype=torch.double)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    torch.manual_seed(42)
    torch.set_num_threads(2)
    path = ROOT / "data/processed/v2/train.csv"
    train = pd.read_csv(path, keep_default_na=False)
    reference = json.loads((ROOT / "reports/v2_split.json").read_text())
    counts = pd.crosstab(train.type, train.source).to_dict()
    if counts != reference["train_by_type"] or train.groupby(train.Sentence.map(group_key)).Label.nunique().max() != 1:
        raise ValueError("Training split changed")
    parent = ROOT / "models/v2/charcnn.pt"
    if sha(parent) != json.loads((ROOT / "reports/comparison_v2.json").read_text())["sha256"][parent.name]:
        raise ValueError("V2 weights changed")
    net, vocab = load_checkpoint(parent)
    weights = sampling_weights(train)
    x = [encode(s, vocab) for s in train.Sentence]
    y = torch.tensor(train.Label.to_numpy())
    kinds = torch.tensor([ATTACKS.index(t) if t in ATTACKS else -1 for t in train.type])
    opt = torch.optim.AdamW(net.parameters(), lr=.0005)
    history = []
    net.train()
    for epoch in range(4):
        indices = torch.multinomial(weights, len(train), replacement=True)
        total = 0.
        for idx in indices.split(64):
            batch = pad_sequence([x[i] for i in idx.tolist()], batch_first=True)
            opt.zero_grad()
            cost = loss(net(batch), y[idx], kinds[idx])
            cost.backward()
            opt.step()
            total += cost.item() * len(idx)
        history.append(dict(loss=total / len(train), draws=train.type.iloc[indices.tolist()].value_counts().to_dict()))
        print(epoch + 1, history[-1], flush=True)
    output = ROOT / "models/v4/charcnn.pt"
    output.parent.mkdir(exist_ok=True)
    torch.save(dict(weights=net.state_dict(), vocab=vocab, attacks=ATTACKS), output)
    restored, saved = load_checkpoint(output)
    assert saved == vocab
    torch.testing.assert_close(predict(net, x[:64]), predict(restored, x[:64]))
    report = dict(seed=42, train=len(train), families=train.type.value_counts().to_dict(),
                  train_sha256=sha(path), parent_sha256=sha(parent), model_sha256=sha(output),
                  epochs=history, lr=.0005, torch=str(torch.__version__))
    (ROOT / "reports/v4_training.json").write_text(json.dumps(report, indent=2)+"\n", "utf8")


if __name__ == "__main__":
    main()
