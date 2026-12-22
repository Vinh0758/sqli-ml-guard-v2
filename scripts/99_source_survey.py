"""Count alerts on candidate groups. Keep original labels separate from model results."""
import json
from pathlib import Path
import runpy

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
inventory = runpy.run_path(str(ROOT / "scripts/98_source_inventory.py"))
checkpoint = runpy.run_path(str(ROOT / "scripts/87_evaluate_v5.py"))["checkpoint"]
from sqliguard.charcnn import encode, predict


def main():
    torch.set_num_threads(2)
    index = pd.read_csv(ROOT / "data/interim/source_inventory.csv")
    report = json.loads((ROOT / "reports/source_inventory.json").read_text())
    data = index.merge(inventory["sources"](), on=["source", "row", "split", "family"],
                       validate="one_to_one")
    if len(data) != len(index) or len(data) != report["retained"]:
        raise ValueError("Inventory mismatch")
    data = data.sort_values("text", key=lambda s: s.str.len(), kind="stable")
    models = {}
    for seed in (42, 43, 44):
        model, vocab = checkpoint(f"expanded_{seed}", 0, "v6")
        if seed == 42:
            dictionary = vocab
            inputs = [encode(s, vocab) for s in data.text]
        elif dictionary != vocab:
            raise ValueError("Changed vocabulary")
        data["alerts"] = predict(model, inputs)[0].numpy() >= .5
        counts = data.groupby(["source", "split", "family"]).alerts.agg(["size", "sum"])
        models[str(seed)] = counts.reset_index().to_dict("records")
        print(seed, data.groupby("source").alerts.sum().to_dict(), flush=True)
    result = dict(threshold=.5, models=models)
    (ROOT / "reports/source_survey.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
