"""Join quality and cost, excluding single-class sources from macro scores."""
import csv
import json
from pathlib import Path

REPORTS = Path(__file__).resolve().parents[1] / "reports"


def main():
    quality = json.loads((REPORTS / "v37_quality.json").read_text())
    speed = json.loads((REPORTS / "v37_speed.json").read_text())["models"]
    versions = sorted(speed, key=lambda v: -quality["macro"][v]["f1"])
    if any(speed[v]["mismatches"] for v in versions):
        raise ValueError("Check single-request inference")
    sources = {k: rows for k, rows in quality["sources"].items() if rows["v13"]["f1"] is not None}
    table = []
    for v in versions:
        quality_row = quality["macro"][v]
        timing = speed[v]
        row = dict(model=v, **quality_row, MiB=timing["bytes"]/2**20, median_ms=timing["median_ms"],
                   p95_ms=timing["p95_ms"], req_s=timing["rps"])
        for omit in sources:
            row["f1_without_"+omit] = sum(r[v]["f1"] for k, r in sources.items() if k != omit)/(len(sources)-1)
        table.append(row)
    with (REPORTS / "v37_summary.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    for omit in sources:
        print(omit, max(table, key=lambda r: r["f1_without_"+omit])["model"])
    for row in table:
        print("|", row["model"], "|", " | ".join(f"{row[k]*100:.2f}" for k in
              ("precision", "recall", "f1", "fpr")), "|", " | ".join(f"{row[k]:.3f}" for k in
              ("MiB", "median_ms", "p95_ms", "req_s")), "|")


if __name__ == "__main__":
    main()
