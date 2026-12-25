"""Aggregate-only holdout integrity checks and blinded family review preparation."""
import hashlib
import json
from pathlib import Path
import random
import runpy

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
split = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))
from sqliguard.dataio import group_key
from sqliguard.routing import dev_mask
from sqliguard.labeling import TYPES

DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
LOCAL = ROOT / "data/interim"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_locked(name, manifest):
    ref = json.loads((REPORTS / manifest).read_text())
    raw = (ROOT / "data/frozen" / name).read_bytes()
    if sha(raw) != ref["sha256"]:
        raise ValueError("Frozen checksum mismatch")
    return raw.decode("utf8"), ref


def review(pool, n=240):
    rng = random.Random(42)
    rng.shuffle(pool)
    used, chosen = set(), []
    while len(chosen) < n:
        before = len(chosen)
        for label in TYPES[1:]:
            for key, text, family in pool:
                if family == label and key not in used:
                    used.add(key)
                    chosen.append(text)
                    break
            if len(chosen) == n:
                break
        if before == len(chosen):
            raise ValueError("Not enough independent groups")
    rng.shuffle(chosen)
    return [dict(id=f"G{i:03}", text=t, family="", note="") for i, t in enumerate(chosen, 1)]


def prepare(path, records):
    if not path.exists():
        with path.open("x", encoding="utf8") as stream:
            for row in records:
                stream.write(json.dumps(row, ensure_ascii=False)+"\n")
    actual = [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines()]
    if [(r["id"], r["text"]) for r in actual] != [(r["id"], r["text"]) for r in records]:
        raise ValueError("Review rows changed. Existing file preserved.")
    if any(r["family"] not in TYPES+["", "unsure"] for r in actual):
        raise ValueError("Unknown review code")
    return sum(r["family"] in TYPES[1:] for r in actual)


def main():
    raw, f4 = read_locked("f4_vi_v1.jsonl", "f4_vi_manifest.json")
    keys = [group_key(json.loads(s)["text"]) for s in raw.splitlines()]
    if len(keys) != f4["rows"] or len(set(keys)) != len(keys):
        raise ValueError("Invalid F4 inventory")
    index, meta = read_locked("http_normal_v1.json", "http_normal_manifest.json")
    idx = json.loads(index)
    if (len(set(map(tuple, idx["rows"]))) != meta["retained"] or len(idx["rows"]) != meta["retained"]
            or len(idx["files"]) != meta["files"] or idx["etag"] != meta["etag"]):
        raise ValueError("Invalid index")
    train = DATA / "v7/train.csv"
    if sha(train.read_bytes()) != json.loads((REPORTS / "v8_training.json").read_text())["train_sha256"]:
        raise ValueError("Training data changed")
    frame = pd.read_csv(train, keep_default_na=False)
    known = set(frame.Sentence.map(group_key))
    table = pd.crosstab(frame.type, frame.source).reindex(TYPES, fill_value=0)
    table["total"] = table.sum(axis=1)
    table.to_csv(REPORTS / "v41_coverage.csv", lineterminator="\n")
    pool = []
    held = set(keys)
    excluded = set(known) | held
    for name, path in [("kaggle", DATA/"kaggle_val.csv"), ("rb", DATA/"v2/rb_dev.csv")]:
        d = pd.read_csv(path, keep_default_na=False)
        for r in d.loc[d.Label == 1].itertuples():
            key = group_key(r.Sentence)
            g = split["shape"](key) if name == "rb" else key
            if not key or key in excluded or dev_mask([sha(g.encode())])[0]:
                continue
            pool.append((key, r.Sentence, r.type))
    records = review(pool)
    verified = prepare(LOCAL / "v41_family_review.jsonl", records)
    out = dict(f4_rows=len(keys), f4_sha256=f4["sha256"], f4_vs_base=len(held & known),
               f4_review_required=f4["review_sample"], http_index_sha256=meta["sha256"],
               http_references=meta["retained"], gold_candidates=len(records),
               family_entries=verified, gold_vs_base=len({group_key(r["text"]) for r in records} & known),
               frozen_scored=False, status="incomplete")
    (REPORTS / "v41_readiness.json").write_text(json.dumps(out, indent=2)+"\n")
    print(out)


if __name__ == "__main__":
    main()
