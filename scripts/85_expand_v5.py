"""Expand only the training side of the original template partition."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import runpy
from zipfile import ZipFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed/v5"


def reserve_evaluation(reserved, dev, read, key):
    reserved.update(dev.key)
    reserved.update(read("processed/v2/wiki_survey.csv").Sentence.map(key))
    fixtures = runpy.run_path(str(ROOT / "scripts/78_http_v3.py"))["fixtures"]
    reserved.update(key(s) for values, _ in fixtures()[2] for s in values)
    forms = runpy.run_path(str(ROOT / "scripts/79_forms_v3.py"))["flagged_form"]
    with ZipFile(ROOT / "data/raw/zenodo_17178461.zip") as archive:
        for item in archive.infolist():
            for record in re.split(rb"(?m)^--[\da-fA-F]+-A--\r?\n", archive.read(item)):
                if b'\nPOST ' in record and b'[id "942' in record:
                    reserved.update(map(key, forms(record)))


def fresh_titles(blocked, key, count):
    wiki = ROOT / "data/raw/viwiki_titles.gz"
    expected = json.loads((ROOT / "reports/v2_sampling.json").read_text())
    if hashlib.sha256(wiki.read_bytes()).hexdigest() != expected["wiki_sha256"]:
        raise ValueError("ViWiki changed")
    with gzip.open(wiki, "rt", encoding="utf8") as stream:
        next(stream)
        titles = pd.Series([s.strip().replace("_", " ") for s in stream])
    fresh = []
    for title in titles.sample(frac=1, random_state=42):
        k = key(title)
        if k and k not in blocked and 3 <= len(title) <= 150:
            fresh.append(title)
            blocked.add(k)
        if len(fresh) == count:
            break
    return pd.DataFrame(dict(Sentence=fresh, source="viwiki", Label=0, type="benign"))


def main():
    split = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))
    read, key = split["read"], split["group_key"]
    old = read("processed/v2/train.csv")
    reserved = split["reserved"]()
    pool, dev, rb_keys = split["rb_split"](read("interim/v2_rb.csv"), reserved, limit=None)
    cols = old.columns.tolist()
    pd.testing.assert_frame_equal(dev[cols].reset_index(drop=True), read("processed/v2/rb_dev.csv"))
    reserve_evaluation(reserved, dev, read, key)
    known = set(old.Sentence.map(key))
    extra = pool[~pool.key.isin(known | reserved)].copy()
    extra = extra.groupby("shape").head(12)
    extra = extra.groupby("Label").head(20000)
    print("RbSQLi additions", extra.type.value_counts().to_dict(), flush=True)
    blocked = reserved | known | rb_keys | set(read("interim/v2_titles.csv").Sentence.map(key))
    vi = fresh_titles(blocked, key, 6000)
    train = pd.concat([old, extra[cols], vi], ignore_index=True)
    new = train.iloc[len(old):].Sentence.map(key)
    if new.duplicated().any() or set(new) & (known | reserved):
        raise ValueError("Training overlap")
    OUT.mkdir(exist_ok=True)
    path = OUT / "train.csv"
    train.to_csv(path, index=False)
    stats = dict(original=len(old), train=len(train), new_viwiki=len(vi),
                 new_rb=extra.type.value_counts().to_dict(), added_overlap=0,
                 new_rb_shapes=len(set(extra["shape"]) - set(old.Sentence.map(key).map(split["shape"]))),
                 train_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(stats)
    (ROOT / "reports/v5_split.json").write_text(json.dumps(stats, indent=2)+"\n")


if __name__ == "__main__":
    main()
