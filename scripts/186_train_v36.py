"""Choose OJS weights on development data before external scoring."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
http = runpy.run_path(str(ROOT / "scripts/185_http_v36.py"))
prev = http["prev"]
base = prev["train"]["base"]
from sqliguard.balance35 import fit
from sqliguard.stability34 import partitions, rank

PATH = ROOT / "models/v36/stack.joblib"


@threadpool_limits.wrap(limits=2)
def main():
    cfg = json.loads((ROOT / "reports/v35_training.json").read_text())
    with np.load(base["DATA"] / "dev.npz") as d:
        x, y, groups = d["x"], d["y"], d["ids"]
        splits = partitions(y, groups, d["split"])
    with np.load(http["OUT"] / "ojs.npz") as d:
        if np.intersect1d(d["train"], d["test"]).size or np.any(d["y"][d["train"]] != 0):
            raise ValueError("Invalid supplemental split")
        normal = d["x"][d["train"]]
    models, trials = {}, {}
    for w in (0., .05, .1, .25, .5, 1.):
        key = str(w)
        args = dict(normal=normal, normal_weight=w) if w else {}
        models[key], trials[key] = fit(x, y, groups, splits, float(cfg["selected"]), **args)
        print(key, trials[key], flush=True)
    if trials["0.0"] != cfg["trials"][cfg["selected"]]:
        raise ValueError("V35 control mismatch")
    selected = max((k for k in trials if k != "0.0"), key=lambda k: rank(trials[k]))
    PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(models[selected], PATH)
    report = dict(selected=selected, n_extra=len(normal), trials=trials,
                  sha256=hashlib.sha256(PATH.read_bytes()).hexdigest())
    (ROOT / "reports/v36_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
