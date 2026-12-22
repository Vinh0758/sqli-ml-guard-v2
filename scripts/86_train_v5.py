"""Compare expanded and original training pools with matched update budgets."""
import json
from pathlib import Path
import runpy

import pandas as pd
import torch
from torch.nn.utils.rnn import pad_sequence

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/83_train_v4.py"))
from sqliguard.charcnn import ATTACKS, encode, load_checkpoint, loss, predict

OUT = ROOT / "models/v5"


def train(frame, parent, budget, seed, name, *, output=OUT, full_pass=False, epochs=2, lr=.0005):
    torch.manual_seed(seed)
    net, vocab = load_checkpoint(parent)
    net.train()
    x = [encode(s, vocab) for s in frame.Sentence]
    y = torch.tensor(frame.Label.to_numpy())
    kinds = torch.tensor([ATTACKS.index(t) if t in ATTACKS else -1 for t in frame.type])
    weights = None if full_pass else base["sampling_weights"](frame)
    if full_pass and budget != len(frame):
        raise ValueError("A full pass requires all rows")
    opt = torch.optim.AdamW(net.parameters(), lr=lr)
    history = []
    for epoch in range(epochs):
        idx = (torch.randperm(budget) if full_pass else
               torch.multinomial(weights, budget, replacement=True)).tolist()
        batches = []
        for i in range(0, budget, 1024):
            chunk = sorted(idx[i:i+1024], key=lambda j: len(x[j]))
            batches.extend(torch.tensor(chunk).split(64))
        total = 0.
        for b in torch.randperm(len(batches)).tolist():
            ids = batches[b]
            opt.zero_grad()
            outputs = net(pad_sequence([x[j] for j in ids.tolist()], batch_first=True))
            cost = loss(outputs, y[ids], kinds[ids])
            cost.backward()
            opt.step()
            total += cost.item() * len(ids)
        history.append(total / budget)
        print(name, seed, epoch+1, history[-1], flush=True)
    path = output / f"{name}_{seed}.pt"
    torch.save(dict(weights=net.state_dict(), vocab=vocab, attacks=ATTACKS), path)
    restored, saved = load_checkpoint(path)
    assert saved == vocab
    torch.testing.assert_close(predict(net, x[:64]), predict(restored, x[:64]))
    return dict(loss=history, sha256=base["sha"](path), rows=len(frame))


def main():
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True)
    parent = ROOT / "models/v2/charcnn.pt"
    ref = json.loads((ROOT / "reports/v4_training.json").read_text())
    if base["sha"](parent) != ref["parent_sha256"]:
        raise ValueError("Wrong checkpoint")
    frames = {}
    for name, version, report in [("expanded", "v5", "v5_split"), ("control", "v2", "v4_training")]:
        path = ROOT / f"data/processed/{version}/train.csv"
        if base["sha"](path) != json.loads((ROOT / f"reports/{report}.json").read_text())["train_sha256"]:
            raise ValueError("Changed training data")
        frames[name] = pd.read_csv(path, keep_default_na=False)
    pd.testing.assert_frame_equal(frames["expanded"].head(len(frames["control"])), frames["control"])
    budget = len(frames["expanded"])
    result = dict(draws_per_epoch=budget, epochs=2, parent=ref["parent_sha256"], runs={})
    for seed in (42, 43, 44):
        for name, frame in frames.items():
            result["runs"][f"{name}_{seed}"] = train(frame, parent, budget, seed, name)
            (ROOT / "reports/v5_training.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
