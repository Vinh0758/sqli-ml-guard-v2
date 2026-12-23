"""Compare V13 and locked V16 on historical surveys."""
import json
import hashlib
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
neural = runpy.run_path(str(ROOT / "scripts/130_train_v16.py"))
train = neural["base"]
micro = train["prep"]["micro"]
v = train["v"]
from sqliguard.dataio import group_key


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    mono = joblib.load(v["MODEL"])
    config = json.loads((ROOT / "reports/v16_selection.json").read_text())
    if hashlib.sha256(neural["MODEL"].read_bytes()).hexdigest() != config["sha256"]:
        raise ValueError("Neural model mismatch")
    model = joblib.load(neural["MODEL"])
    rule = config["selected"]
    results = {}

    def compare(name, d, reference):
        x = train["design"](d, mono)
        margin, delta = neural["adjust"]([(x[:, 0], neural["correction"](model, x))], rule["gate"])[0]
        a = margin >= 0
        b = margin + rule["scale"]*delta >= rule["cutoff"]
        if "starts" in d:
            a, b = (np.logical_or.reduceat(arr, d["starts"]) for arr in (a, b))
        y = d.get("y", np.zeros(len(a), dtype=int))
        changes = {}
        for label, key in [(1, "recall"), (0, "fpr")]:
            mask = y == label
            if mask.any():
                if a[mask].sum() != reference[key]["count"]:
                    raise ValueError(f"V13 mismatch for {name}")
                changes[key] = dict(before=int(a[mask].sum()), lost=int((a & ~b & mask).sum()),
                                    gained=int((~a & b & mask).sum()))
        results[name] = dict(changes=changes, v16=v["ev"]["metrics"](y, b.astype(float), d["ids"]))
        print(name, changes, flush=True)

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

    ecml = runpy.run_path(str(ROOT / "scripts/129_ecml_survey.py"))
    external("ecml", ecml["screened"]()[0], json.loads((ROOT / "reports/ecml_survey.json").read_text())["v13"])
    external("modsec", micro["e"]["wp"]["screened"]()[2], historical["modsec"]["v13"])
    ref = json.loads((ROOT / "reports/micro_validation.json").read_text())
    external("micro", micro["screening"]()[3], ref["v13"])
    (ROOT / "reports/v16_evaluation.json").write_text(json.dumps(results, indent=2)+"\n")


if __name__ == "__main__":
    main()
