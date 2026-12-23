"""Compare locked V13 alerts with V14 priorities on historical surveys."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/126_train_v14.py"))
micro = train["prep"]["micro"]
v = train["v"]
from sqliguard.dataio import group_key


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    mono = joblib.load(v["MODEL"])
    models = {i: joblib.load(ROOT / f"models/v{i}/priority.joblib") for i in (14, 15)}
    thresholds = {i: json.loads((ROOT / f"reports/v{i}_selection.json").read_text())["selected"]["cutoff"] for i in models}
    reports = {i: {} for i in models}

    def compare(name, d, reference):
        x = train["design"](d, mono)
        for i, model in models.items():
            results, t = reports[i], thresholds[i]
            scores = train["priority"](x, model, d.get("starts"))
            high, all_alerts = scores >= t, scores >= 0
            y = d.get("y", np.zeros(len(scores), dtype=int))
            for label, key in [(1, "recall"), (0, "fpr")]:
                if (y == label).any() and all_alerts[y == label].sum() != reference[key]["count"]:
                    raise ValueError(f"V13 mismatch for {name}")
            results[name] = dict(all_count=int(all_alerts.sum()), review=int((all_alerts & ~high).sum()),
                positive_review=int((all_alerts & ~high & (y == 1)).sum()),
                high=v["ev"]["metrics"](y, high.astype(float), d["ids"]))
            print(name, results[name]["review"], results[name]["positive_review"], flush=True)

    historical = json.loads((ROOT / "reports/v13_evaluation.json").read_text())
    shopping = json.loads((ROOT / "reports/shopping_survey.json").read_text())
    for name in ("http", "params", "kaggle", "rb", "mendeley"):
        compare(name, train["read"](f"v11/{name}.npz"), historical[name]["v13"])
    for name in ("jp", "WANDS", "us"):
        compare(name, train["read"](f"v14/{name}.npz"), shopping[name]["v13"])
    bundle = v["ev"]["v8"]["models"]()
    if bundle[-1] != train["REF"]["hashes"]:
        raise ValueError("Base weights changed")

    def external(name, rows, ref):
        cnn, lr = v["ev"]["v8"]["score"]([t for a, _ in rows for t in a], bundle)
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        groups = [json.dumps(sorted(micro["prior"]["shape"](group_key(t)) for t in a)) for a, _ in rows]
        compare(name, dict(cnn=cnn, lr=lr, starts=starts, y=np.array([y for _, y in rows]),
            ids=np.unique(groups, return_inverse=True)[1]), ref)

    external("modsec", micro["e"]["wp"]["screened"]()[2], historical["modsec"]["v13"])
    ref = json.loads((ROOT / "reports/micro_validation.json").read_text())
    external("micro", micro["screening"]()[3], ref["v13"])
    for i, results in reports.items():
        (ROOT / f"reports/v{i}_evaluation.json").write_text(json.dumps(results, indent=2)+"\n")


if __name__ == "__main__":
    main()
