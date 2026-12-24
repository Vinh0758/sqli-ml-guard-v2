"""Paired CPU benchmark with independent base passes and per-stage timing."""
import json
from pathlib import Path
import runpy
import time

import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
old = runpy.run_path(str(ROOT / "scripts/188_benchmark_v37.py"))
from sqliguard.forest38 import PackedForest

NAMES = ("v31", "v31b")


def load():
    models = {}
    for name in NAMES:
        cfg = old["report"](name+"_training")
        model = old["v30"]["read_model"](ROOT / "models" / name / "stack.joblib", cfg["sha256"])
        models[name] = model, PackedForest(model), cfg["selected"]["threshold"]
    return models


def feature_extractor():
    margin = old["bench"]["load"]()
    svm = old["v30"]["read_model"](ROOT / "models/v29/svm.joblib", old["report"]("v29_training")["sha256"])

    def extract(fields):
        if not fields:
            raise ValueError("Expected at least one HTTP value")
        return np.array([margin(i, fields).max() for i in range(5)] + [svm.decision_function(fields).max()])

    return extract


def check(x, models):
    out = {}
    for name, (model, fast, cutoff) in models.items():
        p = model.predict_proba(x)[:, 1]
        q = np.array([fast.score(row) for row in x])
        np.testing.assert_array_equal(p, q)
        out[name] = dict(n=len(x), max_abs_diff=float(abs(p-q).max()),
                         changed=int(sum((p >= cutoff) != (q >= cutoff))), alerts=int(sum(q >= cutoff)))
    return out


def summary(t):
    total, stack = np.asarray(t).T
    return dict(rps=float(1000/total.mean()), median_ms=float(np.median(total)),
                p95_ms=float(np.percentile(total, 95)), base_mean_ms=float((total-stack).mean()),
                stack_mean_ms=float(stack.mean()))


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    models = load()
    checks = {}
    for name in old["report"]("v30_results"):
        with np.load(old["DATA"] / f"{name}.npz") as d:
            checks[name] = check(d["x"], models)
    for name in ("aiwaf", "mwad", "ojs"):
        with np.load(ROOT / f"data/processed/v36/{name}.npz") as d:
            checks[name] = check(d["x"][d["test"]] if name == "ojs" else d["x"], models)
    print("Verified", sum(d["v31"]["n"] for d in checks.values()), flush=True)
    extract = feature_extractor()
    _, texts, y, starts = next(old["bench"]["prep"]["v"]["ev"]["datasets"]())
    rows = [texts[i:j] for i, j in zip(starts, np.r_[starts[1:], len(texts)])]
    with np.load(old["DATA"] / "http.npz") as d:
        np.testing.assert_array_equal(y, d["y"])
        ref = {k: m.predict_proba(d["x"])[:, 1] >= t for k, (m, _, t) in models.items()}
    rng = np.random.default_rng(42)
    order = rng.permutation(len(rows))[:144]
    paths = [(name, mode) for name in NAMES for mode in ("original", "packed")]
    times = {key: [] for key in paths}
    for j, idx in enumerate(np.r_[order[:10], order]):
        fields = rows[idx]
        for pos in rng.permutation(len(paths)):
            key = paths[pos]
            name, mode = key
            model, fast, cutoff = models[name]
            start = time.perf_counter_ns()
            x = extract(fields)
            pivot = time.perf_counter_ns()
            score = fast.score(x) if mode == "packed" else model.predict_proba(x[None, :])[0, 1]
            decision = score >= cutoff
            end = time.perf_counter_ns()
            if decision != ref[name][idx]:
                raise ValueError("Online and cached decisions differ")
            if j >= 10:
                times[key].append(((end-start)/1e6, (end-pivot)/1e6))
    speed = {k: {mode: summary(times[k, mode]) for mode in ("original", "packed")} for k in NAMES}
    print(speed)
    out = dict(n=len(order), seed=42, warmup=10, threads=2, checks=checks, speed=speed)
    (ROOT / "reports/v38_benchmark.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
