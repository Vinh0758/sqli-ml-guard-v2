"""Run after step 76. The V3 candidate changes routing, not the trained heads."""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from sqliguard.evaluation import grouped
from sqliguard.routing import V2, GRID, dev_mask, choose, route

CACHE = ROOT/"data/processed/v3"


def summarize(scores, labels, groups, band):
    old, used = route(scores,V2)
    new, routed = route(scores,band)
    stats = dict(rows=len(labels),groups=len(np.unique(groups)),
                 v2_calls=int(used.sum()),v3_calls=int(routed.sum()),
                 v2_flags=int(old.sum()),v3_flags=int(new.sum()))
    if (labels == -1).all():
        return stats
    stats["metrics"] = grouped(labels, {"cascade":old,"new_cascade":new,
                                       "cnn":(scores[:,1]>=.5).astype(int)},groups)
    stats["v2_early_misses"] = int(((labels==1)&~used&(old==0)).sum())
    stats["fixed_misses"] = int(((labels==1)&(old==0)&(new==1)).sum())
    stats["new_misses"] = int(((labels==1)&(old==1)&(new==0)).sum())
    return stats


def main():
    data,dev = {},[]
    for name in ("kaggle","rb","mendeley"):
        with np.load(CACHE/f"{name}.npz") as a:
            p,y,g = a["scores"],a["y"],a["groups"]
        tune = dev_mask(g)
        if set(g[tune]) & set(g[~tune]):
            raise ValueError("Calibration overlap")
        dev.append((p[tune], y[tune]))
        data[name] = (p[~tune],y[~tune],g[~tune])
    band = choose(dev)
    config = dict(version="v3",weights="v2",low=band[0],high=band[1],
                  sha256=json.loads((ROOT/"reports/comparison_v2.json").read_text())["sha256"])
    out = ROOT/"models/v3"
    out.mkdir(exist_ok=True,parents=True)
    (out/"routing.json").write_text(json.dumps(config,indent=2)+"\n","utf8")
    report = dict(config=config, grid_size=len(GRID), selection="equal-source mean F1",
                  development={n:len(y) for n,(_,y) in zip(data,dev)},bootstrap=2000,
                  seed=42, holdout={}, survey={})
    for name,(p,y,g) in data.items():
        report["holdout"][name] = summarize(p,y,g,band)
    for name in ("wiki","zenodo","lazada"):
        with np.load(CACHE/f"{name}.npz") as a:
            report["survey"][name] = summarize(a["scores"],a["y"],a["groups"],band)
    (ROOT/"reports/v3_routing.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n","utf8")
    print(band,report["development"])
    for name, stats in report["holdout"].items():
        print(name,stats["rows"],stats["v2_calls"],stats["v3_calls"])
        for key in ("cascade","new_cascade","cnn"):
            m=stats["metrics"][key]
            print(key,m["fp"],m["fn"],m["f1"])
    print(report["survey"])


if __name__=="__main__":
    main()
