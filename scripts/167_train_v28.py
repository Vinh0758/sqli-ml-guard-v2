"""Compare V28 to the combined V27 queue without selecting on surveys."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
bench = runpy.run_path(str(ROOT / "scripts/164_benchmark_v27.py"))
folder = bench["cache"]["OUT"]
from sqliguard.stack28 import train
from sqliguard.lazy_review import route


def fit():
    with np.load(folder / "dev.npz") as d:
        return train(d["x"], d["y"], d["ids"], d["split"])


def main():
    model, threshold, oof = fit()
    base, limit = bench["config"]()
    out = dict(threshold=threshold, sources={})
    names = json.loads((ROOT / "reports/v26_review.json").read_text())["sources"]
    for name in names:
        with np.load(folder / f"{name}.npz") as d:
            x, y, ids = d["x"], d["y"], d["ids"]
        old = np.array([route(row.__getitem__, base, limit) for row in x]) > 0
        pred = (oof if name == "dev" else model.predict_proba(x)[:, 1]) >= threshold
        pos = y == 1
        recovered = pred & pos & (x < 0).all(1)
        row = dict(n_pos=int(pos.sum()), n_neg=int((~pos).sum()),
                   old_tp=int(old[pos].sum()), old_fp=int(old[~pos].sum()),
                   tp=int(pred[pos].sum()), fp=int(pred[~pos].sum()),
                   gained=int((pred & ~old & pos).sum()), lost=int((old & ~pred & pos).sum()),
                   recovered=int(recovered.sum()), recovered_groups=len(np.unique(ids[recovered])))
        out["sources"][name] = row
        print(name, *row.values())
    (ROOT / "reports/v28_results.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
