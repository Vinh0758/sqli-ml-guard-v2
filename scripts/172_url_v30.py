"""Count alerts by undocumented source code on offline query values only."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
from urllib.parse import parse_qsl
from zipfile import ZipFile

import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
v = runpy.run_path(str(ROOT / "scripts/171_train_v30.py"))
prev = v["prev"]
prior = v["cache"]["prior"]
from sqliguard.middleware import MAX_FIELDS, MAX_CHARS
from sqliguard.dataio import group_key


def values(url):
    query = url.partition("#")[0].partition("?")[2]
    fields = parse_qsl(query, keep_blank_values=True)
    if len(fields) > MAX_FIELDS or any(len(t) > MAX_CHARS for _, t in fields):
        return []
    return [t for _, t in fields if group_key(t)]


def collect(frame, seen):
    counts = Counter()
    groups = {}
    for url, label in zip(frame.url, frame.label):
        texts = values(url)
        if not texts:
            counts["empty_or_outside_limits"] += 1
            continue
        key = tuple(sorted(map(group_key, texts)))
        if any(seen(k) for k in key):
            counts["prior_overlap"] += 1
            continue
        if key in groups:
            counts["repeats"] += 1
            groups[key][1].add(label)
        else:
            groups[key] = (texts, {label})
    counts["conflicting_groups"] = sum(len(labels) > 1 for _, labels in groups.values())
    return [(texts, next(iter(labels))) for texts, labels in groups.values() if len(labels) == 1], counts


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    raw = ROOT / "data/raw"
    path = raw / "miomit.csv"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != "3a51eff19abb9ffe95039442a0de0fac4506b42053a45751f70f80748a5a28ad":
        raise ValueError("Unexpected URL file")
    frame = pd.read_csv(path, keep_default_na=False)
    index = prev["bench"]["prep"]["survey"]["ecml"]["index"]["INDEX"]
    extra = set(index.read_text().splitlines()) | set((v["OUT"] / "prior.txt").read_text().splitlines())
    with ZipFile(raw / "visfd.zip") as archive:
        comments = pd.read_csv(archive.open("Test.csv"))["comment"].dropna()
    for series in (comments, (raw / "vsfc.txt").read_text(encoding="utf-8-sig").splitlines(),
                   pd.read_json(raw / "khoraiss.jsonl", lines=True).payload,
                   pd.read_csv(v["v29"]["v18"]["v"]["ev"]["v8"]["TRAIN"], keep_default_na=False).Sentence):
        extra.update(prior["digest"](group_key(t)).hex() for t in series)
    db = sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)

    def seen(k):
        d = prior["digest"](k)
        return d.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (d,)).fetchone() is not None

    rows, counts = collect(frame, seen)
    db.close()
    out = dict(sha256=sha, raw=len(frame), filters=counts, kept=len(rows), by_code={})
    if rows:
        cfg = json.loads((ROOT / "reports/v30_training.json").read_text())
        model = v["read_model"](v["OUT"] / "stack.joblib", cfg["sha256"])
        svm = v["read_model"](v["v29"]["OUT"] / "svm.joblib", cfg["svm_sha256"])
        margin = prev["bench"]["load"]()
        texts = [t for a, _ in rows for t in a]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        x = np.maximum.reduceat(np.column_stack([margin(i, texts) for i in range(5)]), starts)
        s = v["v29"]["scores"](svm, rows)
        stack, threshold, _ = v["v28"]["fit"]()
        flags = dict(v28=stack.predict_proba(x)[:, 1] >= threshold,
                     v29=s >= json.loads((ROOT / "reports/v29_training.json").read_text())["threshold"],
                     v30=model.predict_proba(v["features"](x, s))[:, 1] >= cfg["threshold"])
        labels = np.array([label for _, label in rows])
        for code in np.unique(labels):
            mask = labels == code
            out["by_code"][str(code)] = dict(n=int(mask.sum()), **{
                k: int(a[mask].sum()) for k, a in flags.items()})
    print(out)
    (ROOT / "reports/v30_url.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
