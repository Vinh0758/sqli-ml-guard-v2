"""V7: incorporate labelled training candidates; keep all survey-only sources out."""
import hashlib
import json
from pathlib import Path
import runpy

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
trainer = runpy.run_path(str(ROOT / "scripts/86_train_v5.py"))
zen = runpy.run_path(str(ROOT / "scripts/102_zenodo_inventory.py"))
from sqliguard.dataio import group_key

sha = trainer["base"]["sha"]
shape = zen["prior"]["shape"]
CACHE = ROOT / "data/interim"


def read_index(name, expected):
    raw = (CACHE / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Candidate index changed: " + name)
    return pd.read_csv(CACHE / name)


def combine(old, rb, sql, holdout):
    reserved = set(holdout.map(group_key).map(shape))
    additions = pd.concat([rb, sql], ignore_index=True)
    keys = additions.Sentence.map(group_key)
    if keys.duplicated().any() or set(keys).intersection(old.Sentence.map(group_key)):
        raise ValueError("Duplicate additions")
    mask = ~keys.map(shape).isin(reserved)
    return pd.concat([old, additions.loc[mask, old.columns]], ignore_index=True), int((~mask).sum())


def assemble():
    path = ROOT / "data/processed/v6/train.csv"
    if sha(path) != json.loads((ROOT / "reports/v6_split.json").read_text())["train_sha256"]:
        raise ValueError("V6 changed")
    old = pd.read_csv(path, keep_default_na=False)
    idx = read_index("rb_candidate_index.csv", "d3f204716064c5d8ee3b3e40964f7b880c1d168a964ac5df5279fbcd88400668")
    if sha(CACHE / "rb_candidate.csv") != zen["prior"]["previous"]["EXPECTED"]:
        raise ValueError("RbSQLi changed")
    rb = idx[["Label", "type"]].assign(source="rbsqli")
    rb["Sentence"] = pd.read_csv(CACHE / "rb_candidate.csv", usecols=["SQL_Query"],
                                 keep_default_na=False, dtype=str).SQL_Query.iloc[idx.row].to_numpy()
    index = read_index("zenodo_candidates.csv", "a59fb87f27be53fbb6a17339b4ea696c25c3886097e0a146f4776952d735c7c7")
    source = pd.concat(zen["sources"](), ignore_index=True)
    chosen = index[index.train_candidate]
    if not chosen.part.eq("train").all():
        raise ValueError("Holdout rows selected")
    sql = chosen.merge(source, on=["archive", "part", "row", "label"], validate="one_to_one")
    if len(sql) != len(chosen):
        raise ValueError("Unmatched rows")
    sql = sql.rename(columns={"text":"Sentence", "label":"Label", "family_hint":"type"}).assign(source="sqlia")
    frame, dropped = combine(old, rb, sql, source.loc[source.part.ne("train"), "text"])
    out = ROOT / "data/processed/v7/train.csv"
    out.parent.mkdir(exist_ok=True)
    frame.to_csv(out, index=False)
    added = frame.iloc[len(old):]
    report = dict(train=len(frame), original=len(old), train_sha256=sha(out), dropped=dropped,
                  added=added.source.value_counts().to_dict(), families=added.type.value_counts().to_dict())
    (ROOT / "reports/v7_split.json").write_text(json.dumps(report, indent=2)+"\n")
    print(report, flush=True)
    return frame, report


def main():
    torch.set_num_threads(2)
    frame, split = assemble()
    out = ROOT / "models/v7"
    out.mkdir(exist_ok=True)
    parents = json.loads((ROOT / "reports/v6_training.json").read_text())["runs"]
    report = dict(epochs=1, lr=.0001, replacement=False, train_sha256=split["train_sha256"], runs={})
    for seed in (42, 43, 44):
        name = f"expanded_{seed}"
        parent = ROOT / f"models/v6/{name}.pt"
        if sha(parent) != parents[name]["sha256"]:
            raise ValueError("Parent changed")
        result = trainer["train"](frame, parent, len(frame), seed, "expanded", output=out,
                                  full_pass=True, epochs=1, lr=report["lr"])
        report["runs"][name] = dict(result, parent_sha256=sha(parent))
        (ROOT / "reports/v7_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
