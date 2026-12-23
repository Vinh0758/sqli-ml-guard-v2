"""Cache teacher margins for a reproducible subset of the V7 training split."""
import hashlib
from pathlib import Path
import runpy

import joblib
import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/126_train_v14.py"))
v = base["v"]
v8 = v["ev"]["v8"]
OUT = ROOT / "data/processed/v22/teacher.npz"


def sample(frame):
    # Keep both small sources intact; cap each large source/label cell.
    return np.sort(
        np.concatenate([g.sample(n=min(12000, len(g)), random_state=42).index.to_numpy()
                        for _, g in frame.groupby(["source", "Label"], sort=True)]))


@threadpool_limits.wrap(limits=3)
def main():
    torch.set_num_threads(3)
    bundle = v8["models"]()
    if bundle[-1] != base["REF"]["hashes"]:
        raise ValueError("Teacher mismatch")
    frame = pd.read_csv(v8["TRAIN"], keep_default_na=False)
    idx = sample(frame)
    print(len(idx), flush=True)
    cnn, lr = v8["score"](frame.iloc[idx].Sentence.tolist(), bundle)
    margins = base["design"](dict(cnn=cnn, lr=lr), joblib.load(v["MODEL"]))[:, 0]
    OUT.parent.mkdir(exist_ok=True, parents=True)
    np.savez(OUT, idx=idx, margins=margins, hashes=bundle[-1],
             digest=hashlib.sha256(v8["TRAIN"].read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
