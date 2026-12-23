"""Evaluate locked queues, including two additional HTTP test files."""
import base64
from contextlib import closing
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
prep = runpy.run_path(str(ROOT / "scripts/137_v19_scores.py"))
rules = runpy.run_path(str(ROOT / "scripts/138_select_v19.py"))
survey, micro = prep["survey"], prep["micro"]
from sqliguard.dataio import group_key

FILES = {
    "web19": "e83fb730223d0a1461887aca86c3ae6c3fc6ee1b5c0c22fd6274f2a9ae169f2a",
    "llm19": "c5e807ea917556b81cf4613b470983ebdf73f90c90acf77c6f5d2f109ac9cdc7",
}


def eligible(d):
    pos = d.label.str.lower().eq("anomalous") & d.attack_type.isin(["SQL_Injection", "SQL Injection", "SQLi"])
    neg = d.label.str.lower().eq("normal") & d.attack_type.isna()
    mask = (pos | neg) & d.raw_request.notna()
    return pd.DataFrame(dict(label=pos[mask].astype(int), family=np.where(pos[mask], "sqli", "benign"),
        source="external", raw_bytes_b64=d.raw_request[mask].map(lambda s: base64.b64encode(s.encode()))))


def external():
    ecml = survey["ecml"]
    old = ecml["screened"]()[0]
    previous = old + survey["new_rows"](old)[0]
    extra = set(ecml["index"]["INDEX"].read_text().splitlines())
    prior = micro["prior"]
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        def seen(k):
            digest = prior["digest"](k)
            return digest.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (digest,)).fetchone()

        for name, digest in FILES.items():
            extra.update(prior["digest"](group_key(t)).hex() for a, _ in previous for t in a)
            path = ROOT / f"data/raw/{name}.parquet"
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("Source changed")
            frame = pd.read_parquet(path)
            previous, counts = micro["collect"](eligible(frame), seen)
            counts["file_rows"] = len(frame)
            yield name, previous, counts


def compare(name, config):
    with np.load(prep["OUT"] / f"{name}.npz") as cache:
        d = dict(cache)
    y = d["y"]
    original = rules["requests"](d["original"], d["starts"]) >= 0
    high, pending = rules["predict"](d, config["selected"])
    _, safe = rules["predict"](d, config["conservative"])
    result = {}
    for key, pred in (("v13", original), ("high", high), ("combined", high | pending),
                      ("conservative", high | safe)):
        result[key] = prep["v"]["ev"]["metrics"](y, pred.astype(float), d["ids"])
    print(name, [[int(t["count"]) for t in r.values()] for r in result.values()], flush=True)
    return result


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    config = json.loads((ROOT / "reports/v19_selection.json").read_text())
    report = {name: compare(name, config) for name in ("dev", "http", "ecml", "micro", "modsec", "vyy")}
    models = prep["load"]()
    for name, rows, counts in external():
        print(counts, flush=True)
        report[name] = dict(counts=counts)
        if rows:
            prep["save"](name, rows, models)
            report[name].update(compare(name, config))
    (ROOT / "reports/v19_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
