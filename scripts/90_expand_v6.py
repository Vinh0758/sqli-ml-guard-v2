"""Append training-only RbSQLi groups and unseen Vietnamese titles."""
import hashlib
import json
from pathlib import Path
import runpy

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "5f593698970772a4a9a353feb682870d20b21284e6a8327e50bcd76677fed1de"


def select_extra(pool, blocked, limit=60000):
    usable = pool.loc[~pool.key.isin(blocked)]
    diverse = usable.groupby("shape").head(12)
    n = min(limit, int((diverse.Label == 0).sum()), int((diverse.Label == 1).sum()))
    if not n:
        raise ValueError("Both classes required")
    return diverse.groupby("Label").head(n)


def main():
    split = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))
    v5 = runpy.run_path(str(ROOT / "scripts/85_expand_v5.py"))
    read, key, shape = split["read"], split["group_key"], split["shape"]
    sample = ROOT / "data/interim/v6_rb.csv"
    if hashlib.sha256(sample.read_bytes()).hexdigest() != SAMPLE:
        raise ValueError("Wrong RbSQLi sample")
    previous = ROOT / "data/processed/v5/train.csv"
    if hashlib.sha256(previous.read_bytes()).hexdigest() != json.loads(
            (ROOT / "reports/v5_split.json").read_text())["train_sha256"]:
        raise ValueError("V5 split changed")
    old = read("processed/v5/train.csv")
    reserved = split["reserved"]()
    pool, unused, rb_keys = split["rb_split"](read("interim/v6_rb.csv"), reserved, limit=None)
    print("Training candidates", len(pool), flush=True)
    del unused
    dev = read("processed/v2/rb_dev.csv")
    dev["key"] = dev.Sentence.map(key)
    v5["reserve_evaluation"](reserved, dev, read, key)
    prior = set(old.Sentence.map(key))
    prior.update(read("interim/v2_rb.csv").SQL_Query.map(key))
    prior.update(read("interim/v2_titles.csv").Sentence.map(key))
    blocked = reserved | prior
    extra = select_extra(pool, blocked)
    if set(extra["shape"]).intersection(dev.key.map(shape)):
        raise ValueError("Template overlap")
    print(extra.type.value_counts().to_dict(), flush=True)
    vi = v5["fresh_titles"](blocked | rb_keys, key, 15000)
    added = pd.concat([extra[old.columns], vi], ignore_index=True)
    keys = added.Sentence.map(key)
    if keys.duplicated().any() or blocked.intersection(keys):
        raise ValueError("Group leakage")
    train = pd.concat([old, added], ignore_index=True)
    path = ROOT / "data/processed/v6/train.csv"
    path.parent.mkdir(exist_ok=True)
    train.to_csv(path, index=False)
    report = dict(original=len(old), train=len(train), sample_sha256=SAMPLE,
                  rb_train_candidates=len(pool), added_rb=extra.type.value_counts().to_dict(),
                  added_viwiki=len(vi), added_key_overlap=0, rb_dev_shape_overlap=0,
                  new_shapes=len(set(extra["shape"]) - set(old.Sentence.map(key).map(shape))),
                  families=train.type.value_counts().to_dict(),
                  train_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(report)
    (ROOT / "reports/v6_split.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
