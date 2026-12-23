"""Time full and lazy V26 review on identical single HTTP requests."""
import json
from pathlib import Path
import runpy
import time

import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
cache = runpy.run_path(str(ROOT / "scripts/160_scores_v26.py"))
prep = cache["prep"]
from sqliguard.lazy_review import route, COLUMNS
from sqliguard.hybrid import LIMIT
from sqliguard.tiny_transformer import score


def config():
    report = json.loads((ROOT / "reports/v26_selection.json").read_text())
    review = json.loads((ROOT / "reports/v26_review.json").read_text())
    if report["columns"] != COLUMNS:
        raise ValueError("Unexpected column order")
    return report["v26"]["model"], review["cutoff"]


def load():
    bundle, mono, classifiers = prep["load"]()
    nets = []
    for version in ("v22", "v23"):
        row = json.loads((ROOT / f"reports/{version}_selection.json").read_text())["selected"]
        nets.append((cache["old"]["student"]["load"](row, ROOT / "models" / version), row["cutoff"]))

    def margin(i, texts):
        if i == 0:
            cnn, lr = prep["v"]["ev"]["v8"]["score"](texts, bundle)
            return prep["sel"]["base"]["design"](dict(cnn=cnn, lr=lr), mono)[:, 0]
        if i < 3:
            model, rule = classifiers[i]
            return prep["sel"]["predict"](model, texts)-rule["cutoff"]
        net, threshold = nets[i-3]
        return score(net, texts, LIMIT).astype(float)-threshold
    return margin


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    model, cutoff = config()
    margin = load()
    _, texts, _, starts = next(prep["v"]["ev"]["datasets"]())
    rows = [texts[i:j] for i, j in zip(starts, np.r_[starts[1:], len(texts)])]
    times = {key: [] for key in ("v13", "full", "lazy")}
    order = np.random.default_rng(42).permutation(len(rows))
    skips = [0]*5
    for j, i in enumerate(np.r_[order[:20], order]):
        results = {}
        keys = list(times)
        off = j % len(keys)
        for key in keys[off:]+keys[:off]:
            called = set()

            def get(k):
                called.add(k)
                return margin(k, rows[i]).max()

            start = time.perf_counter_ns()
            result = int(get(0) >= 0) if key == "v13" else route(get, model, cutoff, lazy=key == "lazy")
            elapsed = (time.perf_counter_ns()-start)/1e6
            results[key] = result
            if j >= 20:
                times[key].append(elapsed)
                if key == "lazy":
                    for k in range(5):
                        skips[k] += int(k not in called)
        if results["full"] != results["lazy"] or results["v13"] != int(results["lazy"] == 1):
            raise ValueError("Routing changed")
    report = dict(n=len(rows), skipped=dict(zip(COLUMNS, skips)), threads=torch.get_num_threads())
    for key, t in times.items():
        report[key] = dict(median_ms=float(np.median(t)), p95_ms=float(np.percentile(t, 95)),
                           requests_per_second=float(1000/np.mean(t)))
    print(report)
    (ROOT / "reports/v27_speed.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
