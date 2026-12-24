"""Audit training labels and lock class-preserving group weights on dev."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/181_train_v34.py"))
from sqliguard.balance35 import fit, inventory
from sqliguard.stability34 import partitions, rank
from sqliguard.dataio import group_key, normalize

PATH = ROOT / "models/v35/stack.joblib"


@threadpool_limits.wrap(limits=2)
def main():
    path = base["audit"]["v"]["v29"]["v18"]["v"]["ev"]["v8"]["TRAIN"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != json.loads(
            (ROOT / "reports/v8_training.json").read_text())["train_sha256"]:
        raise ValueError("Training file changed")
    frame = pd.read_csv(path, keep_default_na=False)
    audit = {}
    for key, func in (("exact", str), ("normalized", normalize), ("group_key", group_key)):
        audit[key] = inventory(frame.Sentence.map(func).to_numpy(), frame.Label.to_numpy())
    with np.load(base["DATA"] / "dev.npz") as d:
        x, y, groups = d["x"], d["y"], d["ids"]
        splits = partitions(y, groups, d["split"])
    audit["dev"] = inventory(groups, y)
    print(audit, flush=True)
    models, trials = {}, {}
    for power in (0., .25, .5, .75, 1.):
        key = str(power)
        models[key], trials[key] = fit(x, y, groups, splits, power)
        print(key, trials[key], flush=True)
    ref = json.loads((ROOT / "reports/v34_training.json").read_text())
    if trials["0.0"] != ref["trials"][ref["selected"]]:
        raise ValueError("Control mismatch")
    selected = max((k for k in trials if k != "0.0"), key=lambda k: rank(trials[k]))
    PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(models[selected], PATH)
    out = dict(inventory=audit, selected=selected, trials=trials,
               sha256=hashlib.sha256(PATH.read_bytes()).hexdigest())
    (ROOT / "reports/v35_training.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
