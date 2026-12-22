"""Continue each V5 expanded run for one pass over every V6 row."""
from pathlib import Path
import json
import runpy

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
trainer = runpy.run_path(str(ROOT / "scripts/86_train_v5.py"))
sha = trainer["base"]["sha"]


def main():
    torch.set_num_threads(2)
    out = ROOT / "models/v6"
    out.mkdir(exist_ok=True)
    path = ROOT / "data/processed/v6/train.csv"
    split = json.loads((ROOT / "reports/v6_split.json").read_text())
    if sha(path) != split["train_sha256"]:
        raise ValueError("Split changed")
    frame = pd.read_csv(path, keep_default_na=False, dtype={"Sentence": str})
    old = pd.read_csv(ROOT / "data/processed/v5/train.csv", keep_default_na=False)
    pd.testing.assert_frame_equal(frame.head(len(old)), old)
    parents = json.loads((ROOT / "reports/v5_training.json").read_text())["runs"]
    report = dict(epochs=1, lr=.0002, replacement=False, train_sha256=sha(path), runs={})
    for seed in (42, 43, 44):
        name = f"expanded_{seed}"
        parent = ROOT / f"models/v5/{name}.pt"
        if sha(parent) != parents[name]["sha256"]:
            raise ValueError("Parent changed")
        row = trainer["train"](frame, parent, len(frame), seed, "expanded",
                               output=out, full_pass=True, epochs=1, lr=report["lr"])
        report["runs"][name] = dict(row, parent_sha256=sha(parent))
        (ROOT / "reports/v6_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
