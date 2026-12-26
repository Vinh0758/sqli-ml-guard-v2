"""Compare a fixed random forest to V31 on archived development features."""
import hashlib
import json
from pathlib import Path
import sys

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.stack31 import fit_augmented, sample_extra
from sqliguard.reliability40 import bootstrap, intervals, rates

DATA = ROOT / "data/processed/v31"
REPORTS = ROOT / "reports"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ref = json.loads((REPORTS / "v31_training.json").read_text())
    path = ROOT / "models/v31/stack.joblib"
    if digest(path) != ref["sha256"]:
        raise ValueError("Unexpected V31 artifact")
    base = joblib.load(path)
    cfg = ref["selected"]
    model = RandomForestClassifier(n_estimators=256, min_samples_leaf=5, random_state=42)
    with np.load(DATA / "dev.npz") as dev, np.load(DATA / "clinc.npz") as clinc:
        model, trials = fit_augmented(dev["x"], dev["y"], dev["ids"], dev["split"],
                                      sample_extra(clinc["train"], 64), estimator=model)
    selected = trials[2]
    if (cfg["added"], cfg["weight"], cfg["budget"], selected["budget"]) != (64, 1., 2, 2):
        raise ValueError("Comparison settings changed")
    artifact = ROOT / "models/v42/stack.joblib"
    artifact.parent.mkdir(exist_ok=True, parents=True)
    joblib.dump(model, artifact)
    training = dict(selected=selected, sha256=digest(artifact), params=model.get_params(),
                    inputs={k: digest(DATA / (k+".npz")) for k in ("dev", "clinc")})
    (REPORTS / "v42_training.json").write_text(json.dumps(training, indent=2)+"\n")
    print(selected, flush=True)
    old = json.loads((REPORTS / "v40_intervals.json").read_text())
    rng = np.random.default_rng(42)
    points, samples = [], []
    result = dict(sources={}, macro_sources=[], seed=42, repeats=5000)
    for name, row in old["sources"].items():
        with np.load(DATA / (name+".npz")) as d:
            x, y, groups = d["x"], d["y"], d["ids"]
        pred = np.column_stack([base.predict_proba(x)[:, 1] >= cfg["threshold"],
                                model.predict_proba(x)[:, 1] >= selected["threshold"]])
        counts, draws = bootstrap(y, pred, groups, rng)
        table = {k: dict(zip(("tp", "fp", "fn", "tn"), c.tolist()))
                 for k, c in zip(("v31", "v42"), counts)}
        if table["v31"] != row["counts"]["v31"] or len(np.unique(groups)) != row["groups"]:
            raise ValueError("Survey mismatch "+name)
        point = rates(counts)
        result["sources"][name] = dict(counts=table, metrics=intervals(point, draws, "v42"))
        print(name, table["v42"])
        if len(np.unique(y)) == 2:
            result["macro_sources"].append(name)
            points.append(point)
            samples.append(draws)
    result["macro"] = intervals(np.mean(points, axis=0), np.mean(samples, axis=0), "v42")
    if result["macro_sources"] != old["macro_sources"] or result["macro"]["v31"] != old["macro"]["v31"]:
        raise ValueError("Bootstrap mismatch")
    print(result["macro"]["v42"], result["macro"]["v42_minus_v31"])
    (REPORTS / "v42_results.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
