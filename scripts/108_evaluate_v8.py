"""Evaluate locked V8 settings without adapting to evaluation labels."""
import json
from pathlib import Path
import runpy

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
selection = runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
surveys = runpy.run_path(str(ROOT / "scripts/105_v7_surveys.py"))
from sqliguard.selection import blend


def results(scores, y, rule, families=None, starts=None):
    cnn, lr = scores
    candidates = {"cnn_default": (cnn, .5), "lr_default": (lr[None], .5)}
    for name, config in [("selected", rule["selected"]), ("cnn_tuned", rule["by_weight"][0]),
                         ("lr_tuned", rule["by_weight"][-1])]:
        if config is not None:
            combined = blend(cnn, lr, config["lr_weight"])
            candidates[name] = (combined, config["threshold"])
    report = {}
    for name, (values, threshold) in candidates.items():
        if starts is not None:
            values = np.maximum.reduceat(values, starts, axis=1)
        rows = []
        for row in values:
            pred = row >= threshold
            counts = surveys["params"]["metrics"](y, pred)
            if not np.any(y == 0):
                counts["f1"] = None
            if families is not None:
                counts["missed"] = {family: int((~pred & (families == family) & (y == 1)).sum())
                                    for family in sorted(set(families[y == 1]))}
            rows.append(counts)
        report[name] = dict(runs=rows, mean={k: float(np.mean([r[k] for r in rows]))
                                for k in ("fp", "fn", "recall", "fpr", "f1") if rows[0][k] is not None})
    return report


def main():
    torch.set_num_threads(2)
    rule = json.loads((ROOT / "reports/v8_selection.json").read_text())
    bundle = selection["models"]()
    if bundle[-1] != rule["hashes"] or list(selection["SEEDS"]) != rule["seeds"]:
        raise ValueError("Checkpoint mismatch")
    report = {}
    def evaluate(name, texts, labels, **kw):
        report[name] = results(selection["score"](texts, bundle), labels, rule, **kw)
        print(name, report[name]["selected"]["mean"], flush=True)
    for name, texts, y, families in selection["base"]["base"]["evaluation_sets"](selection["TRAIN"]):
        evaluate(name, texts, y, families=families)
    subset, _ = surveys["params"]["parameter_data"]()
    evaluate("http_params", subset.payload.tolist(), subset.y.to_numpy())
    rows, labels, starts, statements, y, _ = surveys["survey_data"]()
    evaluate("http", [s for values, _ in rows for s in values], labels, starts=starts)
    evaluate("superviz", statements.full_query.tolist(), y)
    (ROOT / "reports/v8_evaluation.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
