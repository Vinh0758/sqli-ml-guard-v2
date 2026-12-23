"""Count alerts on UIT-VSFC test sentences, without assuming SQLi labels."""
import hashlib
import json
from pathlib import Path
import runpy
from zipfile import ZipFile

import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
v27 = runpy.run_path(str(ROOT / "scripts/166_visfd_v27.py"))
v28 = runpy.run_path(str(ROOT / "scripts/167_train_v28.py"))
bench = v27["bench"]


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    raw = (ROOT / "data/raw/vsfc.txt").read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != "75100e0559ecc0d7052870e2e7991391bfa7442bbaee91a6e271157c6fea343b":
        raise ValueError("Unexpected VSFC test set")
    series = pd.Series(raw.decode("utf-8-sig").splitlines())
    unique, keep = v27["screen"](series)
    with ZipFile(ROOT / "data/raw/visfd.zip") as archive:
        for t in pd.read_csv(archive.open("Test.csv"))["comment"].dropna():
            keep.pop(v27["group_key"](t), None)
    margin = bench["load"]()
    texts = list(keep.values())
    x = np.column_stack([margin(i, texts) for i in range(5)])
    base, limit = bench["config"]()
    old = np.array([v27["route"](row.__getitem__, base, limit) for row in x]) > 0
    model, threshold, _ = v28["fit"]()
    new = model.predict_proba(x)[:, 1] >= threshold
    out = dict(sha256=sha, rows=len(series), unique=len(unique), screened=len(keep),
               v27=int(old.sum()), v28=int(new.sum()), both=int((old & new).sum()))
    print(out)
    (ROOT / "reports/v28_vsfc.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
