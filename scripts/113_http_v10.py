"""Screen MicroData training requests against the existing inventory. No replay."""
import base64
from collections import Counter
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
http = runpy.run_path(str(ROOT / "scripts/96_http_sources.py"))
v8 = runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
params = runpy.run_path(str(ROOT / "scripts/104_http_params.py"))
prior = params["prior"]
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_FIELDS

RAW = ROOT / "data/raw"


def exclude():
    from urllib.parse import parse_qsl
    extra = set(pd.concat(params["zen"]["sources"]()).text.map(group_key))
    extra.update(pd.read_csv(RAW / "http_params.csv", keep_default_na=False).payload.map(group_key))
    for url in pd.read_parquet(RAW / "waf_v2_eval.parquet", columns=["url"]).url.dropna():
        try:
            extra.update(group_key(v) for _, v in parse_qsl(url.partition("?")[2], max_num_fields=MAX_FIELDS))
        except ValueError:
            continue
    return extra


def collect(seen):
    groups, counts, hashes = {}, Counter(), {}
    for i in range(6):
        file = RAW / f"micro_train{i}.parquet"
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        frame = pd.read_parquet(file)
        counts["raw"] += len(frame)
        for row in frame[frame.family.isin(["sqli", "benign"])].itertuples(index=False):
            if row.source == "ai-waf-dataset" or row.label != int(row.family == "sqli"):
                continue
            try:
                fields = http["http"]["fields"](base64.b64decode(row.raw_bytes_b64, validate=True).decode())
            except (ValueError, IndexError, RecursionError):
                continue
            # Avoid assigning a request label to multiple independent values.
            if len(fields) != 1:
                continue
            key = group_key(fields[0])
            if not key or seen(key):
                continue
            if key not in groups:
                groups[key] = (fields[0], row.label)
            elif groups[key][1] != row.label:
                groups[key] = ("", -1)
    counts["mixed"] = sum(y < 0 for _, y in groups.values())
    return [(s, y) for s, y in groups.values() if y >= 0], counts, hashes


def development():
    extra = exclude()
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("SELECT COUNT(*) FROM prior").fetchone()[0] != 2715700:
            raise ValueError("Prior index changed")
        rows, counts, hashes = collect(lambda k: k in extra or db.execute(
            "SELECT 1 FROM prior WHERE k=?", (prior["digest"](k),)).fetchone())
    return rows, counts, hashes


def main():
    torch.set_num_threads(2)
    rows, counts, hashes = development()
    texts = [s for s, _ in rows]
    y = np.array([label for _, label in rows])
    counts.update(positive=int(y.sum()), negative=int((y == 0).sum()))
    print(counts, flush=True)
    bundle = v8["models"]()
    cnn, lr = v8["score"](texts, bundle)
    out = ROOT / "data/processed/v10"
    out.mkdir(exist_ok=True, parents=True)
    keys = [prior["digest"](group_key(s)).hex() for s in texts]
    np.savez(out / "dev.npz", cnn=cnn, lr=lr, y=y, keys=keys, hashes=bundle[-1])
    (ROOT / "reports/v10_http_dev.json").write_text(json.dumps(dict(
        counts=counts, sha256=hashes), indent=2)+"\n")


if __name__ == "__main__":
    main()
