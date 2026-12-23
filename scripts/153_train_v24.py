"""Audit negative-label provenance and test zero-weight exclusions in fine-tuning."""
import json
from pathlib import Path
import runpy

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/146_train_v22.py"))
OUT = ROOT / "models/v24"
PREFIX = r"(?i)^\s*(select|insert|delete|update|create|drop|alter|show|with)\b"


def exclude(base, eligible, dropped):
    if (dropped & ~eligible).any() or not (eligible & ~dropped).any():
        raise ValueError("Invalid exclusion")
    w = base.clone()
    w[dropped] = 0
    w[eligible] *= base[eligible].sum()/w[eligible].sum()
    return w


def audit(frame, margins):
    sql = frame.source.eq("sqlia") & frame.Label.eq(0)
    d = frame.loc[sql, ["Sentence"]].assign(alert=margins.numpy()[sql.to_numpy()] >= 0)
    original = pd.concat(runpy.run_path(str(ROOT / "scripts/102_zenodo_inventory.py"))["sources"]())
    matches = d.merge(original, left_on="Sentence", right_on="text", how="left")
    if (len(matches) != len(d) or not matches.archive.eq("sqlia_cleaned_dataset_package.rar").all()
            or not matches.part.eq("train").all() or not matches.label.eq(0).all()):
        raise ValueError("Source provenance changed")
    prefix = d.Sentence.str.extract(PREFIX)[0].str.lower().fillna("other")
    d = d.assign(prefix=prefix, chars=d.Sentence.str.len())
    report = {}
    for flag, group in d.groupby("alert"):
        report["alert" if flag else "no_alert"] = dict(n=len(group),
            median_chars=float(group.chars.median()), prefix=group.prefix.value_counts().to_dict())
    # Row numbers only. Recover original context locally for manual adjudication.
    ids = matches.loc[matches.alert, ["archive", "part", "row", "label"]].copy()
    ids["review"] = "pending"
    if len(ids) != 209 or len(d) != 427:
        raise ValueError("Population changed")
    ids.to_csv(ROOT / "data/interim/v24_review_ids.csv", index=False)
    (ROOT / "reports/v24_audit.json").write_text(json.dumps(report, indent=2)+"\n")
    return sql.to_numpy(copy=True)


def main():
    frame, margins = train["dataset"]()
    eligible = audit(frame, margins)
    target = eligible & (margins.numpy() >= 0)
    random = np.zeros(len(frame), dtype=bool)
    random[np.random.default_rng(42).choice(np.flatnonzero(eligible), target.sum(), replace=False)] = True
    base = train["weights"](frame.source)
    variants = dict(control=(base, True), random=(exclude(base, eligible, random), True),
                    quarantine=(exclude(base, eligible, target), True))
    train["fit"](frame, margins, variants, OUT)


if __name__ == "__main__":
    main()
