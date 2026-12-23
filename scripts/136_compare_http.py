"""Survey locked review queues. Keep V13 as primary."""
import base64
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
sel = runpy.run_path(str(ROOT / "scripts/133_select_v17.py"))
ecml = runpy.run_path(str(ROOT / "scripts/129_ecml_survey.py"))
micro = ecml["micro"]
v = sel["v"]
from sqliguard.dataio import group_key


def new_rows(old):
    source = ROOT / "data/raw/vyy_test.parquet"
    if hashlib.sha256(source.read_bytes()).hexdigest() != "79fd777f720d68028eb57be6cd5c0bfc60b2e9ea22cfa6fb5a080d9641d2ab23":
        raise ValueError("Unexpected test file")
    d = pd.read_parquet(source)
    pos = d.label.eq("anomalous") & d.attack_type.isin(["SQL Injection", "SQL_Injection"])
    neg = d.label.eq("normal") & d.attack_type.isna()
    frame = pd.DataFrame(dict(label=pos.astype(int), family=np.where(pos, "sqli", "benign"),
        source="vyy", raw_bytes_b64=d.raw_request.map(lambda s: base64.b64encode(s.encode()))))
    extra = set(ecml["index"]["INDEX"].read_text().splitlines())
    prior = micro["prior"]
    extra.update(prior["digest"](group_key(t)).hex() for a, _ in old for t in a)
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        def seen(k):
            h = prior["digest"](k)
            return h.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (h,)).fetchone()
        return micro["collect"](frame[pos | neg], seen)


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    bundle = v["ev"]["v8"]["models"]()
    mono = joblib.load(v["MODEL"])
    if bundle[-1] != sel["base"]["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    models, report = {}, {}
    for version in ("17", "18", "18_low"):
        folder = version.split("_")[0]
        rule = json.loads((ROOT / f"reports/v{version}_selection.json").read_text())["selected"]
        path = ROOT / f"models/v{folder}/{rule['leaves']}.joblib"
        if hashlib.sha256(path.read_bytes()).hexdigest() != rule["sha256"]:
            raise ValueError("Review model changed")
        models[f"v{version}"] = joblib.load(path), rule["cutoff"]

    def compare(name, texts, y, starts):
        groups = [json.dumps(sorted(micro["prior"]["shape"](group_key(t)) for t in texts[i:j]))
                  for i, j in zip(starts, np.r_[starts[1:], len(texts)])]
        ids = np.unique(groups, return_inverse=True)[1]
        a = sel["original"](texts, starts, bundle, mono)
        result = dict(v13=v["ev"]["metrics"](y, a.astype(float), ids))
        for key, (model, threshold) in models.items():
            b = np.maximum.reduceat(sel["predict"](model, texts), starts) >= threshold
            result[key] = dict(extra_tp=int((~a & b & (y == 1)).sum()),
                extra_fp=int((~a & b & (y == 0)).sum()),
                combined=v["ev"]["metrics"](y, (a | b).astype(float), ids))
            print(name, key, result[key]["extra_tp"], result[key]["extra_fp"], flush=True)
        report[name] = result

    def external(name, rows):
        if rows:
            compare(name, [t for a, _ in rows for t in a], np.array([y for _, y in rows]),
                    np.cumsum([0]+[len(a) for a, _ in rows[:-1]]))

    old = ecml["screened"]()[0]
    rows, counts = new_rows(old)
    report["vyy_counts"] = counts
    print(counts, flush=True)
    external("vyy", rows)
    external("ecml", old)
    compare(*next(v["ev"]["datasets"]()))
    external("modsec", micro["e"]["wp"]["screened"]()[2])
    external("micro", micro["screening"]()[3])
    (ROOT / "reports/v17_v18_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
