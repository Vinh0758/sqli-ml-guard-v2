"""Historical comparisons for locked V11, grouped by input template."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/117_train_v11.py"))
old = runpy.run_path(str(ROOT / "scripts/115_evaluate_v10.py"))
http, v8 = old["http"], old["v8"]
from sqliguard.dataio import group_key
from sqliguard.http_priority import queues


def datasets():
    prior = set(pd.read_csv(v8["TRAIN"], keep_default_na=False).Sentence.map(group_key))
    rows = http["requests"](prior, include_source=True)
    yield ("http", [s for fields, _, _ in rows for s in fields],
           np.array([y for _, y, _ in rows]), np.cumsum([0]+[len(a) for a, _, _ in rows[:-1]]))
    params = http["params"]["parameter_data"]()[0]
    yield "params", params.payload.tolist(), params.y.to_numpy(), np.arange(len(params))
    for name, texts, y, _ in v8["base"]["base"]["evaluation_sets"](v8["TRAIN"]):
        yield name, texts, np.asarray(y), np.arange(len(y))


def cache():
    torch.set_num_threads(2)
    bundle = v8["models"]()
    folder = ROOT / "data/processed/v11"
    folder.mkdir(exist_ok=True, parents=True)
    for name, texts, y, starts in datasets():
        print(name, len(y), flush=True)
        cnn, lr = v8["score"](texts, bundle)
        groups = [json.dumps(sorted(old["shape"](group_key(t)) for t in texts[i:j]))
                  for i, j in zip(starts, np.r_[starts[1:], len(texts)])]
        ids = np.unique(groups, return_inverse=True)[1]
        np.savez(folder / f"{name}.npz", cnn=cnn, lr=lr, starts=starts, y=y,
                 ids=ids, hashes=bundle[-1])


def metrics(y, pred, ids):
    result = {}
    for name, mask, values in [
        ("recall", y == 1, pred), ("fpr", y == 0, pred),
        ("accuracy", y >= 0, np.where(y, pred, 1-pred))
    ]:
        if not mask.any() or (name == "accuracy" and len(np.unique(y)) < 2):
            continue
        _, index = np.unique(ids[mask], return_inverse=True)
        n = np.bincount(index)
        total = np.bincount(index, weights=values[mask])
        rng = np.random.default_rng(42)
        boot = []
        for _ in range(50):
            i = rng.integers(len(n), size=(40, len(n)))
            boot.extend(total[i].sum(1)/n[i].sum(1))
        result[name] = dict(n=int(mask.sum()), groups=len(n), count=float(total.sum()),
                            rate=float(values[mask].mean()), ci95=np.quantile(boot, [.025, .975]).tolist())
    return result


def compare(cnn, lr, starts, y, ids, hashes):
    a, b = [json.loads((ROOT / f"reports/v{i}_selection.json").read_text()) for i in (10, 11)]
    if hashes.tolist() != a["hashes"] or a["hashes"] != b["hashes"]:
        raise ValueError("Checkpoint mismatch")
    high, _ = queues(cnn, lr, a["selected"], starts)
    model = joblib.load(train["MODEL"])
    field = model.predict_proba(train["inputs"](cnn, lr))[:, 1]
    pred = np.maximum.reduceat(field, starts) >= b["selected"]["cutoff"]
    return dict(v10=metrics(y, high.mean(0), ids), v11=metrics(y, pred.astype(float), ids))


def report():
    results = {}
    for name in ("http", "params", "kaggle", "rb", "mendeley"):
        with np.load(ROOT / f"data/processed/v11/{name}.npz") as d:
            results[name] = compare(**d)
        print(name, results[name]["v11"], flush=True)
    (ROOT / "reports/v11_evaluation.json").write_text(json.dumps(results, indent=2)+"\n")


if __name__ == "__main__":
    cache()
    report()
