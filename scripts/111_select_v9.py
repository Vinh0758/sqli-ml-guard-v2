"""Fit the score mapping and lock a review threshold on separate groups."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
prep = runpy.run_path(str(ROOT / "scripts/109_v9_scores.py"))
from sqliguard.triage import SOURCES, BASE, fit, select


def main():
    rule = json.loads((ROOT / "reports/v8_selection.json").read_text())
    if rule["selected"]["lr_weight"] or rule["selected"]["threshold"] != BASE:
        raise ValueError("Unexpected V8 baseline")
    train, dev, sizes = {}, {}, {}
    for source in (*SOURCES, "http"):
        with np.load(prep["OUT"] / f"{source}.npz") as cache:
            if cache["hashes"].tolist() != rule["hashes"]:
                raise ValueError("Inconsistent weights")
            cnn, lr = cache["cnn"], cache["lr"]
            if source == "http":
                http = cnn, lr, cache["starts"]
                sizes[source] = dict(fit=0, select=len(http[-1]))
                continue
            mask, y = cache["fit"], cache["y"]
            train[source] = y[mask], cnn[:, mask], lr[mask]
            dev[source] = y[~mask], cnn[:, ~mask], lr[~mask]
            sizes[source] = dict(fit=int(mask.sum()), select=int((~mask).sum()))
    model = fit(train)
    report = select(dev, http, model)
    report.update(mapping=model, hashes=rule["hashes"], sizes=sizes)
    print(sizes, model, report["selected"], flush=True)
    (ROOT / "reports/v9_selection.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
