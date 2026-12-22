"""Paired high-priority vs full V8 queue, with calibration diagnostics."""
import json
from pathlib import Path
import runpy

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
v8 = runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
surveys = runpy.run_path(str(ROOT / "scripts/105_v7_surveys.py"))
from sqliguard.triage import BASE, features, probability, levels


def evaluate(y, cnn, lr, config, starts=None, families=None):
    adjusted = probability(features(cnn, lr), config["mapping"])
    high, review = levels(cnn, adjusted, config["selected"]["cutoff"], starts)
    baseline = cnn if starts is None else np.maximum.reduceat(cnn, starts, axis=1)
    np.testing.assert_array_equal(high | review, baseline >= BASE)
    if np.any(high & review):
        raise ValueError("Double counting")
    pos = y == 1
    result = dict(n=len(y), positives=int(pos.sum()), seeds=[])
    for i in range(3):
        row = dict(high_tp=int(high[i, pos].sum()), high_fp=int(high[i, ~pos].sum()),
                   review_tp=int(review[i, pos].sum()), review_fp=int(review[i, ~pos].sum()),
                   missed=int((baseline[i, pos] < BASE).sum()))
        if families is not None:
            row["families"] = {}
            for family in sorted(set(families[pos])):
                mask = pos & (families == family)
                row["families"][family] = dict(n=int(mask.sum()), review=int(review[i, mask].sum()),
                                               missed=int((baseline[i, mask] < BASE).sum()))
        if starts is None and len(np.unique(y)) == 2:
            row.update(brier_before=float(np.mean((cnn[i]-y)**2)),
                       brier_after=float(np.mean((adjusted[i]-y)**2)))
        result["seeds"].append(row)
    result["mean"] = {k: float(np.mean([r[k] for r in result["seeds"]]))
                      for k in result["seeds"][0] if k != "families"}
    return result


def main():
    torch.set_num_threads(2)
    config = json.loads((ROOT / "reports/v9_selection.json").read_text())
    bundle = v8["models"]()
    if config["hashes"] != bundle[-1] or config["base"] != BASE:
        raise ValueError("Model mismatch")
    previous = json.loads((ROOT / "reports/v8_evaluation.json").read_text())
    report = {}
    def run(name, texts, y, **kwargs):
        result = evaluate(y, *v8["score"](texts, bundle), config, **kwargs)
        for row, ref in zip(result["seeds"], previous[name]["selected"]["runs"], strict=True):
            if (row["high_fp"] + row["review_fp"], row["missed"]) != (ref["fp"], ref["fn"]):
                raise ValueError("V8 reference mismatch")
        report[name] = result
        print(name, result["mean"], flush=True)
    for name, texts, y, families in v8["base"]["base"]["evaluation_sets"](v8["TRAIN"]):
        run(name, texts, y, families=families)
    subset, _ = surveys["params"]["parameter_data"]()
    run("http_params", subset.payload.tolist(), subset.y.to_numpy())
    rows, labels, starts, statements, y, _ = surveys["survey_data"]()
    run("http", [s for values, _ in rows for s in values], labels, starts=starts)
    run("superviz", statements.full_query.tolist(), y)
    (ROOT / "reports/v9_evaluation.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
