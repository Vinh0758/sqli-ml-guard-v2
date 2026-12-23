"""Choose a checkpoint per arm, then lock the winner before external scoring."""
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/146_train_v22.py"))
selection = train["selection"]
from sqliguard.hybrid import Hybrid, LIMIT
from sqliguard.tiny_transformer import score


def load(row, out=train["OUT"]):
    path = out / f'{row["arm"]}_{row["epoch"]}.pt'
    if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Student checkpoint mismatch")
    net = Hybrid()
    net.load_state_dict(torch.load(path, weights_only=True, map_location="cpu"))
    return net.eval()


def rank(r):
    return r["tp"], -r["fp"], -r["epoch"]


def main(out=train["OUT"], names=train["ARMS"]):
    torch.set_num_threads(2)
    texts, starts, split = selection["development"]()
    trials = []
    for row in json.loads((ROOT / f"reports/{out.name}_training.json").read_text())["epochs"]:
        logits = np.maximum.reduceat(score(load(row, out), texts, LIMIT), starts)
        trials.append(dict(**row, **selection["select"](logits[:split], logits[split:])))
    arms = {a: max((r for r in trials if r["arm"] == a), key=rank) for a in names}
    selected = max(arms.values(), key=rank)
    print([(a, r["epoch"], r["tp"], r["fp"]) for a, r in arms.items()], flush=True)
    (ROOT / f"reports/{out.name}_selection.json").write_text(json.dumps(dict(
        trials=trials, arms=arms, selected=selected), indent=2)+"\n")


if __name__ == "__main__":
    main()
