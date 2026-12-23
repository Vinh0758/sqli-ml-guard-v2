"""Cache only base scores and cluster IDs, never raw shopping strings."""
import json
from pathlib import Path
import runpy

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
shop = runpy.run_path(str(ROOT / "scripts/124_shopping_survey.py"))
micro = shop["micro"]
v = micro["v"]
DATA = ROOT / "data/processed/v14"


def main():
    torch.set_num_threads(2)
    bundle = v["ev"]["v8"]["models"]()
    DATA.mkdir(parents=True, exist_ok=True)
    ref = json.loads((ROOT / "reports/shopping_survey.json").read_text())
    for name, values, meta in shop["datasets"]():
        if meta["kept"] != ref[name]["kept"]:
            raise ValueError("Survey changed")
        cnn, lr = v["ev"]["v8"]["score"](list(values.values()), bundle)
        ids = np.unique([micro["prior"]["shape"](k) for k in values], return_inverse=True)[1]
        np.savez(DATA / f"{name}.npz", cnn=cnn, lr=lr, ids=ids, hashes=bundle[-1])
        print(name, len(ids), flush=True)


if __name__ == "__main__":
    main()
