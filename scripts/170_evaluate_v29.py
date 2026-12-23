"""Compare three locked rules and screen a separate positive-only survey."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
v29 = runpy.run_path(str(ROOT / "scripts/169_train_v29.py"))
v28 = runpy.run_path(str(ROOT / "scripts/167_train_v28.py"))
v27 = runpy.run_path(str(ROOT / "scripts/166_visfd_v27.py"))
bench = v27["bench"]
from sqliguard.dataio import group_key


def summary(y, predictions):
    result = dict(positive=int(sum(y == 1)), negative=int(sum(y == 0)))
    for key, pred in predictions.items():
        result[key] = dict(tp=int(pred[y == 1].sum()), fp=int(pred[y == 0].sum()))
    result["new_vs_27"] = int(sum((y == 1) & predictions["v29"] & ~predictions["v27"]))
    result["lost_vs_27"] = int(sum((y == 1) & ~predictions["v29"] & predictions["v27"]))
    return result


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    report = json.loads((ROOT / "reports/v29_training.json").read_text())
    artifact = v29["OUT"] / "svm.joblib"
    if hashlib.sha256(artifact.read_bytes()).hexdigest() != report["sha256"]:
        raise ValueError("Model changed")
    model = joblib.load(artifact)
    base, limit = bench["config"]()
    stack, cutoff, _ = v28["fit"]()
    out = {}

    def compare(name, rows, x, y):
        p = v29["scores"](model, rows) >= report["threshold"]
        old = np.array([v27["route"](r.__getitem__, base, limit) for r in x]) > 0
        mid = stack.predict_proba(x)[:, 1] >= cutoff
        out[name] = summary(y, dict(v27=old, v28=mid, v29=p))
        out[name]["recovered_unanimous"] = int(sum((x < 0).all(1) & (y == 1) & p))
        print(name, out[name], flush=True)

    def observe(name, rows):
        if name in ("dev", "train"):
            return
        with np.load(v28["folder"] / f"{name}.npz") as d:
            np.testing.assert_array_equal(d["y"], [label for _, label in rows])
            shape = v27["prior"]["shape"]
            groups = [json.dumps(sorted(shape(group_key(t)) for t in a)) for a, _ in rows]
            np.testing.assert_array_equal(d["ids"], np.unique(groups, return_inverse=True)[1])
            compare(name, rows, d["x"], d["y"])

    path = ROOT / "data/raw/khoraiss.jsonl"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != "673608fa7b4347efc36406c372f62c3ce7acf7fdab7fbd915bc46589782411b7":
        raise ValueError("Survey changed")
    df = pd.read_json(path, lines=True)
    mask = df.label == "sql_injection"
    other = set(map(group_key, df.payload[~mask]))
    unique, keep = v27["screen"](df.payload[mask], observe=observe)
    train = pd.read_csv(v29["v18"]["v"]["ev"]["v8"]["TRAIN"], keep_default_na=False)
    for t in train.Sentence:
        keep.pop(group_key(t), None)
    texts = [t for k, t in keep.items() if k not in other]
    if texts:
        margin = bench["load"]()
        x = np.column_stack([margin(i, texts) for i in range(5)])
        compare("khoraiss", [([t], 1) for t in texts], x, np.ones(len(texts), dtype=int))
    result = dict(sha256=sha, raw_positive=int(mask.sum()), unique=len(unique),
                  screened=len(texts), sources=out)
    (ROOT / "reports/v29_results.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
