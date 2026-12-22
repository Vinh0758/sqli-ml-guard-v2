"""Construct disjoint, local-only inputs for the V2 experiment."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.dataio import group_key, read_kaggle
from sqliguard.split import split_kaggle

RAW = ROOT / "data/raw"
OUT = ROOT / "data/processed/v2"
TYPES = {"None_Type": "benign", "Booleanbased": "boolean", "Error Based": "error_based",
         "Meta_based": "other_sqli", "Stackqueries_based": "stacked",
         "Time-based": "time_based", "Union_based": "union_based"}
WORDS = set("select from where group by order union all insert into values update set delete "
            "call exec and or if then else end having limit join on as like between".split())


def shape(key):
    return re.sub(r"\w+", lambda m: m[0] if m[0] in WORDS else "_", key)


def bucket(key):
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big") % 100


def read(name):
    return pd.read_csv(ROOT / "data" / name, keep_default_na=False, dtype={"Sentence": str})


def reserved():
    audit = runpy.run_path(str(ROOT / "scripts/13_external_audit.py"))
    keys = set(read_kaggle(RAW/"sqli.csv").Sentence.map(group_key))
    keys.update(read("interim/mendeley_candidates.csv").Sentence.map(group_key))
    values = audit["logs"](RAW/"zenodo_17178461.zip", {"alerts_transactions": 0})
    keys.update(group_key(s) for s in values)
    for category in ("babies_toys","electronic","fashion","health_beauty","home_lifestyle"):
        for item in json.loads((RAW / f"lazada_{category}.json").read_text("utf8")):
            keys.update(group_key(r["comment"]) for r in item["reviews"]
                        if isinstance(r["comment"], str))
    return keys


def rb_split(d, known, limit=6000):
    d = d.rename(columns={"SQL_Query":"Sentence"}).copy()
    d["Label"] = d.Vulnerability_Status.map({"No": 0, "Yes": 1})
    d["type"] = d.Injection_Type.map(TYPES)
    if d.Label.isna().any() or d.type.isna().any() or not d.type.eq("benign").equals(d.Label.eq(0)):
        raise ValueError("Unexpected source labels")
    d["source"] = "rbsqli"
    d["key"] = d.Sentence.map(group_key)
    mixed = d.groupby("key").Label.transform("nunique").gt(1)
    keep = d.Sentence.str.len().between(1,1000) & d.key.ne("") & ~d.key.isin(known) & ~mixed
    pool = d[keep].sample(frac=1, random_state=42).drop_duplicates("key").copy()
    pool["shape"] = pool.key.map(shape)
    blocked = {shape(k) for k in known}
    pool = pool[~pool["shape"].isin(blocked)]
    train_mask = pool["shape"].map(bucket) < 40
    train = pool[train_mask]
    if limit is not None:
        train = train.groupby("Label").head(limit)
    dev = pool[~train_mask]
    if set(train["shape"]) & set(dev["shape"]) or min(train.Label.nunique(),dev.Label.nunique()) != 2:
        raise ValueError("Invalid split")
    return train, dev, set(d.key)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    parts = split_kaggle(read("interim/kaggle_clean.csv"))[0]
    for name, part in parts.items():
        pd.testing.assert_frame_equal(part.reset_index(drop=True), read(f"processed/kaggle_{name}.csv"))
    known = reserved()
    train, dev, rb_keys = rb_split(read("interim/v2_rb.csv"), known)
    wiki = read("interim/v2_titles.csv")
    wiki["key"] = wiki.Sentence.map(group_key)
    wiki = wiki[wiki.Sentence.str.len().between(3,150) & wiki.key.ne("") &
                ~wiki.key.isin(known | rb_keys)].drop_duplicates("key").copy()
    wiki = wiki.assign(source="viwiki", Label=0, type="benign")
    cols = ["Sentence","Label","type","source"]
    combined = pd.concat([parts["train"][cols],train[cols],wiki.head(4000)[cols]],ignore_index=True)
    held = wiki.iloc[4000:][["Sentence","source"]]
    check = set(combined.Sentence.map(group_key))
    if check.intersection(dev.key) or check.intersection(held.Sentence.map(group_key)):
        raise ValueError("Group leakage")
    combined.to_csv(OUT/"train.csv",index=False)
    dev[cols].to_csv(OUT/"rb_dev.csv",index=False)
    held.to_csv(OUT/"wiki_survey.csv",index=False)
    stats = dict(train=len(combined), train_by_type=combined.groupby(["source","type"]).size()
                 .unstack(fill_value=0).to_dict(orient="index"), wiki_survey=len(held),
                 rb_dev=len(dev), rb_dev_types=dev.type.value_counts().to_dict(),
                 rb_shapes_train=train["shape"].nunique(), rb_shapes_dev=dev["shape"].nunique(),
                 overlap_groups=0, overlap_rb_shapes=0)
    print(stats)
    (ROOT/"reports/v2_split.json").write_text(json.dumps(stats,indent=2)+"\n","utf8")


if __name__ == "__main__":
    main()
