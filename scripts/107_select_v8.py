"""Lock a single V8 rule on the development side of the existing group split."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/87_evaluate_v5.py"))
from sqliguard.charcnn import encode, predict
from sqliguard.selection import select

TRAIN = ROOT / "data/processed/v7/train.csv"
SEEDS = (42, 43, 44)


def models():
    lr = ROOT / "models/v8/lr.joblib"
    linear = json.loads((ROOT / "reports/v8_lr.json").read_text())
    deep = json.loads((ROOT / "reports/v8_training.json").read_text())
    digest = hashlib.sha256(TRAIN.read_bytes()).hexdigest()
    if any(r["train_sha256"] != digest for r in (linear, deep)):
        raise ValueError("Different training data")
    if hashlib.sha256(lr.read_bytes()).hexdigest() != linear["sha256"]:
        raise ValueError("LR checkpoint changed")
    nets = []
    hashes = [linear["sha256"]]
    for seed in SEEDS:
        key = f"expanded_{seed}"
        model, dictionary = base["checkpoint"](key, 0, "v8")
        if nets and vocab != dictionary:
            raise ValueError("Different vocabularies")
        vocab = dictionary
        nets.append(model)
        hashes.append(deep["runs"][key]["sha256"])
    return joblib.load(lr), nets, vocab, hashes


def score(texts, bundle):
    lr, nets, vocab, _ = bundle
    order = np.argsort(list(map(len, texts)), kind="stable")
    cnn = np.empty((len(nets), len(texts)))
    linear = np.empty(len(texts))
    for start in range(0, len(order), 2048):
        idx = order[start:start+2048]
        batch = [texts[i] for i in idx]
        inputs = [encode(s, vocab) for s in batch]
        linear[idx] = lr.predict_proba(batch)[:, 1]
        for i, model in enumerate(nets):
            cnn[i, idx] = predict(model, inputs)[0].numpy()
    return cnn, linear


def main():
    torch.set_num_threads(2)
    bundle = models()
    dev = {}
    for name, texts, y, _ in base["base"]["evaluation_sets"](TRAIN, development=True):
        dev[name] = (y, *score(texts, bundle))
        print(name, len(y), flush=True)
    result = select(dev)
    result.update(seeds=SEEDS, hashes=bundle[-1])
    print(result["selected"])
    (ROOT / "reports/v8_selection.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
