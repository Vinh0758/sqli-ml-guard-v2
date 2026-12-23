"""Rebuild aligned contextual scores. Keep request contents and keys out of outputs."""
from contextlib import closing
from functools import lru_cache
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
old = runpy.run_path(str(ROOT / "scripts/151_evaluate_v23.py"))
v, prep = old["v"], old["prep"]
micro = prep["micro"]
prior = micro["prior"]
from sqliguard.dataio import group_key
from sqliguard.field_context import with_context

OUT = ROOT / "data/processed/v25"
SHA = "1ce4427d784035bae931685958f7ee6f3457c0b8273ea0b53148bb13c9148f04"


def training(extra):
    path = ROOT / "data/raw/vyy_train.parquet"
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected dataset-v2 train")
    frame = pd.read_parquet(path)
    eligible = old["old"]["wamm"]["external"]["eligible"](frame)
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        @lru_cache(maxsize=100000)
        def seen(k):
            digest = prior["digest"](k)
            return digest.hex() in extra or db.execute(
                "SELECT 1 FROM prior WHERE k=?", (digest,)).fetchone() is not None

        rows, counts = micro["collect"](eligible, seen)
    counts["file_rows"] = len(frame)
    print(counts, flush=True)
    return rows, counts


def cache(name, rows, bundle, mono):
    texts = [t for fields, _ in rows for t in fields]
    roles = np.array([t.role for t in texts])
    locations = np.array([t.location for t in texts])
    starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
    y = np.array([y for _, y in rows])
    cnn, lr = v["ev"]["v8"]["score"](list(map(str, texts)), bundle)
    margin = prep["sel"]["base"]["design"](dict(cnn=cnn, lr=lr), mono)[:, 0]
    groups = [json.dumps(sorted(prior["shape"](group_key(t)) for t in a)) for a, _ in rows]
    ids = np.unique(groups, return_inverse=True)[1]
    split = np.array([int.from_bytes(hashlib.sha256(("42/"+g).encode()).digest()[:4], "big")%5
                      for g in groups])
    a = np.maximum.reduceat(margin, starts) >= 0
    stat = dict(n=len(rows), positive=int(y.sum()), fields=len(texts), groups=len(set(groups)),
                known=int((roles != "other").sum()), json=int((locations == "json").sum()))
    print(name, stat, flush=True)
    if name not in ("train", "dev"):
        ref = json.loads((ROOT / "reports/v24_http.json").read_text())[name]["v13"]
        for label, key in ((1, "recall"), (0, "fpr")):
            if (y == label).any() and (int(a[y == label].sum()), int((y == label).sum())) != (
                    ref[key]["count"], ref[key]["n"]):
                raise ValueError(f"V13 mismatch on {name}")
    np.savez(OUT / f"{name}.npz", roles=roles, locations=locations, starts=starts, y=y,
             margin=margin, ids=ids, split=split)
    return stat


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True, parents=True)
    bundle = v["ev"]["v8"]["models"]()
    mono = joblib.load(v["MODEL"])
    if bundle[-1] != prep["sel"]["base"]["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    extra = set(prep["survey"]["ecml"]["index"]["INDEX"].read_text().splitlines())
    report = {}
    with with_context():
        for name, rows in old["sources"]():
            report[name] = cache(name, rows, bundle, mono)
            extra.update(prior["digest"](group_key(t)).hex() for a, _ in rows for t in a)
        rows, counts = training(extra)
        report["filter"] = counts
        report["train"] = cache("train", rows, bundle, mono)
    (ROOT / "reports/v25_inventory.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
