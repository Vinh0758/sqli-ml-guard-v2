"""Compare locked V34 to V30 and V33 with paired cluster resampling."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/181_train_v34.py"))
audit = train["audit"]


def paired(old, new, groups):
    if not len(old):
        return None
    ids = np.unique(groups, return_inverse=True)[1]
    size = np.bincount(ids)
    diff = np.bincount(ids, weights=new.astype(float)-old.astype(float))
    rng = np.random.default_rng(42)
    samples = []
    for _ in range(20):
        idx = rng.integers(len(size), size=(100, len(size)))
        samples.extend(diff[idx].sum(1)/size[idx].sum(1))
    return dict(groups=len(size), added=int(sum(new & ~old)), removed=int(sum(old & ~new)),
                delta_pp=float(100*diff.sum()/size.sum()),
                ci95_pp=np.percentile(np.array(samples)*100, [2.5, 97.5]).tolist())


def main():
    cfg = json.loads((ROOT / "reports/v34_training.json").read_text())
    model = audit["v"]["read_model"](train["PATH"], cfg["sha256"])
    threshold = cfg["trials"][cfg["selected"]]["threshold"]
    v30, _, limit, _ = audit["base"]["load"]()
    v33 = audit["load"]()
    ref = json.loads((ROOT / "reports/v30_results.json").read_text())
    other = json.loads((ROOT / "reports/v33_results.json").read_text())
    out = {}
    for name, expected in ref.items():
        with np.load(train["DATA"] / f"{name}.npz") as d:
            x, y, groups, extra = d["x"], d["y"], d["ids"], d["extra"]
        p = v30.predict_proba(x)[:, 1]
        pred = dict(v30=p >= limit, control=p >= cfg["trials"]["control"]["threshold"],
                    v33=v33(x, extra), v34=model.predict_proba(x)[:, 1] >= threshold)
        row = {}
        for label, key in [(1, "tp"), (0, "fp")]:
            m = y == label
            stats = {k: int(a[m].sum()) for k, a in pred.items()}
            if stats["v30"] != expected["v30"][key] or stats["v33"] != other[name][key]:
                raise ValueError("Baseline mismatch")
            stats["n"] = int(m.sum())
            for k in ("v30", "control", "v33"):
                stats["vs_"+k] = paired(pred[k][m], pred["v34"][m], groups[m])
            row[key] = stats
        out[name] = row
        print(name, *(list(r.values())[:5] for r in row.values()))
    (ROOT / "reports/v34_results.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
