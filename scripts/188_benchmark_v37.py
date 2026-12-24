"""Measure independent, warm, single-request paths with all dependencies."""
import json
from pathlib import Path
import runpy
import time

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
bench = runpy.run_path(str(ROOT / "scripts/164_benchmark_v27.py"))
v28 = runpy.run_path(str(ROOT / "scripts/167_train_v28.py"))
v30 = runpy.run_path(str(ROOT / "scripts/171_train_v30.py"))
from sqliguard.disagreement import probability, decide
from sqliguard.lazy_review import route
from sqliguard.structure33 import aggregate

DATA = ROOT / "data/processed/v33"
OUT = ROOT / "models/v37"
SINGLES = {"v13": 0, "v22": 3, "v23": 4, "v29": 5}
VERSIONS = ["v13", "v22", "v23", "v26", "v27", "v28", "v29", "v30",
            "v31", "v31b", "v32", "v33", "v34", "v35", "v36"]


def report(name):
    return json.loads((ROOT / f"reports/{name}.json").read_text())


def load():
    models = {}
    files = {k: [] for k in VERSIONS}
    root = ROOT / "models"
    files["v13"] = [root / "v8/lr.joblib", root / "v13/mono.joblib"] + [
        root / f"v8/expanded_{i}.pt" for i in (42, 43, 44)]
    for k in ("v22", "v23"):
        r = report(k+"_selection")["selected"]
        files[k] = [root / k / f'{r["arm"]}_{r["epoch"]}.pt']
    files["v29"] = [root / "v29/svm.joblib"]
    five = files["v13"] + files["v22"] + files["v23"] + [
        root / "v18/char.joblib", root / "v18/char_wb.joblib"]
    six = five + files["v29"]
    models["v26"], models["v27"] = bench["config"]()
    models["decision"] = report("v26_selection")["cutoff"]
    models["v29"] = report("v29_training")["threshold"]
    models["svm"] = v30["read_model"](files["v29"][0], report("v29_training")["sha256"])
    model, threshold, _ = v28["fit"]()
    if threshold != report("v28_results")["threshold"]:
        raise ValueError("V28 changed")
    models["v28"] = (model, threshold)
    OUT.mkdir(exist_ok=True, parents=True)
    joblib.dump(model, OUT / "v28.joblib")
    files["v28"] = five + [OUT / "v28.joblib"]
    files["v26"] = files["v27"] = five
    for k in ("v30", "v31", "v31b", "v33", "v34", "v35", "v36"):
        cfg = report(k+"_training")
        path = root / k / "stack.joblib"
        if k == "v30":
            threshold = cfg["threshold"]
        elif k in ("v31", "v31b"):
            threshold = cfg["selected"]["threshold"]
        else:
            threshold = cfg["trials"][cfg["selected"]]["threshold"]
        models[k] = v30["read_model"](path, cfg["sha256"]), threshold
        files[k] = six + [path]
    files["v32"] = files["v30"] + files["v31b"][-1:]
    sizes = {k: sum(p.stat().st_size for p in set(paths)) for k, paths in files.items()}
    return models, sizes


def classify(k, x, models, extra=None):
    if k in SINGLES:
        return x[:, SINGLES[k]] >= (models[k] if k == "v29" else 0.)
    if k == "v27":
        return np.array([route(r.__getitem__, models["v26"], models[k]) for r in x]) > 0
    if k == "v26":
        return decide(x[:, :5], probability(x[:, :5], models[k]), models["decision"])
    if k == "v32":
        return (classify("v30", x, models).astype(int) +
                classify("v31b", x, models).astype(int))
    if k == "v33":
        x = np.column_stack([x, extra[:, 1:5]])
    if k == "v28":
        x = x[:, :5]
    model, threshold = models[k]
    return model.predict_proba(x)[:, 1] >= threshold


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    models, sizes = load()
    margin = bench["load"]()
    _, texts, y, starts = next(bench["prep"]["v"]["ev"]["datasets"]())
    rows = [texts[i:j] for i, j in zip(starts, np.r_[starts[1:], len(texts)])]
    with np.load(DATA / "http.npz") as d:
        np.testing.assert_array_equal(y, d["y"])
        expected = {k: classify(k, d["x"], models, d["extra"]) for k in VERSIONS}
    rng = np.random.default_rng(42)
    ids = rng.permutation(len(rows))[:144]
    times = {k: [] for k in VERSIONS}
    mismatch = dict.fromkeys(VERSIONS, 0)
    for j, idx in enumerate(np.r_[ids[:10], ids]):
        fields = rows[idx]

        def get(i):
            if i == 5:
                return models["svm"].decision_function(fields).max()
            return margin(i, fields).max()

        for k in rng.permutation(VERSIONS):
            start = time.perf_counter_ns()
            if k == "v27":
                value = route(get, models["v26"], models[k]) > 0
            elif k in SINGLES:
                value = get(SINGLES[k]) >= (models[k] if k == "v29" else 0.)
            else:
                n = 5 if k in ("v26", "v28") else 6
                x = np.array([[get(i) for i in range(n)]])
                extra = aggregate([(fields, 0)]) if k == "v33" else None
                value = classify(k, x, models, extra)[0]
            elapsed = (time.perf_counter_ns()-start)/1e6
            if j >= 10:
                times[k].append(elapsed)
                mismatch[k] += int(value != expected[k][idx])
        if j % 30 == 0:
            print(j, flush=True)
    results = {}
    for k, t in times.items():
        results[k] = dict(bytes=sizes[k], median_ms=float(np.median(t)),
                          p95_ms=float(np.percentile(t, 95)), rps=float(1000/np.mean(t)),
                          mismatches=mismatch[k])
    out = dict(n=len(ids), threads=torch.get_num_threads(), seed=42, warmup=10, models=results)
    print(mismatch)
    (ROOT / "reports/v37_speed.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
