"""Prepare previously unseen normal query requests for V9 selection only."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
from urllib.parse import parse_qsl

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
prep = runpy.run_path(str(ROOT / "scripts/109_v9_scores.py"))
params = runpy.run_path(str(ROOT / "scripts/104_http_params.py"))
from sqliguard.field_context import tagged
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_FIELDS, MAX_CHARS

SHA = "911faa18eae10ce81b25e92ac947aed39eeb697ef6137c67700270143780c47f"


def clean(urls, seen):
    groups = {}
    for url in urls:
        if not isinstance(url, str):
            continue
        try:
            values = [tagged(k, v) for k, v in parse_qsl(url.partition("?")[2], max_num_fields=MAX_FIELDS) if v]
        except ValueError:
            continue
        if not values or any(len(s) > MAX_CHARS for s in values):
            continue
        keys = tuple(sorted(map(group_key, values)))
        if all(keys) and not any(seen(k) for k in keys):
            groups.setdefault(keys, values)
    return list(groups.values())


def development():
    path = ROOT / "data/raw/waf_v2_eval.parquet"
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Different WAF evaluation file")
    frame = pd.read_parquet(path, columns=["label", "url"])
    normal = frame.loc[frame.label.eq("normal"), "url"]
    added = set(pd.concat(params["zen"]["sources"]()).text.map(group_key))
    added.update(pd.read_csv(ROOT / "data/raw/http_params.csv", keep_default_na=False).payload.map(group_key))
    prior = params["prior"]
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("SELECT COUNT(*) FROM prior").fetchone()[0] != 2715700:
            raise ValueError("Rebuild prior index")
        rows = clean(normal, lambda k: k in added or db.execute(
            "SELECT 1 FROM prior WHERE k=?", (prior["digest"](k),)).fetchone())
    return rows, len(frame), len(normal)


def main():
    torch.set_num_threads(2)
    rows, raw, n_normal = development()
    print(raw, n_normal, len(rows), flush=True)
    if not rows:
        raise ValueError("No eligible requests")
    bundle = prep["v8"]["models"]()
    cnn, lr = prep["v8"]["score"]([s for values in rows for s in values], bundle)
    starts = np.cumsum([0] + [len(values) for values in rows[:-1]])
    prep["OUT"].mkdir(parents=True, exist_ok=True)
    np.savez(prep["OUT"] / "http.npz", starts=starts, cnn=cnn, lr=lr, hashes=bundle[-1])
    stats = dict(sha256=SHA, raw=raw, normal=n_normal, retained=len(rows), fields=len(lr))
    (ROOT / "reports/v9_http_dev.json").write_text(json.dumps(stats, indent=2)+"\n")


if __name__ == "__main__":
    main()
