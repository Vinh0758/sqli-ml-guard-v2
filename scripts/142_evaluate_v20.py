"""Compare the standalone Transformer to the original V13 request decisions."""
import json
from pathlib import Path
import runpy
import time

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
selection = runpy.run_path(str(ROOT / "scripts/141_select_v20.py"))
external = runpy.run_path(str(ROOT / "scripts/139_evaluate_v19.py"))
prep = external["prep"]
v, survey, micro = prep["v"], prep["survey"], prep["micro"]
from sqliguard.tiny_transformer import score, LIMIT
from sqliguard.dataio import group_key


def sources():
    _, texts, y, starts = next(v["ev"]["datasets"]())
    yield "http", [(texts[i:j], label) for i, j, label in zip(starts, np.r_[starts[1:], len(texts)], y)]
    old = survey["ecml"]["screened"]()[0]
    yield "ecml", old
    yield "vyy", survey["new_rows"](old)[0]
    for name, rows, _ in external["external"]():
        yield name, rows
    yield "modsec", micro["e"]["wp"]["screened"]()[2]
    yield "micro", micro["screening"]()[3]


def benchmark(rows, model, rule, bundle, mono, hybrid=None):
    # Exclude file loading and HTTP transport. Include encoding and field aggregation.
    def old(texts):
        return prep["sel"]["original"](texts, np.array([0]), bundle, mono)[0]

    def new(texts):
        return float(score(model, texts).max()) >= rule["cutoff"]

    paths = [ROOT / "models/v8/lr.joblib", v["MODEL"]]
    paths += [ROOT / f"models/v8/expanded_{seed}.pt" for seed in (42, 43, 44)]
    checkpoint = selection["training"]["OUT"] / f'epoch{rule["epoch"]}.pt'
    methods = {"v13": old, "v20": new}
    sizes = dict(v13=sum(p.stat().st_size for p in paths), v20=checkpoint.stat().st_size)
    if hybrid is not None:
        net, config, limit, file = hybrid
        methods["v21"] = lambda texts: float(score(net, texts, limit).max()) >= config["cutoff"]
        sizes["v21"] = file.stat().st_size
    latencies = {key: [] for key in methods}
    order = np.random.default_rng(42).permutation(len(rows))
    for i in order[:20]:
        for fn in methods.values():
            fn(rows[i][0])
    for j, i in enumerate(order):
        keys = list(methods)
        offset = j % len(keys)
        for key in keys[offset:] + keys[:offset]:
            start = time.perf_counter_ns()
            methods[key](rows[i][0])
            latencies[key].append((time.perf_counter_ns()-start)/1e6)
    result = dict(n=len(rows), threads=torch.get_num_threads(), torch=str(torch.__version__))
    for key, times in latencies.items():
        size = sizes[key]
        result[key] = dict(bytes=size, median_ms=float(np.median(times)),
                           p95_ms=float(np.percentile(times, 95)), requests_per_second=1000/float(np.mean(times)))
    return result


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    rule = json.loads((ROOT / "reports/v20_selection.json").read_text())["selected"]
    model = selection["load"](rule["epoch"])
    bundle = v["ev"]["v8"]["models"]()
    mono = joblib.load(v["MODEL"])
    if bundle[-1] != prep["sel"]["base"]["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    report = {}
    for name, rows in sources():
        if name == "http":
            report["benchmark"] = benchmark(rows, model, rule, bundle, mono)
            print(report["benchmark"], flush=True)
        texts = [s for a, _ in rows for s in a]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        y = np.array([label for _, label in rows])
        groups = [json.dumps(sorted(micro["prior"]["shape"](group_key(t)) for t in a)) for a, _ in rows]
        ids = np.unique(groups, return_inverse=True)[1]
        with np.load(prep["OUT"] / f"{name}.npz") as d:
            for key, arr in (("y", y), ("ids", ids), ("starts", starts)):
                if not np.array_equal(arr, d[key]):
                    raise ValueError(f"Unaligned {name} {key}")
            a = np.maximum.reduceat(d["original"], starts) >= 0
        b = np.maximum.reduceat(score(model, texts), starts).astype(float) >= rule["cutoff"]
        clipped = np.logical_or.reduceat([len(t.encode()) > LIMIT for t in texts], starts)
        result = dict(clipped=int(clipped.sum()), n=len(rows))
        for key, pred in (("v13", a), ("v20", b)):
            result[key] = v["ev"]["metrics"](y, pred.astype(float), ids)
        for label in (0, 1):
            mask = y == label
            result[f"label_{label}"] = dict(gained=int((mask & ~a & b).sum()),
                lost=int((mask & a & ~b).sum()), clipped=int((mask & clipped).sum()))
        report[name] = result
        print(name, result["clipped"], [m["count"] for m in result["v20"].values()], flush=True)
    (ROOT / "reports/v20_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
