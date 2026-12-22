"""Fixed-threshold survey on unseen HTTP parameter values. No requests sent."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
zen = runpy.run_path(str(ROOT / "scripts/102_zenodo_inventory.py"))
prior = zen["prior"]
checkpoint = runpy.run_path(str(ROOT / "scripts/87_evaluate_v5.py"))["checkpoint"]
from sqliguard.charcnn import encode, predict
from sqliguard.dataio import group_key

SHA = "a4e62ba13435ad3dd583c5790db2175629020fc41c56e1b26baa02a9ae45f03d"


def filter_data(frame, db, added):
    d = frame[frame.attack_type.isin(["norm", "sqli"])].copy()
    if not d.label.eq(d.attack_type.map({"norm": "norm", "sqli": "anom"})).all():
        raise ValueError("Unexpected labels")
    d["y"] = d.attack_type.eq("sqli").astype(int)
    d["key"] = d.payload.map(group_key)
    mixed = d.groupby("key").y.transform("nunique").gt(1)
    valid = d.payload.str.len().between(1, 1000) & d.key.ne("")
    eligible = d[valid & ~mixed].drop_duplicates("key").copy()
    old = set(added)
    old_shapes = set(map(prior["shape"], old))
    seen = {k for k in eligible.key if k in old or db.execute(
        "SELECT 1 FROM prior WHERE k=?", (prior["digest"](k),)).fetchone()}
    subset = eligible[~eligible.key.isin(seen)].copy()
    subset["structure"] = subset.key.map(prior["shape"])
    existing = {k for k in subset.structure.unique() if k in old_shapes or db.execute(
        "SELECT 1 FROM prior WHERE template=?", (prior["digest"](k),)).fetchone()}
    subset["novel"] = ~subset.structure.isin(existing)
    return subset, dict(raw=len(frame), relevant=len(d), mixed_rows=int(mixed.sum()),
                        eligible_keys=len(eligible), seen_keys=len(seen), retained=len(subset),
                        novel_shape_rows=int(subset.novel.sum()))


def metrics(y, p):
    pred = p >= .5
    tp = int(pred[y == 1].sum())
    fp = int(pred[y == 0].sum())
    fn = int(y.sum()) - tp
    tn = len(y) - tp - fp - fn
    return dict(n=len(y), tp=tp, fp=fp, fn=fn, tn=tn,
                recall=tp/(tp+fn) if tp+fn else None, fpr=fp/(fp+tn) if fp+tn else None,
                f1=2*tp/(2*tp+fp+fn) if tp+fn else None)


def parameter_data():
    file = ROOT / "data/raw/http_params.csv"
    if hashlib.sha256(file.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected HTTP corpus")
    data = pd.read_csv(file, keep_default_na=False)
    added = set(pd.concat(zen["sources"]()).text.map(group_key))
    train = ROOT / "data/processed/v7/train.csv"
    if hashlib.sha256(train.read_bytes()).hexdigest() != json.loads(
            (ROOT / "reports/v7_split.json").read_text())["train_sha256"]:
        raise ValueError("Training split changed")
    added.update(pd.read_csv(train, keep_default_na=False).Sentence.map(group_key))
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("SELECT COUNT(*) FROM prior").fetchone()[0] != 2715700:
            raise ValueError("Prior inventory changed")
        subset, stats = filter_data(data, db, added)
    print(stats, flush=True)
    subset = subset.sort_values("payload", key=lambda s: s.str.len(), kind="stable")
    return subset, stats


def main(wait):
    torch.set_num_threads(2)
    subset, stats = parameter_data()
    y, novel = subset.y.to_numpy(), subset.novel.to_numpy()
    report = dict(sha256=SHA, filtering=stats, threshold=.5, runs={})
    for seed in (42, 43, 44):
        for version in ("v6", "v7"):
            net, vocab = checkpoint(f"expanded_{seed}", wait, version)
            scores = predict(net, [encode(s, vocab) for s in subset.payload])[0].numpy()
            key = f"{version}_{seed}"
            report["runs"][key] = dict(unseen_keys=metrics(y, scores),
                                       unseen_shapes=metrics(y[novel], scores[novel]))
            print(key, report["runs"][key]["unseen_keys"], flush=True)
    (ROOT / "reports/http_params.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", type=int, default=0)
    main(parser.parse_args().wait)
