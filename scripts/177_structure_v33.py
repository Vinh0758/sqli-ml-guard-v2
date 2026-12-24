"""Verify request alignment before saving anonymous structural features."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/176_audit_v32.py"))
cache = base["cache"]
source = cache["v"]["cache"]
from sqliguard.dataio import group_key
from sqliguard.structure33 import aggregate

OUT = ROOT / "data/processed/v33"


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    shape = source["prior"]["shape"]
    names = set(json.loads((ROOT / "reports/v32_results.json").read_text())["sources"]) | {"dev"}
    for name, rows in source["datasets"]():
        if name not in names:
            raise ValueError("Unexpected source")
        with np.load(cache["OUT"] / f"{name}.npz") as d:
            groups = [json.dumps(sorted(shape(group_key(t)) for t in a)) for a, _ in rows]
            np.testing.assert_array_equal(d["ids"], np.unique(groups, return_inverse=True)[1])
            np.testing.assert_array_equal(d["y"], [label for _, label in rows])
            np.savez(OUT / f"{name}.npz", extra=aggregate(rows), **dict(d))
        print(name, len(rows), flush=True)
        names.remove(name)
        if not names:
            return
    raise ValueError("Missing sources")


if __name__ == "__main__":
    main()
