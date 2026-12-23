"""Evaluate the locked V26 rule, disagreement errors and calibration by source."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
cache = runpy.run_path(str(ROOT / "scripts/160_scores_v26.py"))
from sqliguard.disagreement import calibration, conflict, decide, probability


def evaluate(d, config):
    x, y, groups = d["x"], d["y"], d["ids"]
    a = x[:, 0] >= 0
    p = probability(x, config["v26"]["model"])
    q = probability(x[:, :1], config["v13"]["model"])
    b = decide(x, p, config["cutoff"])
    disputed = conflict(x)
    result = dict(n=len(y), disputed=int(disputed.sum()),
                  unanimous_errors=int(((b != y) & ~disputed).sum()),
                  v13_disputed_errors=int(((a != y) & disputed).sum()),
                  v26_disputed_errors=int(((b != y) & disputed).sum()),
                  changes=cache["context"]["old"]["transitions"](a, b, y))
    for key, pred, prob in (("v13", a, q), ("v26", b, p)):
        result[key] = cache["context"]["v"]["ev"]["metrics"](y, pred.astype(float), groups)
        if len(np.unique(y)) == 2:
            result[key]["calibration"] = calibration(y, prob)
        confident = np.where(pred, prob, 1-prob) >= .9
        result[key]["confidence90"] = dict(n=int(confident.sum()), errors=int((confident & (pred != y)).sum()))
    return result


def main():
    config = json.loads((ROOT / "reports/v26_selection.json").read_text())
    report = {}
    for name in ("http", "ecml", "vyy", "web19", "llm19", "modsec", "micro", "wamm", "vyy_positive"):
        with np.load(cache["OUT"] / f"{name}.npz") as d:
            result = evaluate(dict(d), config)
        report[name] = result
        print(name, result["changes"], result["v26"]["confidence90"])
    (ROOT / "reports/v26_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
