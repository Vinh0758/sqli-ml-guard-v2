"""Prepare grouped development scores from V8. No test rows used to fit V9."""
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
v8 = runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
from sqliguard.dataio import group_key

OUT = ROOT / "data/processed/v9"
shape = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))["shape"]


def fit_mask(keys):
    return np.array([hashlib.sha256(("v9/" + k).encode()).digest()[0] < 128 for k in keys])


def main():
    torch.set_num_threads(2)
    OUT.mkdir(parents=True, exist_ok=True)
    bundle = v8["models"]()
    for name, texts, y, families in v8["base"]["base"]["evaluation_sets"](v8["TRAIN"], development=True):
        keys = [group_key(s) for s in texts]
        mask = fit_mask([shape(k) for k in keys] if name == "rb" else keys)
        cnn, lr = v8["score"](texts, bundle)
        np.savez(OUT / f"{name}.npz", y=y, fit=mask, cnn=cnn, lr=lr,
                 families=np.asarray(families, dtype=str), hashes=bundle[-1])
        print(name, len(y), mask.sum(), flush=True)


if __name__ == "__main__":
    main()
