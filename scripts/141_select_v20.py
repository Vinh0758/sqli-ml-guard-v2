"""Lock the epoch and decision threshold on HTTP development requests."""
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
training = runpy.run_path(str(ROOT / "scripts/140_train_v20.py"))
from sqliguard.tiny_transformer import TinyTransformer, score


def load(epoch, factory=TinyTransformer, out=training["OUT"]):
    path = out / f"epoch{epoch}.pt"
    ref = json.loads((ROOT / f"reports/{out.name}_training.json").read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref["epochs"][epoch-1]["sha256"]:
        raise ValueError("Checkpoint mismatch")
    net = factory()
    net.load_state_dict(torch.load(path, weights_only=True, map_location="cpu"))
    return net.eval()


def select(positive, negative, budget=13):
    if not 0 <= budget < len(negative) or not len(positive):
        raise ValueError("Invalid development set")
    boundary = np.sort(negative)[-budget-1]
    accepted = positive[positive > boundary]
    t = float(accepted.min()) if len(accepted) else float(np.nextafter(np.float64(boundary), np.inf))
    return dict(cutoff=t, tp=int((positive.astype(float) >= t).sum()),
                fp=int((negative.astype(float) >= t).sum()))


def development():
    p = runpy.run_path(str(ROOT / "scripts/113_http_v10.py"))["development"]()[0]
    n = runpy.run_path(str(ROOT / "scripts/110_http_dev.py"))["development"]()[0]
    if len(p) != 151 or len(n) != 344 or not all(y == 1 for _, y in p):
        raise ValueError("Unexpected development split")
    rows = [[s] for s, _ in p]+n
    starts = np.cumsum([0]+[len(a) for a in rows[:-1]])
    texts = [t for a in rows for t in a]
    return texts, starts, len(p)


def main(factory=TinyTransformer, limit=128, out=training["OUT"]):
    torch.set_num_threads(2)
    texts, starts, split = development()
    trials = []
    for epoch in range(1, 5):
        values = np.maximum.reduceat(score(load(epoch, factory, out), texts, limit), starts)
        trials.append(dict(epoch=epoch, **select(values[:split], values[split:])))
    selected = max(trials, key=lambda row: (row["tp"], -row["fp"], -row["epoch"]))
    print(trials)
    (ROOT / f"reports/{out.name}_selection.json").write_text(json.dumps(dict(
        selected=selected, trials=trials), indent=2)+"\n")


if __name__ == "__main__":
    main()
