"""Offline V8 candidates. Use only the labelled V7 training split."""
import argparse
import json
from pathlib import Path
import runpy
import warnings

import joblib
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits
import torch

ROOT = Path(__file__).resolve().parents[1]
trainer = runpy.run_path(str(ROOT / "scripts/86_train_v5.py"))
from sqliguard.normalize import normalize

OUT = ROOT / "models/v8"
sha = trainer["base"]["sha"]


def main(arm):
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True)
    path = ROOT / "data/processed/v7/train.csv"
    digest = sha(path)
    if digest != json.loads((ROOT / "reports/v7_split.json").read_text())["train_sha256"]:
        raise ValueError("Wrong training split")
    frame = pd.read_csv(path, keep_default_na=False)
    weights = trainer["base"]["sampling_weights"](frame)
    report = dict(train_sha256=digest, rows=len(frame), weights=frame.assign(
        weight=weights.numpy()).groupby("type").weight.first().to_dict())
    if arm == "lr":
        model = make_pipeline(
            HashingVectorizer(analyzer="char", ngram_range=(3, 4), n_features=2**17,
                              preprocessor=normalize, alternate_sign=False, norm=None),
            TfidfTransformer(sublinear_tf=True),
            LogisticRegression(C=4, solver="liblinear", max_iter=500, random_state=42))
        with threadpool_limits(limits=2), warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            model.fit(frame.Sentence, frame.Label, logisticregression__sample_weight=weights.numpy())
        path = OUT / "lr.joblib"
        joblib.dump(model, path)
        report.update(sha256=sha(path), iterations=int(model[-1].n_iter_[0]))
        (ROOT / "reports/v8_lr.json").write_text(json.dumps(report, indent=2)+"\n")
        print(report, flush=True)
        return
    parents = json.loads((ROOT / "reports/v7_training.json").read_text())["runs"]
    report.update(runs={}, draws=65035, epochs=1, replacement=True, lr=.0001)
    for seed in (42, 43, 44):
        name = f"expanded_{seed}"
        parent = ROOT / f"models/v7/{name}.pt"
        if sha(parent) != parents[name]["sha256"]:
            raise ValueError("Wrong parent")
        row = trainer["train"](frame, parent, report["draws"], seed, "expanded",
                               output=OUT, epochs=1, lr=report["lr"])
        report["runs"][name] = dict(row, parent_sha256=sha(parent))
        (ROOT / "reports/v8_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm", choices=["lr", "cnn"])
    main(parser.parse_args().arm)
