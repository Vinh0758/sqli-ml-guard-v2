"""Offline comparison using identical evaluation rows and a fixed threshold."""
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/84_evaluate_v4.py"))
from sqliguard.charcnn import ATTACKS, encode, predict
from sqliguard.sequence import build


def models():
    ref = json.loads((ROOT / "reports/architecture_training.json").read_text())
    train = ROOT / "data/processed/v6/train.csv"
    if hashlib.sha256(train.read_bytes()).hexdigest() != ref["train_sha256"]:
        raise ValueError("Training split changed")
    nets = {}
    vocab = None
    for kind in ("cnn", "bilstm", "transformer"):
        path = ROOT / f"models/architectures/{kind}.pt"
        if hashlib.sha256(path.read_bytes()).hexdigest() != ref["runs"][kind]["sha256"]:
            raise ValueError("Wrong checkpoint")
        state = torch.load(path, weights_only=True)
        if state["attacks"] != ATTACKS or (vocab and state["vocab"] != vocab):
            raise ValueError("Input or output mismatch")
        vocab = state["vocab"]
        nets[kind] = build(len(vocab), kind)
        nets[kind].load_state_dict(state["weights"])
    return nets, vocab


def main():
    torch.set_num_threads(2)
    nets, vocab = models()
    report = {}
    for source, texts, y, families in base["evaluation_sets"](ROOT / "data/processed/v6/train.csv"):
        order = np.argsort(list(map(len, texts)), kind="stable")
        inputs = [encode(texts[i], vocab) for i in order]
        report[source] = {}
        for name, net in nets.items():
            scores, kinds = predict(net, inputs)
            row = base["evaluate"](y[order], families[order], scores.numpy(), kinds.numpy())
            report[source][name] = row
            print(source, name, row["fp"], row["fn"], row["f1"], flush=True)
    (ROOT / "reports/architecture_evaluation.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
