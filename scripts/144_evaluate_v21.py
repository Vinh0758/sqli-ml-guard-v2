"""Lock V21 on development requests before measuring historical surveys."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
old = runpy.run_path(str(ROOT / "scripts/142_evaluate_v20.py"))
selection, prep, v = old["selection"], old["prep"], old["v"]
from sqliguard.hybrid import Hybrid, LIMIT
from sqliguard.tiny_transformer import score
from sqliguard.dataio import group_key

OUT = ROOT / "models/v21"


def breakdown(y, lengths, predictions):
    result = {}
    for key, mask in (("short", lengths <= 128), ("middle", (lengths > 128) & (lengths <= LIMIT)),
                      ("long", lengths > LIMIT)):
        pos, neg = mask & (y == 1), mask & (y == 0)
        row = dict(positive=int(pos.sum()), negative=int(neg.sum()))
        for name, pred in predictions.items():
            row[name] = dict(tp=int(pred[pos].sum()), fp=int(pred[neg].sum()))
        result[key] = row
    return result


@threadpool_limits.wrap(limits=2)
def main():
    selection["main"](Hybrid, LIMIT, OUT)
    rules = {name: json.loads((ROOT / f"reports/{name}_selection.json").read_text())["selected"]
             for name in ("v20", "v21")}
    model = selection["load"](rules["v20"]["epoch"])
    epoch = rules["v21"]["epoch"]
    hybrid = selection["load"](epoch, Hybrid, OUT)
    bundle = v["ev"]["v8"]["models"]()
    mono = joblib.load(v["MODEL"])
    if bundle[-1] != prep["sel"]["base"]["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    historical = json.loads((ROOT / "reports/v20_http.json").read_text())
    report = {}
    for name, rows in old["sources"]():
        if name == "http":
            report["benchmark"] = old["benchmark"](rows, model, rules["v20"], bundle, mono,
                (hybrid, rules["v21"], LIMIT, OUT / f"epoch{epoch}.pt"))
            print(report["benchmark"], flush=True)
        texts = [t for fields, _ in rows for t in fields]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        y = np.array([label for _, label in rows])
        lengths = np.maximum.reduceat([len(t.encode()) for t in texts], starts)
        groups = [json.dumps(sorted(prep["micro"]["prior"]["shape"](group_key(t)) for t in a))
                  for a, _ in rows]
        ids = np.unique(groups, return_inverse=True)[1]
        with np.load(prep["OUT"] / f"{name}.npz") as d:
            for key, arr in (("y", y), ("ids", ids), ("starts", starts)):
                if not np.array_equal(arr, d[key]):
                    raise ValueError(f"Unaligned {name} {key}")
            predictions = dict(v13=np.maximum.reduceat(d["original"], starts) >= 0)
        for key, net, limit in (("v20", model, 128), ("v21", hybrid, LIMIT)):
            logits = np.maximum.reduceat(score(net, texts, limit), starts)
            predictions[key] = logits.astype(float) >= rules[key]["cutoff"]
        result = dict(length=breakdown(y, lengths, predictions))
        for key, pred in predictions.items():
            result[key] = v["ev"]["metrics"](y, pred.astype(float), ids)
            if key != "v21":
                for metric, item in result[key].items():
                    if item["count"] != historical[name][key][metric]["count"]:
                        raise ValueError(f"Changed reference {name} {key}")
        gained = predictions["v21"] & ~predictions["v13"]
        lost = predictions["v13"] & ~predictions["v21"]
        result["vs_v13"] = dict(extra_tp=int(gained[y == 1].sum()), extra_fp=int(gained[y == 0].sum()),
                                lost_tp=int(lost[y == 1].sum()), removed_fp=int(lost[y == 0].sum()))
        report[name] = result
        print(name, result["vs_v13"], flush=True)
    (ROOT / "reports/v21_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
