"""Paired alert changes versus V35; MWAD codes are not interpreted as labels."""
import json
from pathlib import Path
import runpy

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/186_train_v36.py"))
base = train["base"]
http = train["http"]


def compare(x, y, models):
    old, new = [m.predict_proba(x)[:, 1] >= threshold for m, threshold in models]
    result = {}
    for label in (0, 1):
        mask = y == label
        result[str(label)] = dict(n=int(mask.sum()), v35=int(old[mask].sum()), v36=int(new[mask].sum()),
                                  added=int(sum(mask & new & ~old)), removed=int(sum(mask & old & ~new)))
    return result


@threadpool_limits.wrap(limits=2)
def main():
    models = []
    for version, path in (("v35", train["prev"]["train"]["PATH"]), ("v36", train["PATH"])):
        cfg = json.loads((ROOT / f"reports/{version}_training.json").read_text())
        model = base["audit"]["v"]["read_model"](path, cfg["sha256"])
        models.append((model, cfg["trials"][cfg["selected"]]["threshold"]))
    ref = json.loads((ROOT / "reports/v35_results.json").read_text())
    result = {}
    for name in [*ref["sources"], "mwad", "aiwaf", "ojs"]:
        directory = base["DATA"] if name in ref["sources"] else http["OUT"]
        with np.load(directory / f"{name}.npz") as d:
            idx = d["test"] if name == "ojs" else slice(None)
            row = compare(d["x"][idx], d["y"][idx], models)
        if name != "ojs":
            old = ref["sources"][name] if name in ref["sources"] else ref["new"][name]["codes"]
            if any(row[k][field] != old[k][field] for k in row for field in ("n", "v35")):
                raise ValueError("Survey mismatch")
        result[name] = row
        print(name, *(list(r.values()) for r in row.values()))
    (ROOT / "reports/v36_results.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
