"""Survey alerts on Vietnamese titles reserved before V5, using a fixed sample."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
evaluation = runpy.run_path(str(ROOT / "scripts/87_evaluate_v5.py"))
from sqliguard.charcnn import load_checkpoint, encode, predict
from sqliguard.dataio import group_key


def main(wait):
    torch.set_num_threads(2)
    train = pd.read_csv(ROOT / "data/processed/v5/train.csv", keep_default_na=False)
    wiki = pd.read_csv(ROOT / "data/processed/v2/wiki_survey.csv", keep_default_na=False)
    sample = wiki.Sentence.sample(n=10000, random_state=42).tolist()
    keys = set(map(group_key, sample))
    if len(keys) != len(sample) or keys.intersection(train.Sentence.map(group_key)):
        raise ValueError("Overlapping titles")
    path = ROOT / "models/v4/charcnn.pt"
    if hashlib.sha256(path.read_bytes()).hexdigest() != json.loads(
            (ROOT / "reports/v4_training.json").read_text())["model_sha256"]:
        raise ValueError("Wrong V4 checkpoint")
    model, vocab = load_checkpoint(path)
    inputs = [encode(s, vocab) for s in sorted(sample, key=len)]
    counts = {}
    for run in ["v4"] + evaluation["RUNS"]:
        if run != "v4":
            model, saved = evaluation["checkpoint"](run, wait)
            if vocab != saved:
                raise ValueError("Changed vocabulary")
        scores, _ = predict(model, inputs)
        counts[run] = int((scores >= .5).sum())
        print(run, counts[run], flush=True)
    report = dict(seed=42, sample=len(inputs), threshold=.5, alerts=counts,
                  with_unknown_char=sum(int((x == 1).any()) for x in inputs))
    (ROOT / "reports/v5_viwiki.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", type=int, default=0)
    main(parser.parse_args().wait)
