"""Evaluate all V6 seeds against unchanged V5 benchmarks."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
v5 = runpy.run_path(str(ROOT / "scripts/87_evaluate_v5.py"))
from sqliguard.charcnn import encode, predict
from sqliguard.dataio import group_key


def main(wait, version='v6'):
    torch.set_num_threads(2)
    train = ROOT / f"data/processed/{version}/train.csv"
    digest = hashlib.sha256(train.read_bytes()).hexdigest()
    if digest != json.loads((ROOT / f"reports/{version}_split.json").read_text())["train_sha256"]:
        raise ValueError("Split changed")
    _, vocab = v5["checkpoint"]("expanded_42", 0)
    datasets = {}
    for name, texts, y, families in v5["base"]["evaluation_sets"](train):
        order = np.argsort(list(map(len, texts)), kind="stable")
        datasets[name] = ([encode(texts[i], vocab) for i in order], y[order], families[order])
    wiki = pd.read_csv(ROOT / "data/processed/v2/wiki_survey.csv", keep_default_na=False)
    sample = wiki.Sentence.sample(n=10000, random_state=42).tolist()
    if set(map(group_key, sample)).intersection(pd.read_csv(train, keep_default_na=False).Sentence.map(group_key)):
        raise ValueError("Wiki overlap")
    titles = [encode(s, vocab) for s in sorted(sample, key=len)]
    results = {name: {} for name in datasets}
    alerts = {}
    for seed in (42, 43, 44):
        run = f"expanded_{seed}"
        net, saved = v5["checkpoint"](run, wait, version)
        log = json.loads((ROOT / f"reports/{version}_training.json").read_text())
        if saved != vocab or log["train_sha256"] != digest:
            raise ValueError("Model inputs changed")
        for name, (inputs, y, families) in datasets.items():
            scores, kinds = predict(net, inputs)
            row = v5["base"]["evaluate"](y, families, scores.numpy(), kinds.numpy())
            results[name][run] = row
            print(run, name, row["fp"], row["fn"], flush=True)
        alerts[run] = int((predict(net, titles)[0] >= .5).sum())
    summary = {name: {metric: float(np.mean([row[metric] for row in runs.values()]))
                      for metric in ("fp", "fn", "f1")} for name, runs in results.items()}
    report = dict(threshold=.5, sources=results, summary=summary, wiki_alerts=alerts)
    (ROOT / f"reports/{version}_evaluation.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", type=int, default=0)
    parser.add_argument("--version", choices=["v6", "v7"], default="v6")
    args = parser.parse_args()
    main(args.wait, args.version)
