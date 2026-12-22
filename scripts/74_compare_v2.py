"""Evaluate each checkpoint once per source. Report counts for unlabeled traffic."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

import joblib
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from sqliguard.charcnn import load_checkpoint, encode, predict
from sqliguard.dataio import group_key
from sqliguard.evaluation import grouped

RAW = ROOT/"data/raw"
PREP = ROOT/"data/processed"
CACHE = PREP/"v2"
MODELS = ROOT/"models"
NAMES = ["lr","svm","cnn","cascade"]


def read(path):
    return pd.read_csv(path,keep_default_na=False,dtype={"Sentence":str})


def sources():
    yield "kaggle", read(PREP/"kaggle_val.csv")
    yield "rb", read(CACHE/"rb_dev.csv")
    yield "wiki", read(CACHE/"wiki_survey.csv")
    audit = runpy.run_path(str(ROOT/"scripts/13_external_audit.py"))
    v1 = runpy.run_path(str(ROOT/"scripts/65_evaluate_sources.py"))
    known = set(audit["read_kaggle"](RAW/"sqli.csv").Sentence.map(group_key))
    z,_ = audit["candidates"](audit["logs"](RAW/"zenodo_17178461.zip",
                                           {"alerts_transactions":0}),known)
    known.update(z.key)
    yield "zenodo", z.rename(columns={"s":"Sentence"})
    parts = []
    for category in v1["CATEGORIES"]:
        items = json.loads((RAW/f"lazada_{category}.json").read_text("utf8"))
        comments = [r["comment"] for item in items for r in item["reviews"]]
        block,_ = audit["candidates"](comments,known)
        parts.append(block)
        known.update(block.key)
    yield "lazada", pd.concat(parts,ignore_index=True).rename(columns={"s":"Sentence"})
    d = read(ROOT/"data/interim/mendeley_candidates.csv")
    d = d[d.Sentence.str.len().between(1,1000) & ~d.Sentence.map(group_key).isin(known)].copy()
    d["Label"] = d.source_label.map({"Normal":0,"Malicious":1})
    yield "mendeley",d


def classify(texts,lr,svm,cnn,vocab):
    # Both training pipelines fit the same TF-IDF representation.
    if lr[0].vocabulary_ != svm[0].vocabulary_ or not np.array_equal(lr[0].idf_,svm[0].idf_):
        raise ValueError("Vectorizers differ")
    order = np.argsort([len(s) for s in texts],kind="stable")
    out = np.empty((len(texts),4),dtype=np.int8)
    for i in range(0,len(order),1024):
        idx = order[i:i+1024]
        batch = [texts[j] for j in idx]
        x = lr[0].transform(batch)
        prob = lr[1].predict_proba(x)[:,1]
        deep = predict(cnn,[encode(s,vocab) for s in batch])[0].numpy() >= .5
        out[idx] = np.column_stack([prob>=.5, svm[1].predict(x),deep,
                                    np.where((prob>=.2)&(prob<=.8),deep,prob>=.5)])
    return out


def main(version):
    torch.set_num_threads(2)
    split = runpy.run_path(str(ROOT/"scripts/72_split_v2.py"))
    folder = MODELS if version == "v1" else MODELS/"v2"
    prefix = "kaggle_" if version=="v1" else ""
    paths = [folder/(prefix+n) for n in ["lr.joblib","svm.joblib","charcnn.pt"]]
    lr,svm = [joblib.load(p) for p in paths[:2]]
    cnn,vocab = load_checkpoint(paths[2])
    report = {"sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
              "version":version, "seed":42, "bootstrap":2000, "sources":{}}
    train = read(CACHE/"train.csv")
    known = set(train.Sentence.map(group_key))
    shapes = set(train[train.source.eq("rbsqli")].Sentence.map(group_key).map(split["shape"]))
    old = json.loads((ROOT/"reports/expanded_v1.json").read_text())["sources"]
    for name,d in sources():
        print(version,name,len(d),flush=True)
        texts = d.Sentence.tolist()
        keys = d.Sentence.map(group_key)
        if known.intersection(keys):
            raise ValueError(f"Overlap in {name}")
        known.update(keys)
        groups = keys.map(split["shape"]) if name=="rb" else keys
        if name=="rb" and shapes.intersection(groups):
            raise ValueError("Rb template overlap")
        pred = classify(texts,lr,svm,cnn,vocab)
        alerts = dict(zip(NAMES,pred.sum(0).tolist()))
        if version=="v1" and name not in ("wiki","rb"):
            aliases = {"kaggle":["kaggle_val"],"mendeley":["mendeley_source"],
                       "lazada":["babies_toys","electronic","fashion","health_beauty","home_lifestyle"]}
            baseline = aliases.get(name,[name])
            if any(alerts[k] != sum(old[n]["alerts"][k] for n in baseline) for k in NAMES):
                raise ValueError("V1 counts changed")
        stats = dict(rows=len(d),groups=groups.nunique(),alerts=alerts)
        if "Label" in d:
            y = d.Label.to_numpy()
            stats["metrics"] = grouped(y,dict(zip(NAMES,pred.T)),groups)
            stats["positive"] = int(y.sum())
            digest = hashlib.sha256(pd.util.hash_pandas_object(
                d[["Sentence","Label"]],index=False).values.tobytes()).hexdigest()
            if version == "v1":
                np.savez(CACHE/f"{name}_paired.npz",pred=pred,digest=digest)
            else:
                with np.load(CACHE/f"{name}_paired.npz") as cache:
                    if digest != str(cache["digest"]):
                        raise ValueError("Unmatched pairs")
                    both = dict(zip(NAMES,cache["pred"].T))
                    both.update(dict(zip(["new_"+k for k in NAMES],pred.T)))
                    stats["changes"] = grouped(y,both,groups).get("paired_changes")
        report["sources"][name] = stats
    report["total"] = sum(s["rows"] for s in report["sources"].values())
    (ROOT/f"reports/comparison_{version}.json").write_text(json.dumps(report,indent=2,
                                                         allow_nan=False)+"\n","utf8")


if __name__ == "__main__":
    for version in ("v1","v2"):
        main(version)
