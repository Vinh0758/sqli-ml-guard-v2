"""Screen only labeled query values, excluding headers, addresses and bodies."""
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
old = runpy.run_path(str(ROOT / "scripts/174_clinc_v31.py"))
audit = runpy.run_path(str(ROOT / "scripts/179_audit_v33.py"))
from sqliguard.dataio import group_key
from sqliguard.structure33 import aggregate


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    raw = ROOT / "data/raw"
    path = raw / "golang33.zip"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != "526d41078e942f391f44780b7bc7e9ca0ccaf7c89578c76a259882224355e0c4":
        raise ValueError("Unexpected Zenodo archive")
    with ZipFile(path) as archive:
        df = pd.read_csv(archive.open("modsec_audit.csv"), usecols=["target", "uri"])
    mask = df.target == "sql_injection"
    urls = df.uri[mask].dropna()
    frame = pd.DataFrame(dict(url=urls, label=1))
    prior = old["prior"]
    extra = old["prior_keys"](raw)
    data = json.loads((raw / "clinc150.json").read_text(encoding="utf-8"))
    for part in data.values():
        extra.update(prior["digest"](group_key(t)).hex() for t, _ in part)
    for u in df.uri[~mask].dropna():
        extra.update(prior["digest"](group_key(t)).hex() for t in old["url"]["values"](u))
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        def seen(k):
            d = prior["digest"](k)
            return d.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (d,)).fetchone() is not None

        rows, counts = old["url"]["collect"](frame, seen)
    out = dict(sha256=sha, raw=len(df), labeled=int(mask.sum()), missing=int(mask.sum()-len(urls)),
               filters=counts, kept=len(rows))
    if rows:
        texts = [t for a, _ in rows for t in a]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        margin = audit["prev"]["bench"]["load"]()
        _, svm = old["cache"]["models"]()
        scores = np.column_stack([margin(i, texts) for i in range(5)] + [svm.decision_function(texts)])
        x = np.maximum.reduceat(scores, starts, axis=0)
        out["v32"] = int(sum(audit["base"]["route"](x, audit["base"]["load"]()) > 0))
        out["v33"] = int(sum(audit["load"]()(x, aggregate(rows))))
    print(out)
    (ROOT / "reports/v33_golang.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
