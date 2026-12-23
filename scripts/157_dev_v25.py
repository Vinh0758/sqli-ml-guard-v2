"""Reconstruct the original V13 development rows with field metadata."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
prep = runpy.run_path(str(ROOT / "scripts/156_context_v25.py"))
from sqliguard.field_context import with_context


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    with with_context():
        p = runpy.run_path(str(ROOT / "scripts/113_http_v10.py"))["development"]()[0]
        n = runpy.run_path(str(ROOT / "scripts/110_http_dev.py"))["development"]()[0]
    rows = [([t], y) for t, y in p] + [(a, 0) for a in n]
    v = prep["v"]
    bundle = v["ev"]["v8"]["models"]()
    if bundle[-1] != prep["prep"]["sel"]["base"]["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    prep["cache"]("dev", rows, bundle, joblib.load(v["MODEL"]))
    with np.load(prep["OUT"] / "dev.npz") as d, np.load(ROOT / "data/processed/v19/dev.npz") as ref:
        for key in ("starts", "y", "ids"):
            np.testing.assert_array_equal(d[key], ref[key])
        np.testing.assert_allclose(d["margin"], ref["original"], atol=1e-5)


if __name__ == "__main__":
    main()
