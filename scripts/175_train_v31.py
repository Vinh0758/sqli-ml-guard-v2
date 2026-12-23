"""Lock augmentation on grouped dev predictions before evaluating surveys."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
cache = runpy.run_path(str(ROOT / "scripts/173_cache_v31.py"))
folder = cache["OUT"]
from sqliguard.stack31 import fit_augmented, rank, sample_extra


def compare(y, old, pred):
    result = {}
    for label, key in [(1, "tp"), (0, "fp")]:
        mask = y == label
        result[key] = dict(n=int(mask.sum()), v30=int(old[mask].sum()), v31=int(pred[mask].sum()),
                           added=int((mask & pred & ~old).sum()), removed=int((mask & old & ~pred).sum()))
    return result


@threadpool_limits.wrap(limits=2)
def main(weighted=False):
    baseline, _ = cache["models"]()
    config = cache["cfg"]
    target = config["oof_tp"]
    trials, models = [], {}
    with np.load(folder / "dev.npz") as dev, np.load(folder / "clinc.npz") as data:
        arms = [(64, w) for w in (.1, .25, .5)] if weighted else [(n, 1.) for n in (0, 64, 172, 344, 688)]
        for n, weight in arms:
            extra = sample_extra(data["train"], n) if n else np.empty((0, 6))
            model, stats = fit_augmented(dev["x"], dev["y"], dev["ids"], dev["split"], extra, weight)
            if not n and stats[-1]["threshold"] != config["threshold"]:
                raise ValueError("Baseline changed")
            models[n, weight] = model
            trials.extend(dict(added=n, weight=weight, **row) for row in stats)
    best = max((a for a in trials if a["added"]), key=lambda a: rank(a, target))
    model = models[best["added"], best["weight"]]
    version = "v31b" if weighted else "v31"
    artifact = ROOT / f"models/{version}/stack.joblib"
    artifact.parent.mkdir(exist_ok=True, parents=True)
    joblib.dump(model, artifact)
    selection = dict(selected=best, trials=trials, sha256=hashlib.sha256(artifact.read_bytes()).hexdigest())
    (ROOT / f"reports/{version}_training.json").write_text(json.dumps(selection, indent=2)+"\n")
    print(best, flush=True)

    def predict(x):
        return (baseline.predict_proba(x)[:, 1] >= config["threshold"],
                model.predict_proba(x)[:, 1] >= best["threshold"])

    out = dict(sources={}, clinc={})
    with np.load(folder / "clinc.npz") as data:
        for part in ("test", "oos_test"):
            old, new = predict(data[part])
            out["clinc"][part] = dict(n=len(old), v30=int(old.sum()), v31=int(new.sum()))
    ref = json.loads((ROOT / "reports/v30_results.json").read_text())
    for name in ref:
        with np.load(folder / f"{name}.npz") as d:
            row = compare(d["y"], *predict(d["x"]))
        if any(row[key]["v30"] != ref[name]["v30"][key] for key in ("tp", "fp")):
            raise ValueError("Unexpected baseline")
        out["sources"][name] = row
        print(name, row["tp"]["v31"], row["fp"]["v31"])
    print(out["clinc"])
    (ROOT / f"reports/{version}_results.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
    main(weighted=True)
