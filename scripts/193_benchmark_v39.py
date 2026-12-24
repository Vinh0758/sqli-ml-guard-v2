"""Closed-loop load test. No HTTP server, network, or model retraining."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import runpy
from threading import Barrier, Event, Thread
import time

import numpy as np
import psutil
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
v38 = runpy.run_path(str(ROOT / "scripts/191_benchmark_v38.py"))
from sqliguard.batch39 import BatchWorker, batch_features

PROCESS = psutil.Process()


def cpu_time():
    t = PROCESS.cpu_times()
    return t.user+t.system


def measure(score, rows, order, clients, sizes):
    for i in order[:10]:
        score(rows[i])
    sizes.clear()
    stop = Event()
    rss = [PROCESS.memory_info().rss]

    def monitor():
        while not stop.wait(.02):
            rss.append(PROCESS.memory_info().rss)

    samples = Thread(target=monitor, daemon=True)
    samples.start()
    gate = Barrier(clients+1)

    def client(indices):
        gate.wait()
        out = []
        for idx in indices:
            start = time.perf_counter_ns()
            value = score(rows[idx])
            out.append((idx, value, (time.perf_counter_ns()-start)/1e6))
        return out

    try:
        with ThreadPoolExecutor(max_workers=clients) as pool:
            jobs = [pool.submit(client, order[i::clients]) for i in range(clients)]
            cpu = cpu_time()
            start = time.perf_counter()
            gate.wait()
            results = [item for job in jobs for item in job.result()]
            elapsed = time.perf_counter()-start
            cpu = cpu_time()-cpu
    finally:
        stop.set()
        samples.join()
    results.sort(key=lambda r: r[0])
    np.testing.assert_array_equal([r[0] for r in results], np.arange(len(rows)))
    lat = np.array([r[2] for r in results])
    rss.append(PROCESS.memory_info().rss)
    stats = dict(clients=clients, n=len(order), seconds=elapsed, rps=len(order)/elapsed,
                 p50_ms=float(np.median(lat)), p95_ms=float(np.percentile(lat, 95)),
                 p99_ms=float(np.percentile(lat, 99)), cpu_cores=cpu/elapsed,
                 cpu_ms_per_request=1000*cpu/len(order), rss_start_mib=rss[0]/2**20,
                 rss_peak_mib=max(rss)/2**20, batch_mean=float(np.mean(sizes)), batch_max=max(sizes))
    return np.array([r[1] for r in results]), stats


@threadpool_limits.wrap(limits=2)
def main(repeat=False):
    torch.set_num_threads(2)
    models = v38["load"]()
    old = v38["old"]
    margin = old["bench"]["load"]()
    svm = old["v30"]["read_model"](ROOT / "models/v29/svm.joblib", old["report"]("v29_training")["sha256"])
    _, texts, y, starts = next(old["bench"]["prep"]["v"]["ev"]["datasets"]())
    rows = [texts[i:j] for i, j in zip(starts, np.r_[starts[1:], len(texts)])]
    order = np.random.default_rng(42).permutation(len(rows))
    with np.load(old["DATA"] / "http.npz") as d:
        np.testing.assert_array_equal(y, d["y"])
        ref = np.column_stack([m.predict_proba(d["x"])[:, 1] >= t for m, _, t in models.values()])
    limits = np.array([t for _, _, t in models.values()])
    sizes = []

    def heads(x):
        return [fast.score(x) for _, fast, _ in models.values()]

    def direct(fields):
        sizes.append(1)
        return heads(np.array([margin(i, fields).max() for i in range(5)] + [svm.decision_function(fields).max()]))

    def batch(requests):
        sizes.append(len(requests))
        return [heads(row) for row in batch_features(requests, margin, svm)]

    baseline, original = measure(direct, rows, order, 1, sizes)
    np.testing.assert_array_equal(baseline >= limits, ref)
    print("baseline", original, flush=True)
    report = dict(seed=42, threads=2, logical_cpus=psutil.cpu_count(), heads=list(models),
                  baseline=original, runs=[])
    schedule = [(42, c) for c in (1, 4, 8, 16, 32)]
    if repeat:
        schedule = [(43, 32), (43, 8), (44, 8), (44, 32)]
    with BatchWorker(batch, limit=16) as worker:
        for seed, clients in schedule:
            order = np.random.default_rng(seed).permutation(len(rows))
            scores, row = measure(worker.score, rows, order, clients, sizes)
            row["seed"] = seed
            row["changed"] = np.sum((scores >= limits) != ref, axis=0).tolist()
            row["max_abs_delta"] = np.max(abs(scores-baseline), axis=0).tolist()
            np.testing.assert_array_equal(scores >= limits, ref)
            print(row, flush=True)
            report["runs"].append(row)
    name = "v39_repeat" if repeat else "v39_benchmark"
    (ROOT / f"reports/{name}.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", action="store_true")
    main(parser.parse_args().repeat)
