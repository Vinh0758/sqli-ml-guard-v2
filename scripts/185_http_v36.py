"""Screen OJS normal sessions against prior surveys, keeping only query values."""
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import GroupShuffleSplit
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
prev = runpy.run_path(str(ROOT / "scripts/184_evaluate_v35.py"))
old = prev["old"]
from sqliguard.dataio import group_key

OUT = ROOT / "data/processed/v36"


def ojs(seen):
    path = prev["RAW"] / "ojs36.csv"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != "f5912807a40cd7cdb301b284f1e8a670c93257e8d6773d5bd9cdbcb86c30b39f":
        raise ValueError("Unexpected OJS file")
    d = pd.read_csv(path, usecols=["uri", "label", "flow_label"])
    frame = d.loc[(d.label == "normal") & (d.flow_label == "normal"), ["uri"]]
    frame = frame.rename(columns={"uri": "url"}).assign(label=0)
    rows, counts = old["url"]["collect"](frame, seen)
    yield "ojs", rows, dict(sha256=sha, raw=len(d), eligible=len(frame), filters=counts, kept=len(rows))


def split_rows(rows):
    # All requests sharing even a single normalized value stay together.
    owner = {}
    parents = list(range(len(rows)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for i, (fields, _) in enumerate(rows):
        for t in fields:
            j = owner.setdefault(group_key(t), i)
            parents[root(j)] = root(i)
    groups = np.array([root(i) for i in range(len(rows))])
    train, test = next(GroupShuffleSplit(n_splits=1, test_size=.3, random_state=42)
                       .split(groups, groups=groups))
    return train, test, len(np.unique(groups))


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True, parents=True)
    margin = old["v"]["prev"]["bench"]["load"]()
    _, svm = old["cache"]["models"]()
    report = {}
    for name, rows, info in prev["surveys"](after=ojs):
        print(name, info, flush=True)
        if not rows:
            raise ValueError("No eligible rows")
        texts = [t for fields, _ in rows for t in fields]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        scores = np.column_stack([margin(i, texts) for i in range(5)] + [svm.decision_function(texts)])
        x = np.maximum.reduceat(scores, starts, axis=0)
        arrays = dict(x=x, y=np.array([label for _, label in rows]))
        if name == "ojs":
            train, test, n = split_rows(rows)
            arrays.update(train=train, test=test)
            info.update(components=n, train=len(train), test=len(test))
            print(info, flush=True)
        np.savez(OUT / f"{name}.npz", **arrays)
        report[name] = info
    (ROOT / "reports/v36_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
