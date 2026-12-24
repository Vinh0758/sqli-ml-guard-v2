"""Screen CLINC150 by normalized key before computing per-sentence margins."""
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
cache = runpy.run_path(str(ROOT / "scripts/173_cache_v31.py"))
url = runpy.run_path(str(ROOT / "scripts/172_url_v30.py"))
v = cache["v"]
prior = url["prior"]
from sqliguard.dataio import group_key


def screen(data, seen):
    used = set()
    result = {}
    for part in ("test", "oos_test", "val", "oos_val", "train"):
        result[part] = []
        for text, _ in data[part]:
            key = group_key(text)
            if key and key not in used and not seen(key):
                result[part].append(text)
                used.add(key)
    return result


def prior_keys(raw):
    index = v["prev"]["bench"]["prep"]["survey"]["ecml"]["index"]["INDEX"]
    extra = set(index.read_text().splitlines()) | set((v["OUT"] / "prior.txt").read_text().splitlines())
    with ZipFile(raw / "visfd.zip") as archive:
        comments = pd.read_csv(archive.open("Test.csv"))["comment"].dropna()
    fields = (t for u in pd.read_csv(raw / "miomit.csv").url for t in url["values"](u))
    for series in (comments, fields, (raw / "vsfc.txt").read_text(encoding="utf-8-sig").splitlines(),
                   pd.read_json(raw / "khoraiss.jsonl", lines=True).payload,
                   pd.read_csv(v["v29"]["v18"]["v"]["ev"]["v8"]["TRAIN"], keep_default_na=False).Sentence):
        extra.update(prior["digest"](group_key(t)).hex() for t in series)
    return extra


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    raw = ROOT / "data/raw"
    path = raw / "clinc150.json"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != "36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0":
        raise ValueError("Unexpected CLINC file")
    data = json.loads(path.read_text(encoding="utf-8"))
    extra = prior_keys(raw)
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        def seen(k):
            d = prior["digest"](k)
            return d.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (d,)).fetchone() is not None

        clean = screen(data, seen)
    _, svm = cache["models"]()
    margin = v["prev"]["bench"]["load"]()
    arrays = {}
    for part in ("train", "test", "oos_test"):
        texts = clean[part]
        print(part, len(texts), flush=True)
        chunks = []
        for start in range(0, len(texts), 512):
            batch = texts[start:start+512]
            x = np.column_stack([margin(i, batch) for i in range(5)])
            chunks.append(v["features"](x, svm.decision_function(batch)))
        arrays[part] = np.vstack(chunks)
    np.savez(cache["OUT"] / "clinc.npz", **arrays)
    report = dict(sha256=sha, splits={k: dict(raw=len(data[k]), kept=len(a)) for k, a in arrays.items()})
    (ROOT / "reports/v31_clinc.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
