"""Recompute all surveys and verify historical counts before exporting."""
import csv
import json
from pathlib import Path
import runpy

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
bench = runpy.run_path(str(ROOT / "scripts/188_benchmark_v37.py"))
report = bench["report"]
from sqliguard.metrics37 import metrics, macro


def check(name, rows):
    for k in ("v13", "v22", "v23", "v26"):
        cfg = report(("v26" if k == "v13" else k)+"_http")
        counts = cfg[name][cfg.get("selected", k)]
        for key, metric in (("tp", "recall"), ("fp", "fpr")):
            if rows[k][key] != counts.get(metric, {}).get("count", 0):
                raise ValueError((name, k, metric))
    for key, label, code in (("tp", "sqli", "1"), ("fp", "normal", "0")):
        a = report("v28_results")["sources"][name]
        b = report("v30_results")[name]
        c = report("v32_results")["sources"][name][label]
        d = report("v36_results")[name][code]
        ref = dict(v27=a["old_"+key], v28=a[key], v29=b["v29"][key], v30=b["v30"][key],
                   v32=c["priority"]+c["review"], priority=c["priority"],
                   v33=report("v33_results")[name][key], v34=report("v34_results")[name][key]["v34"],
                   v35=d["v35"], v36=d["v36"])
        for k in ("v31", "v31b"):
            ref[k] = report(k+"_results")["sources"][name][key]["v31"]
        for k, value in ref.items():
            if rows[k][key] != value:
                raise ValueError((k, name, key, value, rows[k][key]))


@threadpool_limits.wrap(limits=2)
def main():
    models, _ = bench["load"]()
    sources = {}
    for name in report("v30_results"):
        rows = {}
        with np.load(bench["DATA"] / f"{name}.npz") as d:
            x, extra, y = d["x"], d["extra"], d["y"]
        for k in bench["VERSIONS"]:
            p = bench["classify"](k, x, models, extra)
            if k == "v32":
                rows["priority"] = metrics(y, p == 2)
            rows[k] = metrics(y, p > 0)
        check(name, rows)
        sources[name] = rows
    summary = {k: macro([r[k] for r in sources.values()]) for k in rows}
    for k in sorted(summary, key=lambda k: -summary[k]["f1"]):
        print(k, *(round(a, 4) for a in summary[k].values()))
    path = ROOT / "reports/v37_quality"
    path.with_suffix(".json").write_text(json.dumps(dict(macro=summary, sources=sources), indent=2)+"\n")
    with path.with_suffix(".csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["source", "model", *rows["v13"]])
        for name, results in sources.items():
            for k, stats in results.items():
                writer.writerow([name, k, *stats.values()])


if __name__ == "__main__":
    main()
