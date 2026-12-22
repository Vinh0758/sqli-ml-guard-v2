"""Exploratory evaluation only. Never read frozen, retrain or change thresholds."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import joblib
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.charcnn import encode, load_checkpoint, predict
from sqliguard.dataio import group_key, read_kaggle
from sqliguard.evaluation import grouped
from sqliguard.split import split_kaggle

RAW = ROOT / "data/raw"
CATEGORIES = ("babies_toys", "electronic", "fashion", "health_beauty", "home_lifestyle")


def infer(df, lr, svm, cnn, vocab):
    output = []
    for i in range(0, len(df), 512):
        texts = df.s.iloc[i:i+512].tolist()
        scores = lr.predict_proba(texts)[:, 1]
        deep = predict(cnn, [encode(s, vocab) for s in texts])[0].numpy() >= .5
        route = (scores >= .2) & (scores <= .8)
        output.append(np.column_stack((scores >= .5, svm.predict(texts), deep,
                                       np.where(route, deep, scores >= .5))))
    return dict(zip(["lr", "svm", "cnn", "cascade"], np.vstack(output).astype(int).T))


def main():
    torch.set_num_threads(2)
    audit = runpy.run_path(str(ROOT / "scripts/13_external_audit.py"))
    models = [ROOT / "models" / f"kaggle_{n}" for n in ("lr.joblib", "svm.joblib", "charcnn.pt")]
    lr, svm = [joblib.load(path) for path in models[:2]]
    cnn, vocab = load_checkpoint(models[2])
    known = set(read_kaggle(RAW / "sqli.csv").Sentence.map(group_key))
    data = {"usage": "exploratory", "seed": 42, "repeats": 2000, "bands": [.2, .8],
            "threshold": .5, "sources": {}}

    def read(path):
        return pd.read_csv(ROOT / "data" / path, keep_default_na=False, dtype={"Sentence": str})

    val = read("processed/kaggle_val.csv")
    parts, _ = split_kaggle(read("interim/kaggle_clean.csv"))
    for name, part in parts.items():
        pd.testing.assert_frame_equal(part.reset_index(drop=True), read(f"processed/kaggle_{name}.csv"))
    val = val.rename(columns={"Sentence": "s"})
    val["key"] = val.s.map(group_key)

    def evaluate(name, df, y=None, raw_rows=None):
        print(name, len(df), flush=True)
        predictions = infer(df, lr, svm, cnn, vocab)
        result = dict(rows=len(df), groups=df.key.nunique(),
                      alerts={k: int(v.sum()) for k, v in predictions.items()})
        if raw_rows is not None:
            result["before_filter"] = raw_rows
        if y is not None:
            result["positive"] = int(y.sum())
            result["negative"] = len(y)-int(y.sum())
            result["metrics"] = grouped(y, predictions, df.key)
        data["sources"][name] = result
        return predictions

    evaluate("kaggle_val", val, val.Label)
    logs = audit["logs"](RAW/"zenodo_17178461.zip", {"alerts_transactions": 0})
    z, _ = audit["candidates"](logs, known)
    zp = evaluate("zenodo", z)
    manual = read("interim/zenodo_manual.csv").set_index("id").decision
    review = z.norm.map(lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]).map(manual)
    if review.notna().sum() != len(manual):
        raise ValueError("Zenodo review changed")
    data["manual"] = {label: {"rows": int((review == label).sum()),
                              "alerts": {k: int(p[(review == label).to_numpy()].sum())
                                         for k, p in zp.items()}}
                      for label in ("sqli", "other", "unsure", "")}
    known.update(z.key)
    files = [RAW/f"lazada_{category}.json" for category in CATEGORIES]
    for category, path in zip(CATEGORIES, files):
        items = json.loads(path.read_text("utf8"))
        values = [r["comment"] for item in items for r in item["reviews"]]
        frame, _ = audit["candidates"](values, known)
        evaluate(category, frame, raw_rows=len(values))
        known.update(frame.key)
    d = read("interim/mendeley_candidates.csv").rename(columns={"Sentence": "s"})
    d["key"] = d.s.map(group_key)
    keep = d.s.str.len().between(1, 1000)
    data["excluded_mendeley"] = dict(length=int((~keep).sum()),
                                       overlap=int((keep & d.key.isin(known)).sum()))
    d = d[keep & ~d.key.isin(known)].reset_index(drop=True)
    y = d.source_label.map({"Normal": 0, "Malicious": 1})
    if y.isna().any() or y.groupby(d.key).nunique().max() != 1:
        raise ValueError("Ambiguous source labels")
    pred = evaluate("mendeley_source", d, y)
    sql = d.s.str.match(r"(?i)^select\b")
    data["normal_subsets"] = {}
    for name, mask in [("select", sql), ("remaining", ~sql)]:
        subset = ((y == 0) & mask).to_numpy()
        data["normal_subsets"][name] = dict(rows=int(subset.sum()),
            alerts={k: int(p[subset].sum()) for k, p in pred.items()})
    data["sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in models+files+[RAW/"sqli.csv", RAW/"zenodo_17178461.zip",
                           ROOT/"data/interim/mendeley_candidates.csv"]}
    out = ROOT / "reports/expanded_v1.json"
    out.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", "utf8")


if __name__ == "__main__":
    main()
