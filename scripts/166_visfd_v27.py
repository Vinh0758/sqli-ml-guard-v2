"""Aggregate alerts on unseen Vietnamese phone comments."""
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
from zipfile import ZipFile

import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
bench = runpy.run_path(str(ROOT / "scripts/164_benchmark_v27.py"))
cache = bench["cache"]
prior = cache["prior"]
from sqliguard.dataio import group_key
from sqliguard.lazy_review import route


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    path = ROOT / "data/raw/visfd.zip"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != "d3c068814d23b11473c6bf774a81ffe1916b304501ac10e0c99fcd15f11a16a8":
        raise ValueError("Unexpected UIT-ViSFD archive")
    with ZipFile(path) as archive:
        series = pd.read_csv(archive.open("Test.csv"))["comment"]
    unique, keep = screen(series)
    texts = list(keep.values())
    margin = bench["load"]()
    model, threshold = bench["config"]()
    x = np.column_stack([margin(i, texts) for i in range(5)])
    result = np.array([route(row.__getitem__, model, threshold) for row in x])
    out = dict(sha256=sha, rows=len(series), unique=len(unique), screened=len(texts),
               primary=int(sum(result == 1)), additional=int(sum(result == 2)),
               unanimous=int((x >= 0).all(1).sum()), alert_rate=float((result > 0).mean()))
    print(out)
    (ROOT / "reports/v27_visfd.json").write_text(json.dumps(out, indent=2)+"\n")


def screen(series, *, observe=None):
    unique = {}
    for t in series.dropna():
        if group_key(t):
            unique.setdefault(group_key(t), t)
    index = bench["prep"]["survey"]["ecml"]["index"]["INDEX"]
    extra = set(index.read_text().splitlines())
    db = sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)
    keep = {}
    for k, t in unique.items():
        d = prior["digest"](k)
        if d.hex() not in extra and not db.execute("SELECT 1 FROM prior WHERE k=?", (d,)).fetchone():
            keep[k] = t
    db.close()
    for name, rows in cache["datasets"]():
        if observe is not None:
            observe(name, rows)
        for fields, _ in rows:
            for t in fields:
                keep.pop(group_key(t), None)
        print(name, len(keep), flush=True)
    return unique, keep


if __name__ == "__main__":
    main()
