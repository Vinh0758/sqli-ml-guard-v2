"""Compare V34/V35 on old surveys and unseen URL values. No network requests."""
from contextlib import closing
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
train = runpy.run_path(str(ROOT / "scripts/183_train_v35.py"))
old = runpy.run_path(str(ROOT / "scripts/174_clinc_v31.py"))
from sqliguard.dataio import group_key

RAW = ROOT / "data/raw"


def compare(x, y, models):
    a, b = [m.predict_proba(x)[:, 1] >= t for m, t in models]
    out = {}
    for code in (0, 1):
        mask = y == code
        out[str(code)] = dict(n=int(mask.sum()), v34=int(a[mask].sum()), v35=int(b[mask].sum()),
                              added=int((mask & b & ~a).sum()), removed=int((mask & a & ~b).sum()))
    return out


def surveys(after=None):
    extra = old["prior_keys"](RAW)
    prior = old["prior"]
    digest = lambda t: prior["digest"](group_key(t)).hex()
    for part in json.loads((RAW / "clinc150.json").read_text(encoding="utf8")).values():
        extra.update(digest(t) for t, _ in part)
    with ZipFile(RAW / "golang33.zip") as archive:
        for u in pd.read_csv(archive.open("modsec_audit.csv"), usecols=["uri"]).uri.dropna():
            extra.update(digest(t) for t in old["url"]["values"](u))
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        def seen(k):
            d = prior["digest"](k)
            return d.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (d,)).fetchone() is not None

        for name, sha in (("mwad", "cdcaa60587a707b16023471d500c99dd2efb82e4ccfa69ad7ae36e844809a743"),
                          ("aiwaf", "3746c9d269042474fa75bf466480b9b91ea813ce34344ba4e1a7b81d595f11f0")):
            path = RAW / f"{name}35.csv"
            if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                raise ValueError("Unexpected input")
            if name == "mwad":
                frame = pd.read_csv(path).rename(columns={"URI": "url"})
            else:
                frame = pd.read_csv(path, usecols=["classification", "url"])
                frame = frame.loc[frame.classification == "normal"].assign(label=0)
            rows, counts = old["url"]["collect"](frame, seen)
            extra.update(digest(t) for u in frame.url for t in old["url"]["values"](u))
            yield name, rows, dict(sha256=sha, eligible=len(frame), filters=counts, kept=len(rows))
        if after is not None:
            yield from after(seen)


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    models = []
    for version, path in (("v34", train["base"]["PATH"]), ("v35", train["PATH"])):
        cfg = json.loads((ROOT / f"reports/{version}_training.json").read_text())
        model = train["base"]["audit"]["v"]["read_model"](path, cfg["sha256"])
        models.append((model, cfg["trials"][cfg["selected"]]["threshold"]))
    out = dict(sources={}, new={})
    for name, ref in json.loads((ROOT / "reports/v34_results.json").read_text()).items():
        with np.load(train["base"]["DATA"] / f"{name}.npz") as d:
            row = compare(d["x"], d["y"], models)
        if any(row[k]["v34"] != ref[m]["v34"] for k, m in (("1", "tp"), ("0", "fp"))):
            raise ValueError("Baseline changed")
        out["sources"][name] = row
        print(name, row["1"]["v35"], row["0"]["v35"], flush=True)
    margin = old["v"]["prev"]["bench"]["load"]()
    _, svm = old["cache"]["models"]()
    for name, rows, info in surveys():
        if rows:
            texts = [t for fields, _ in rows for t in fields]
            starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
            scores = np.column_stack([margin(i, texts) for i in range(5)] + [svm.decision_function(texts)])
            x = np.maximum.reduceat(scores, starts, axis=0)
            info["codes"] = compare(x, np.array([label for _, label in rows]), models)
        out["new"][name] = info
        print(name, info, flush=True)
    (ROOT / "reports/v35_results.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
