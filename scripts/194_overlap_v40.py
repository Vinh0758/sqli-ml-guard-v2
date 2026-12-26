"""Rebuild normalized field sets for the V31/V31b lineage and eight surveys."""
from contextlib import closing
from itertools import combinations
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
old = runpy.run_path(str(ROOT / "scripts/109_v9_scores.py"))
clinc = runpy.run_path(str(ROOT / "scripts/174_clinc_v31.py"))
prep = runpy.run_path(str(ROOT / "scripts/177_structure_v33.py"))
from sqliguard.dataio import group_key
from sqliguard.stack31 import sample_extra

DATA = ROOT / "data/processed"


def supplemental():
    raw = ROOT / "data/raw"
    path = raw / "clinc150.json"
    ref = json.loads((ROOT / "reports/v31_clinc.json").read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref["sha256"]:
        raise ValueError("CLINC changed")
    prior = clinc["prior"]
    extra = clinc["prior_keys"](raw)
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        def seen(k):
            d = prior["digest"](k)
            return d.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (d,)).fetchone() is not None

        rows = clinc["screen"](json.loads(path.read_text(encoding="utf8")), seen)["train"]
    with np.load(DATA / "v31/clinc.npz") as d:
        x = d["train"]
    if len(x) != len(rows):
        raise ValueError("CLINC alignment")
    # Preserve V31 ranking by its final column, tracking original row indices.
    selected = sample_extra(np.column_stack([np.arange(len(x)), x]), 64)
    np.testing.assert_array_equal(selected[:, 1:], sample_extra(x, 64))
    return [rows[int(i)] for i in selected[:, 0]]


def collect_sets():
    v8 = old["v8"]
    ref = json.loads((ROOT / "reports/v8_training.json").read_text())
    if hashlib.sha256(v8["TRAIN"].read_bytes()).hexdigest() != ref["train_sha256"]:
        raise ValueError("Training data changed")
    sets = {}
    counts = {}

    def add(name, texts):
        keys = [group_key(t) for t in texts]
        sets[name] = set(keys)
        counts[name] = dict(fields=len(keys), keys=len(sets[name]))
        print(name, counts[name], flush=True)

    add("base", pd.read_csv(v8["TRAIN"], keep_default_na=False).Sentence)
    for name, texts, y, _ in v8["base"]["base"]["evaluation_sets"](v8["TRAIN"], development=True):
        keys = [group_key(t) for t in texts]
        fit = old["fit_mask"]([old["shape"](k) for k in keys] if name == "rb" else keys)
        with np.load(DATA / f"v9/{name}.npz") as d:
            np.testing.assert_array_equal(y, d["y"])
            np.testing.assert_array_equal(fit, d["fit"])
        for part, mask in (("fit", fit), ("tune", ~fit)):
            add(name+"_"+part, np.asarray(texts)[mask])
    add("clinc64", supplemental())
    add("kaggle_val", pd.read_csv(DATA / "kaggle_val.csv", keep_default_na=False).Sentence)
    surveys = list(json.loads((ROOT / "reports/v30_results.json").read_text()))
    shape = prep["source"]["prior"]["shape"]
    folds = {}
    for name, rows in prep["source"]["datasets"]():
        with np.load(DATA / f"v33/{name}.npz") as d:
            np.testing.assert_array_equal(d["y"], [y for _, y in rows])
            groups = [json.dumps(sorted(shape(group_key(t)) for t in fields)) for fields, _ in rows]
            np.testing.assert_array_equal(d["ids"], np.unique(groups, return_inverse=True)[1])
            if name == "dev":
                split, ids = d["split"], d["ids"]
                for k in range(5):
                    inside = set(ids[split == k])
                    folds[str(k)] = len(inside.intersection(ids[split != k]))
        add(name, (t for fields, _ in rows for t in fields))
        if all(s in sets for s in surveys):
            break
    if not all(s in sets for s in surveys+["dev"]):
        raise ValueError("Missing partition")
    return sets, counts, surveys, folds


def main():
    sets, counts, surveys, folds = collect_sets()
    pairs = {f"{a}/{b}": len(sets[a] & sets[b]) for a, b in combinations(sets, 2)}
    train = set().union(*(s for k, s in sets.items() if k not in surveys+["kaggle_val"]))
    overlaps = {k: len(sets[k] & train) for k in surveys}
    out = dict(counts=counts, dev_fold_overlap=folds, survey_vs_fit_or_tune=overlaps, pairs=pairs)
    print("nonzero", {k: n for k, n in pairs.items() if n})
    (ROOT / "reports/v40_overlap.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
