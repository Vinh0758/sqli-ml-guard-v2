"""Offline request survey. Never assign a request label to individual fields."""
import base64
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

import joblib
import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
e = runpy.run_path(str(ROOT / "scripts/122_evaluate_v13.py"))
dev, prior, v = e["wp"]["dev"], e["prior"], e["v"]
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_CHARS, MAX_FIELDS


def collect(frame, seen):
    counts = Counter(raw=len(frame))
    groups = {}
    for row in frame.itertuples(index=False):
        if (row.family, row.label) not in {("sqli", 1), ("benign", 0)}:
            continue
        counts[row.family] += 1
        if row.source == "ai-waf-dataset":
            counts["previous_source"] += 1
            continue
        try:
            fields = dev["http"]["http"]["fields"](base64.b64decode(row.raw_bytes_b64, validate=True).decode())
        except (ValueError, IndexError, RecursionError):
            fields = []
        key = tuple(sorted(map(group_key, fields)))
        if not key or not all(key) or len(key) > MAX_FIELDS or any(len(t) > MAX_CHARS for t in fields):
            counts["out_of_scope"] += 1
        elif any(seen(k) for k in key):
            counts["overlap_rows"] += 1
        elif key not in groups:
            groups[key] = (fields, row.label)
        elif groups[key][1] != row.label:
            groups[key] = ([], -1)
    counts["mixed_groups"] = sum(y < 0 for _, y in groups.values())
    keep = [(a, y) for a, y in groups.values() if y >= 0]
    counts.update("kept_sqli" if y else "kept_benign" for _, y in keep)
    return keep, counts


def screening():
    extra = dev["exclude"]()
    with np.load(v["train"]["DATA"] / "v10/dev.npz") as p:
        used = set(p["keys"])
    for _, _, rows in e["surveys"]():
        extra.update(group_key(a[0]) for a, _ in rows)
    for a, _ in e["wp"]["screened"]()[2]:
        extra.update(map(group_key, a))
    paths = [e["RAW"] / f"micro_val{i}.parquet" for i in range(2)]
    frame = pd.concat([pd.read_parquet(p) for p in paths])
    if len(frame) != 120000:
        raise ValueError("Incomplete validation split")
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        rows, counts = collect(frame, lambda k: k in extra or prior["digest"](k).hex() in used
            or db.execute("SELECT 1 FROM prior WHERE k=?", (prior["digest"](k),)).fetchone())
    return extra, used, paths, rows, counts


def evaluate(rows, report):
    if rows:
        bundle = e["ev"]["v8"]["models"]()
        config = json.loads((ROOT / "reports/v13_selection.json").read_text())
        if config["hashes"] != bundle[-1]:
            raise ValueError("Model mismatch")
        rule = config["selected"]
        cnn, lr = e["ev"]["v8"]["score"]([t for a, _ in rows for t in a], bundle)
        x = v["inputs"](dict(cnn=cnn, lr=lr))
        score = v["blend"](x, joblib.load(v["MODEL"]).decision_function(x), rule["alpha"])
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        pred = np.maximum.reduceat(score, starts) >= rule["cutoff"]
        groups = [json.dumps(sorted(prior["shape"](group_key(t)) for t in a)) for a, _ in rows]
        report["v13"] = e["ev"]["metrics"](np.array([y for _, y in rows]), pred.astype(float),
            np.unique(groups, return_inverse=True)[1])


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    _, _, paths, rows, counts = screening()
    print(counts, flush=True)
    report = dict(counts=counts, sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    evaluate(rows, report)
    (ROOT / "reports/micro_validation.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
