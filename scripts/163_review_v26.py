"""Exploratory supplemental queue after V26, preserving original V13 decisions."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
training = runpy.run_path(str(ROOT / "scripts/161_train_v26.py"))
cache = training["cache"]
from sqliguard.disagreement import conflict, probability


def review(x, p, cutoff):
    return (x[:, 0] < 0) & conflict(x) & (p >= cutoff)


def threshold(x, y, estimates):
    eligible = (y == 0) & (x[:, 0] < 0) & conflict(x)
    return max(.9, *(float(np.nextafter(p[eligible].max(initial=0.), np.inf)) for p in estimates))


def main():
    report = json.loads((ROOT / "reports/v26_selection.json").read_text())
    model = report["v26"]["model"]
    with np.load(cache["OUT"] / "dev.npz") as d:
        result, p = training["select"](d["x"], d["y"], d["ids"], d["split"])
        if result["model"] != model:
            raise ValueError("Different ensemble fit")
        cutoff = threshold(d["x"], d["y"], [p, probability(d["x"], model)])
        oof = review(d["x"], p, cutoff)
    output = dict(cutoff=cutoff, oof_extra=int(oof.sum()), sources={})
    print(cutoff, int(oof.sum()))
    for name in ("dev", "http", "ecml", "vyy", "web19", "llm19", "modsec", "micro", "wamm", "vyy_positive"):
        with np.load(cache["OUT"] / f"{name}.npz") as d:
            x, y = d["x"], d["y"]
            flag = review(x, probability(x, model), cutoff)
            combined = (x[:, 0] >= 0) | flag
            row = dict(extra_tp=int(flag[y == 1].sum()), extra_fp=int(flag[y == 0].sum()),
                       combined=cache["context"]["v"]["ev"]["metrics"](y, combined.astype(float), d["ids"]))
            output["sources"][name] = row
            print(name, row["extra_tp"], row["extra_fp"])
    (ROOT / "reports/v26_review.json").write_text(json.dumps(output, indent=2)+"\n")


if __name__ == "__main__":
    main()
