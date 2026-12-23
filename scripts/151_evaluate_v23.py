"""Lock V23 on development only and compare errors on the eight prior surveys."""
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
old = runpy.run_path(str(ROOT / "scripts/149_evaluate_v22.py"))
student, prep, v = old["student"], old["prep"], old["v"]
from sqliguard.dataio import group_key
from sqliguard.hybrid import LIMIT
from sqliguard.tiny_transformer import score

OUT = ROOT / "models/v23"


def transitions(a, b, y):
    return dict(extra_tp=int((~a & b & (y == 1)).sum()), extra_fp=int((~a & b & (y == 0)).sum()),
                lost_tp=int((a & ~b & (y == 1)).sum()), removed_fp=int((a & ~b & (y == 0)).sum()))


def sources():
    yield from old["old"]["sources"]()
    rows, counts = old["wamm"]["screened"]()
    if counts != json.loads((ROOT / "reports/v22_wamm.json").read_text())["counts"]:
        raise ValueError("WAMM survey changed")
    yield "wamm", rows


@threadpool_limits.wrap(limits=2)
def main(out=OUT, names=("mild", "sqrt", "equal"), target=None):
    student["main"](out, names)
    config = json.loads((ROOT / f"reports/{out.name}_selection.json").read_text())
    chosen = target or config["selected"]["arm"]
    nets = {k: (student["load"](r, out), r["cutoff"]) for k, r in config["arms"].items()}
    ref = json.loads((ROOT / "reports/v22_selection.json").read_text())["selected"]
    nets["v22"] = (student["load"](ref), ref["cutoff"])
    historical = json.loads((ROOT / "reports/v22_http.json").read_text())
    bundle = v["ev"]["v8"]["models"]()
    mono = joblib.load(v["MODEL"])
    if bundle[-1] != prep["sel"]["base"]["REF"]["hashes"]:
        raise ValueError("Base weights changed")
    report = dict(selected=chosen, development_winner=config["selected"]["arm"])
    for name, rows in sources():
        if name == "http":
            def classify(key, fields):
                net, cutoff = nets[key]
                return float(score(net, fields, LIMIT).max()) >= cutoff

            report["benchmark"] = old["benchmark"](rows, {
                "v13": lambda a: prep["sel"]["original"](a, np.array([0]), bundle, mono)[0],
                "v22": lambda a: classify("v22", a),
                out.name: lambda a: classify(chosen, a)})
            print(report["benchmark"], flush=True)
        texts = [s for a, _ in rows for s in a]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        y = np.array([label for _, label in rows])
        lengths = np.maximum.reduceat([len(t.encode()) for t in texts], starts)
        groups = [json.dumps(sorted(prep["micro"]["prior"]["shape"](group_key(t)) for t in a))
                  for a, _ in rows]
        ids = np.unique(groups, return_inverse=True)[1]
        a = prep["sel"]["original"](texts, starts, bundle, mono)
        predictions = {"v13": a}
        for key, (model, cutoff) in nets.items():
            preds = np.maximum.reduceat(score(model, texts, LIMIT), starts).astype(float)
            predictions[key] = preds >= cutoff
        result = dict(length=old["prior"]["breakdown"](y, lengths, predictions))
        for key, pred in predictions.items():
            result[key] = v["ev"]["metrics"](y, pred.astype(float), ids)
        for key, prev in (("v13", "v13"), ("v22", ref["arm"])):
            for metric, item in result[key].items():
                if item["count"] != historical[name][prev][metric]["count"]:
                    raise ValueError(f"Changed reference {name} {key}")
            result["vs_"+key] = transitions(predictions[key], predictions[chosen], y)
        if "control" in predictions:
            if not np.array_equal(predictions["control"], predictions["v22"]):
                raise ValueError("Control does not reproduce V22")
            result["vs_random"] = transitions(predictions["random"], predictions[chosen], y)
        print(name, result["vs_v22"], flush=True)
        report[name] = result
    (ROOT / f"reports/{out.name}_http.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
