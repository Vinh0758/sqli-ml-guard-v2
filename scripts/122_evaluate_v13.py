"""Historical comparison and external benign-text surveys. No traffic replay."""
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
v = runpy.run_path(str(ROOT / "scripts/121_train_v13.py"))
wp = runpy.run_path(str(ROOT / "scripts/119_modsec_wp.py"))
ev, prior = v["ev"], wp["prior"]
from sqliguard.dataio import group_key
from sqliguard.http_priority import queues

RAW = ROOT / "data/raw"
FILES = {
    "viquad.parquet": "6e68a0c8fb6fa3c7f89e5b3825e3b3e96fd66913db89a9bdfcaf8fa2b5469e19",
    "banking77.csv": "d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d",
}


def surveys():
    extra = wp["dev"]["exclude"]()
    with np.load(v["train"]["DATA"] / "v10/dev.npz") as p:
        used = set(p["keys"])
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        for name, digest in FILES.items():
            path = RAW / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("Source mismatch")
            series = (pd.read_parquet(path, columns=["question"]).question if name.endswith("parquet")
                      else pd.read_csv(path, keep_default_na=False).text)
            unique = {}
            for text in series.dropna():
                key = group_key(text)
                if not key or key in extra or prior["digest"](key).hex() in used:
                    continue
                if not db.execute("SELECT 1 FROM prior WHERE k=?", (prior["digest"](key),)).fetchone():
                    unique.setdefault(key, text)
            extra.update(unique)
            yield name, len(series), [([t], 0) for t in unique.values()]


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    model = joblib.load(v["MODEL"])
    old, new = [json.loads((ROOT / f"reports/v{i}_selection.json").read_text()) for i in (10, 13)]
    rule = new["selected"]
    results = {}

    def compare(name, d):
        if old["hashes"] != new["hashes"] or d["hashes"].tolist() != new["hashes"]:
            raise ValueError("Base weights changed")
        x = v["inputs"](d)
        score = v["blend"](x, model.decision_function(x), rule["alpha"])
        pred = np.maximum.reduceat(score, d["starts"]) >= rule["cutoff"]
        high = queues(d["cnn"], d["lr"], old["selected"], d["starts"])[0]
        results[name] = {k: ev["metrics"](d["y"], a, d["ids"])
                         for k, a in (("v10", high.mean(0)), ("v13", pred.astype(float)))}
        print(name, int(pred.sum()), len(pred), flush=True)

    for name in ("http", "params", "kaggle", "rb", "mendeley"):
        with np.load(v["train"]["DATA"] / f"v11/{name}.npz") as d:
            compare(name, d)
    bundle = ev["v8"]["models"]()

    def external(name, rows):
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        cnn, lr = ev["v8"]["score"]([t for a, _ in rows for t in a], bundle)
        templates = [json.dumps(sorted(prior["shape"](group_key(t)) for t in a)) for a, _ in rows]
        compare(name, dict(cnn=cnn, lr=lr, starts=starts, y=np.array([y for _, y in rows]),
                           ids=np.unique(templates, return_inverse=True)[1], hashes=np.array(bundle[-1])))

    for name, n, rows in surveys():
        external(name, rows)
        results[name]["raw"] = n
    external("modsec", wp["screened"]()[2])
    (ROOT / "reports/v13_evaluation.json").write_text(json.dumps(results, indent=2)+"\n")


if __name__ == "__main__":
    main()
