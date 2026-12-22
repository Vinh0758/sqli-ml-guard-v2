"""Reserve one representative per new training-side template, without fitting."""
import hashlib
import json
from pathlib import Path
import runpy

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
split = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))
inventory = runpy.run_path(str(ROOT / "scripts/98_source_inventory.py"))
from sqliguard.dataio import group_key

EXPECTED = "588518a164c0771e84b87404d0093341938e414f12b830cd2217129baf175bb6"


def choose(pool):
    mixed = pool.groupby("shape").type.transform("nunique").gt(1)
    return pool.loc[~mixed].drop_duplicates("shape")


def inventory_split(frame, known):
    # An inventory may legitimately have zero rows of either class.
    d = frame.copy()
    d["Label"] = d.Vulnerability_Status.map({"No": 0, "Yes": 1})
    d["type"] = d.Injection_Type.map(split["TYPES"])
    if d.Label.isna().any() or d.type.isna().any() or not d.type.eq("benign").equals(d.Label.eq(0)):
        raise ValueError("Unexpected labels")
    d = d.loc[d.SQL_Query.str.len().between(1, 1000) & d.key.ne("") & ~d.key.isin(known)]
    d = d.sample(frac=1, random_state=42).drop_duplicates("key").copy()
    d["shape"] = d.key.map(split["shape"])
    old_shapes = set(map(split["shape"], known))
    new = d.loc[~d["shape"].isin(old_shapes)]
    train = new["shape"].map(split["bucket"]).lt(40)
    return new.loc[train], new.loc[~train]


def main():
    interim = ROOT / "data/interim"
    path = interim / "rb_candidate.csv"
    if not path.exists():
        runpy.run_path(str(ROOT / "scripts/89_sample_v6.py"))["draw_sample"](path, .13, .23)
    if hashlib.sha256(path.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Wrong candidate sample")
    known = inventory["prior_keys"]()
    known.update(inventory["sources"]().text.map(group_key))
    for old in ("v2_rb.csv", "v6_rb.csv"):
        for chunk in pd.read_csv(interim / old, usecols=["SQL_Query"], chunksize=50000,
                                 dtype=str, keep_default_na=False):
            known.update(chunk.SQL_Query.map(group_key))
    print("Prior groups", len(known), flush=True)
    frame = pd.read_csv(path, keep_default_na=False, dtype=str)
    raw = len(frame)
    # Group-level exclusions protect against contradictory subtype annotations too.
    keys = frame.SQL_Query.map(group_key)
    mixed = frame.groupby(keys).Injection_Type.transform("nunique").gt(1)
    frame["key"] = keys
    mixed |= frame.groupby(keys).Vulnerability_Status.transform("nunique").gt(1)
    frame = frame.loc[~mixed].copy()
    del keys
    pool, unused = inventory_split(frame, known)
    chosen = choose(pool)
    if set(chosen.key) & known or not chosen["shape"].map(split["bucket"]).lt(40).all():
        raise ValueError("Training boundary violation")
    chosen[["Label", "type"]].to_csv(interim / "rb_candidate_index.csv", index_label="row")
    report = dict(sample_sha256=EXPECTED, seed=42, interval=[.13, .23], raw=raw,
                  conflicting_subtype_rows=int(mixed.sum()), prior_keys=len(known),
                  eligible_train=len(pool), train_classes=pool.Label.value_counts().to_dict(),
                  nontrain_classes=unused.Label.value_counts().to_dict(), excluded_nontrain=len(unused),
                  retained=len(chosen), by_family=chosen.type.value_counts().to_dict(),
                  positive=int(chosen.Label.sum()))
    print(report)
    (ROOT / "reports/rb_inventory.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
