"""Score each training run on the fixed V4 evaluation rows, never tune on them."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import time

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/84_evaluate_v4.py"))
from sqliguard.charcnn import encode, load_checkpoint, predict

RUNS = [f"{arm}_{seed}" for seed in (42, 43, 44) for arm in ("expanded", "control")]


def checkpoint(name, wait, version="v5"):
    deadline = time.monotonic() + wait
    log = ROOT / f"reports/{version}_training.json"
    while True:
        try:
            meta = json.loads(log.read_text())["runs"][name]
            break
        except (KeyError, FileNotFoundError, json.JSONDecodeError):
            if time.monotonic() >= deadline:
                raise ValueError(f"Missing training run {name}") from None
            time.sleep(5)
    path = ROOT / f"models/{version}/{name}.pt"
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("Checkpoint mismatch")
    return load_checkpoint(path)


def summarize(results):
    summary = {}
    for arm in ("control", "expanded"):
        rows = [results[f"{arm}_{seed}"] for seed in (42, 43, 44)]
        summary[arm] = {}
        for metric in ("fp", "fn", "f1"):
            values = [row[metric] for row in rows]
            summary[arm][metric] = dict(mean=float(np.mean(values)), sd=float(np.std(values, ddof=1)))
    return summary


def main(wait):
    torch.set_num_threads(2)
    train = ROOT / "data/processed/v5/train.csv"
    if hashlib.sha256(train.read_bytes()).hexdigest() != json.loads(
            (ROOT / "reports/v5_split.json").read_text())["train_sha256"]:
        raise ValueError("Split mismatch")
    _, vocab = checkpoint(RUNS[0], wait)
    datasets = {}
    for name, texts, y, families in base["evaluation_sets"](train):
        order = np.argsort(list(map(len, texts)), kind="stable")
        datasets[name] = ([encode(texts[i], vocab) for i in order], y[order], families[order])
    results = {name: {} for name in datasets}
    for run in RUNS:
        net, saved = checkpoint(run, wait)
        if saved != vocab:
            raise ValueError("Vocabulary changed")
        for name, (inputs, y, families) in datasets.items():
            scores, kinds = predict(net, inputs)
            row = base["evaluate"](y, families, scores.numpy(), kinds.numpy())
            results[name][run] = row
            print(run, name, row["fp"], row["fn"], flush=True)
    report = dict(threshold=.5, sources=results, summary={n: summarize(r) for n, r in results.items()})
    (ROOT / "reports/v5_evaluation.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", type=int, default=0, help="Seconds to wait for each pending run")
    main(parser.parse_args().wait)
