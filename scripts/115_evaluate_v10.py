"""Compare locked HTTP queues with paired, template-clustered bootstrap."""
import json
from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
v8 = runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
http = runpy.run_path(str(ROOT / "scripts/105_v7_surveys.py"))
shape = http["params"]["prior"]["shape"]
from sqliguard.dataio import group_key
from sqliguard.http_priority import queues
from sqliguard.triage import features, levels, probability


def paired(old, new, groups):
    if old.shape != new.shape or old.shape != (3, len(groups)) or not len(groups):
        raise ValueError("Invalid pairing")
    _, ids = np.unique(groups, return_inverse=True)
    n = np.bincount(ids)
    rng = np.random.default_rng(42)
    idx = rng.integers(len(n), size=(2000, len(n)))
    denom = n[idx].sum(1)
    values = {}
    for key, a in [("v9", old), ("v10", new), ("delta", new.astype(float)-old)]:
        sums = np.bincount(ids, weights=a.mean(0))
        boot = sums[idx].sum(1)/denom
        values[key] = dict(count=a.sum(1).tolist(), rate=float(a.mean()),
                           ci95=np.quantile(boot, [.025, .975]).tolist())
    return dict(n=len(ids), groups=len(n), **values)


def compare(texts, labels, starts, bundle, config, old, sources):
    cnn, lr = v8["score"](texts, bundle)
    high, review = levels(cnn, probability(features(cnn, lr), old["mapping"]),
                          old["selected"]["cutoff"], starts)
    updated, pending = queues(cnn, lr, config["selected"], starts)
    bounds = np.r_[starts, len(texts)]
    groups = np.array([json.dumps(sorted(shape(group_key(t)) for t in texts[i:j]))
                       for i, j in zip(bounds, bounds[1:])])
    out = {}
    for name, a, b in (("high", high, updated), ("all", high | review, updated | pending)):
        out[name] = {}
        for label, metric in ((1, "recall"), (0, "fpr")):
            mask = labels == label
            if mask.any():
                out[name][metric] = paired(a[:, mask], b[:, mask], groups[mask])
    before, after = high | review, updated | pending
    out["by_source"] = {}
    for source in sorted(set(sources)):
        rows = sources == source
        for label in (0, 1):
            use = rows & (labels == label)
            if not use.any():
                continue
            a, b = before[:, use], after[:, use]
            out["by_source"][f"{source}_{label}"] = dict(n=int(use.sum()),
                gained=(~a & b).sum(1).tolist(), lost=(a & ~b).sum(1).tolist(),
                no_alert_before=(~a).sum(1).tolist(), no_alert_after=(~b).sum(1).tolist())
    print(out["all"], flush=True)
    return out


def main():
    torch.set_num_threads(2)
    old, config = [json.loads((ROOT / f"reports/{v}_selection.json").read_text()) for v in ("v9", "v10")]
    bundle = v8["models"]()
    if old["hashes"] != bundle[-1] or old["hashes"] != config["hashes"]:
        raise ValueError("Model mismatch")
    params = http["params"]["parameter_data"]()[0]
    result = dict(params=compare(params.payload.tolist(), params.y.to_numpy(), np.arange(len(params)),
                                 bundle, config, old, np.repeat("params", len(params))))
    prior = set(pd.read_csv(v8["TRAIN"], keep_default_na=False).Sentence.map(group_key))
    rows = http["requests"](prior, include_source=True)
    starts = np.cumsum([0]+[len(values) for values, _, _ in rows[:-1]])
    result["http"] = compare([s for values, _, _ in rows for s in values],
                             np.array([label for _, label, _ in rows]), starts, bundle,
                             config, old, np.array([source for _, _, source in rows]))
    ref = json.loads((ROOT / "reports/v9_evaluation.json").read_text())
    for name, key in [("params", "http_params"), ("http", "http")]:
        for metric, suffix in [("recall", "tp"), ("fpr", "fp")]:
            if metric not in result[name]["all"]:
                continue
            for tier in ("high", "all"):
                expected = [s["high_"+suffix] + (s["review_"+suffix] if tier == "all" else 0)
                            for s in ref[key]["seeds"]]
                if result[name][tier][metric]["v9"]["count"] != expected:
                    raise ValueError("V9 replay mismatch")
    (ROOT / "reports/v10_evaluation.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
