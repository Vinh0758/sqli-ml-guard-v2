"""Check routing equivalence and simulate low base rates per survey."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
bench = runpy.run_path(str(ROOT / "scripts/164_benchmark_v27.py"))
from sqliguard.lazy_review import route
from sqliguard.disagreement import conflict, probability


def forecast(tpr, fpr, prevalence):
    positives = 100000 * prevalence
    tp = positives * tpr
    fp = (100000 - positives) * fpr
    return dict(prevalence=prevalence, tp=tp, fp=fp, missed=positives-tp,
                precision=tp/(tp+fp) if fp else None)


def errors(ids):
    counts = np.unique(ids, return_counts=True)[1]
    return dict(rows=len(ids), groups=len(counts), largest=int(counts.max(initial=0)))


def main():
    model, threshold = bench["config"]()
    ref = json.loads((ROOT / "reports/v26_review.json").read_text())["sources"]
    out = {}
    for name, source in ref.items():
        with np.load(bench["cache"]["OUT"] / f"{name}.npz") as d:
            x, y, ids = d["x"], d["y"], d["ids"]
        extra = conflict(x) & (probability(x, model) >= threshold)
        expected = np.where(x[:, 0] >= 0, 1, np.where(extra, 2, 0))
        actual = np.array([route(row.__getitem__, model, threshold) for row in x])
        np.testing.assert_array_equal(actual, expected)
        row = dict(n=len(y), mismatches=int(sum(actual != expected)),
                   unanimous_fn=errors(ids[(y == 1) & (x < 0).all(1)]),
                   unanimous_fp=errors(ids[(y == 0) & (x >= 0).all(1)]))
        rates = []
        for label, key in [(1, "recall"), (0, "fpr")]:
            subset = actual[y == label]
            if len(subset):
                count = int((subset > 0).sum())
                if count != source["combined"][key]["count"]:
                    raise ValueError(name)
                rates.append(count/len(subset))
        if len(rates) == 2 and name != "dev":
            row["per_100k"] = [forecast(*rates, p) for p in (.0001, .001, .01)]
        out[name] = row
        print(name, row["n"], row["unanimous_fn"], row["unanimous_fp"])
    (ROOT / "reports/v27_audit.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
