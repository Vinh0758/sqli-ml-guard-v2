"""Recheck V37 counts and report paired intervals without opening frozen data."""
import csv
import json
from pathlib import Path
import runpy

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
v38 = runpy.run_path(str(ROOT / "scripts/191_benchmark_v38.py"))
from sqliguard.reliability40 import NAMES, bootstrap, intervals, rates


@threadpool_limits.wrap(limits=2)
def main():
    models = v38["load"]()
    old = v38["old"]
    ref = old["report"]("v37_quality")
    rng = np.random.default_rng(42)
    summary = dict(seed=42, repeats=5000, models={}, sources={}, macro_sources=[])
    for name, (_, _, threshold) in models.items():
        summary["models"][name] = dict(threshold=threshold, sha256=old["report"](name+"_training")["sha256"])
    points, samples = [], []
    for name, baseline in ref["sources"].items():
        with np.load(old["DATA"] / f"{name}.npz") as d:
            x, y, ids = d["x"], d["y"], d["ids"]
        pred = np.column_stack([m.predict_proba(x)[:, 1] >= t for m, _, t in models.values()])
        counts, draws = bootstrap(y, pred, ids, rng)
        values = rates(counts)
        row = dict(n=len(y), groups=len(np.unique(ids)), counts={}, metrics=intervals(values, draws))
        for i, k in enumerate(models):
            actual = dict(zip(("tp", "fp", "fn", "tn"), counts[i].tolist()))
            if any(baseline[k][a] != b for a, b in actual.items()):
                raise ValueError((name, k, "V37 count mismatch"))
            row["counts"][k] = actual
        summary["sources"][name] = row
        if len(np.unique(y)) == 2:
            summary["macro_sources"].append(name)
            points.append(values)
            samples.append(draws)
        print(name, row["groups"], flush=True)
    macro = np.mean(points, axis=0)
    for i, k in enumerate(models):
        np.testing.assert_allclose(macro[i], [ref["macro"][k][metric] for metric in NAMES])
    summary["macro"] = intervals(macro, np.mean(samples, axis=0))
    summary["without_source"] = {}
    for i, source in enumerate(summary["macro_sources"]):
        point = np.delete(points, i, axis=0).mean(axis=0)
        draws = np.delete(samples, i, axis=0).mean(axis=0)
        summary["without_source"][source] = intervals(point, draws)["v31b_minus_v31"]["f1"]
    print(summary["macro"])
    path = ROOT / "reports/v40_intervals"
    path.with_suffix(".json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    with path.with_suffix(".csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["source", "comparison", "metric", "estimate", "lower_95", "upper_95", "valid"])
        tables = {s: row["metrics"] for s, row in summary["sources"].items()}
        tables["macro"] = summary["macro"]
        for source, table in tables.items():
            for version, metrics in table.items():
                for metric, info in metrics.items():
                    if info is not None:
                        writer.writerow([source, version, metric, info["estimate"], *info["ci95"], info["valid"]])


if __name__ == "__main__":
    main()
