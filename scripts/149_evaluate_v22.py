"""Evaluate the locked fine-tuning arms with paired error counts and timing."""
import json
from pathlib import Path
import runpy
import time

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
student = runpy.run_path(str(ROOT / "scripts/147_select_v22.py"))
wamm = runpy.run_path(str(ROOT / "scripts/148_wamm.py"))
prior = runpy.run_path(str(ROOT / "scripts/144_evaluate_v21.py"))
old, prep, v = prior["old"], prior["prep"], prior["v"]
from sqliguard.dataio import group_key
from sqliguard.hybrid import Hybrid, LIMIT
from sqliguard.tiny_transformer import score


def benchmark(rows, methods):
    times = {key: [] for key in methods}
    order = np.random.default_rng(42).permutation(len(rows))
    for i in order[:20]:
        for fn in methods.values():
            fn(rows[i][0])
    for j, i in enumerate(order):
        keys = list(methods)
        k = j % len(keys)
        for key in keys[k:]+keys[:k]:
            start = time.perf_counter_ns()
            methods[key](rows[i][0])
            times[key].append((time.perf_counter_ns()-start)/1e6)
    return {key: dict(median_ms=float(np.median(t)), p95_ms=float(np.percentile(t, 95)),
                      requests_per_second=1000/float(np.mean(t))) for key, t in times.items()}


def sources():
    yield from old["sources"]()
    rows, counts = wamm["screened"]()
    (ROOT / "reports/v22_wamm.json").write_text(json.dumps(dict(counts=counts, sha256=wamm["SHA"]), indent=2)+"\n")
    print(counts, flush=True)
    yield "wamm", rows


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    config = json.loads((ROOT / "reports/v22_selection.json").read_text())
    chosen = config["selected"]["arm"]
    nets = {k: (student["load"](r), r["cutoff"]) for k, r in config["arms"].items()}
    ref = json.loads((ROOT / "reports/v21_selection.json").read_text())["selected"]
    nets["v21"] = (prior["selection"]["load"](ref["epoch"], Hybrid, prior["OUT"]), ref["cutoff"])
    bundle = v["ev"]["v8"]["models"]()
    mono = joblib.load(v["MODEL"])
    if bundle[-1] != prep["sel"]["base"]["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    path = student["train"]["OUT"] / f'{chosen}_{config["selected"]["epoch"]}.pt'
    report = dict(selected=chosen, bytes=path.stat().st_size)
    for name, rows in sources():
        if name == "http":
            def classify(key, fields):
                net, cutoff = nets[key]
                return float(score(net, fields, LIMIT).max()) >= cutoff

            report["benchmark"] = benchmark(rows, {
                "v13": lambda a: prep["sel"]["original"](a, np.array([0]), bundle, mono)[0],
                "v21": lambda a: classify("v21", a),
                "v22": lambda a: classify(chosen, a)})
            print(report["benchmark"], flush=True)
        if not rows:
            raise ValueError("Empty survey")
        texts = [s for a, _ in rows for s in a]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        y = np.array([label for _, label in rows])
        lengths = np.maximum.reduceat([len(t.encode()) for t in texts], starts)
        groups = [json.dumps(sorted(prep["micro"]["prior"]["shape"](group_key(t)) for t in a))
                  for a, _ in rows]
        ids = np.unique(groups, return_inverse=True)[1]
        if name == "wamm":
            a = prep["sel"]["original"](texts, starts, bundle, mono)
        else:
            with np.load(prep["OUT"] / f"{name}.npz") as d:
                for key, arr in (("y", y), ("ids", ids), ("starts", starts)):
                    if not np.array_equal(arr, d[key]):
                        raise ValueError("Unaligned reference")
                a = np.maximum.reduceat(d["original"], starts) >= 0
        predictions = {"v13": a}
        for key, (model, cutoff) in nets.items():
            preds = np.maximum.reduceat(score(model, texts, LIMIT), starts).astype(float)
            predictions[key] = preds >= cutoff
        result = dict(length=prior["breakdown"](y, lengths, predictions))
        for key, pred in predictions.items():
            result[key] = v["ev"]["metrics"](y, pred.astype(float), ids)
        b = predictions[chosen]
        result["vs_v13"] = dict(extra_tp=int((~a & b & (y == 1)).sum()),
            extra_fp=int((~a & b & (y == 0)).sum()), lost_tp=int((a & ~b & (y == 1)).sum()),
            removed_fp=int((a & ~b & (y == 0)).sum()))
        print(name, [(k, int(p[y == 1].sum()), int(p[y == 0].sum())) for k, p in predictions.items()], flush=True)
        report[name] = result
        (ROOT / "reports/v22_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
