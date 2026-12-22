"""Independent dataset survey on complete statements. Never execute SQL."""
import hashlib
import json
from pathlib import Path
import runpy
from zipfile import ZipFile

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
pilot = runpy.run_path(str(ROOT / "scripts/94_compare_architectures.py"))
from sqliguard.charcnn import encode, predict
from sqliguard.dataio import group_key

MD5 = "7fe0fd69a3cde9b57bc4f1e2d19260f8"


def sample():
    rng = np.random.default_rng(42)
    parts = []
    with ZipFile(ROOT / "data/raw/superviz25.zip") as archive:
        with archive.open("dataset.csv") as stream:
            if hashlib.file_digest(stream, "md5").hexdigest() != MD5:
                raise ValueError("Unexpected SuperviZ25 file")
        with archive.open("dataset.csv") as stream:
            for frame in pd.read_csv(stream, chunksize=50000, keep_default_na=False,
                                     usecols=["full_query", "label", "split", "attack_status"]):
                parts.append(frame.loc[(frame.split == "test") & (rng.random(len(frame)) < .02)].copy())
    return pd.concat(parts, ignore_index=True)


def filter_groups(data, prior, shape):
    data = data.copy()
    data["key"] = data.full_query.map(group_key)
    data["template"] = data.key.map(shape)
    known = set(prior)
    templates = set(map(shape, known))
    mixed = data.groupby("key").label.transform("nunique").gt(1)
    valid = data.full_query.str.len().between(1, 1000) & data.key.ne("")
    selected = data[valid & ~mixed & ~data.key.isin(known) & ~data.template.isin(templates)]
    unique = selected.drop_duplicates("key")
    stats = dict(sample=len(data), invalid=int((~valid).sum()), mixed_rows=int(mixed.sum()),
                 key_overlap=int(data.key.isin(known).sum()), shape_overlap=int(data.template.isin(templates).sum()),
                 before_dedup=len(selected), retained=len(unique), templates=unique.template.nunique())
    return unique, stats


def main():
    torch.set_num_threads(2)
    nets, vocab = pilot["models"]()
    shape = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))["shape"]
    prior = set()
    for file in ("processed/v6/train.csv", "processed/kaggle_val.csv",
                 "processed/v2/rb_dev.csv", "interim/mendeley_candidates.csv"):
        prior.update(pd.read_csv(ROOT / "data" / file, keep_default_na=False,
                                 usecols=["Sentence"]).Sentence.map(group_key))
    data, stats = filter_groups(sample(), prior, shape)
    data = data.sort_values("full_query", key=lambda s: s.str.len(), kind="stable")
    y = data.label.to_numpy()
    if set(y) != {0, 1}:
        raise ValueError("Both labels required")
    print(stats, flush=True)
    report = dict(source="https://zenodo.org/records/17086037", md5=MD5, seed=42, fraction=.02,
                  threshold=.5, filtering=stats, counts=data.label.value_counts().to_dict(), models={})
    inputs = [encode(s, vocab) for s in data.full_query]
    checkpoint = runpy.run_path(str(ROOT / "scripts/87_evaluate_v5.py"))["checkpoint"]
    candidates = [(name, net, vocab) for name, net in nets.items()]
    for seed in (42, 43, 44):
        candidates.append((f"v6_{seed}", *checkpoint(f"expanded_{seed}", 0, "v6")))
    for name, net, dictionary in candidates:
        if dictionary != vocab:
            vocab = dictionary
            inputs = [encode(s, vocab) for s in data.full_query]
        flagged = predict(net, inputs)[0].numpy() >= .5
        tp = int(flagged[y == 1].sum())
        fp = int(flagged[y == 0].sum())
        fn = int(y.sum()) - tp
        report["models"][name] = dict(tp=tp, fp=fp, fn=fn, tn=int((y == 0).sum())-fp,
                                      f1=2*tp/(2*tp+fp+fn), recall=tp/(tp+fn), fpr=fp/int((y == 0).sum()))
        print(name, report["models"][name], flush=True)
    (ROOT / "reports/superviz_survey.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
