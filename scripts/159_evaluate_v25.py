"""Paired comparison with unchanged V13 and a context-free threshold shift."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/158_train_v25.py"))
prep = train["prep"]
old = prep["old"]


def evaluate(d, offsets):
    y = d["y"]
    baseline = train["predict"](d, {})
    contextual = train["predict"](d, offsets)
    global_rule = np.maximum.reduceat(d["margin"], d["starts"]) + offsets["search"] >= 0
    affected = np.logical_or.reduceat(np.isin(d["roles"], list(offsets)), d["starts"])
    if not np.array_equal(baseline[~affected], contextual[~affected]):
        raise ValueError("Changed unknown fields")
    result = dict(n=len(y), supported=int(affected.sum()),
                  changes=old["transitions"](baseline, contextual, y))
    for label, pred in (("v13", baseline), ("v25", contextual), ("global_shift", global_rule)):
        result[label] = prep["v"]["ev"]["metrics"](y, pred.astype(float), d["ids"])
    return result


def main():
    config = json.loads((ROOT / "reports/v25_selection.json").read_text())
    if set(config["offsets"]) != {"search"}:
        raise ValueError("Global comparator requires exactly one learned search offset")
    report = {}
    for name in ("http", "ecml", "vyy", "web19", "llm19", "modsec", "micro", "wamm", "train"):
        with np.load(prep["OUT"] / f"{name}.npz") as f:
            result = evaluate(dict(f), config["offsets"])
        key = "vyy_positive_survey" if name == "train" else name
        report[key] = result
        print(key, result["supported"], [[int(x["count"]) for x in result[k].values()]
                                        for k in ("v13", "v25", "global_shift")])
    (ROOT / "reports/v25_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
