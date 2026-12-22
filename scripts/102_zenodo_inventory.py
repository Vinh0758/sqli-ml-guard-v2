"""Audit labelled corpora offline without extracting or running bundled programs."""
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path
import runpy
import shutil
import sqlite3
import subprocess

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
prior = runpy.run_path(str(ROOT / "scripts/101_prior_index.py"))
from sqliguard.dataio import group_key
from sqliguard.labeling import attack_type

ARCHIVES = {
    "sqlia_cleaned_dataset_package.rar": "445b511bfe2b750f9c59b7d7788f52ad",
    "XGuard.rar": "9f9f477ae75ecd32b62189110350aa0a",
}


def sources():
    exe = shutil.which("7z") or r"C:\Program Files\7-Zip\7z.exe"
    for name, expected in ARCHIVES.items():
        path = ROOT / "data/raw" / name
        if hashlib.md5(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Unexpected archive")
        for part in ("train", "val", "test", "external_test"):
            if name.startswith("sqlia"):
                if part == "external_test":
                    continue
                member = f"sqlia_cleaned_dataset_package\\sqlia_{part}.csv"
            else:
                member = f"XGuard\\xguard-bert\\data\\processed\\{part}.csv"
            raw = subprocess.check_output([exe, "x", "-so", str(path), member])
            frame = pd.read_csv(io.BytesIO(raw), keep_default_na=False).rename(columns={"sentence": "text"})
            yield frame[["text", "label"]].assign(archive=name, part=part, row=frame.index)


def screen(frame, db):
    d = frame.copy().reset_index(drop=True)
    if not d.label.isin([0, 1]).all():
        raise ValueError("Unknown labels")
    d["key"] = d.text.map(group_key)
    d["shape"] = d.key.map(prior["shape"])
    valid = d.text.str.len().between(1, 1000) & d.key.ne("")
    mixed = d.groupby("key").label.transform("nunique").gt(1)
    seen = {k for k in d.key.unique() if db.execute(
        "SELECT 1 FROM prior WHERE k=?", (prior["digest"](k),)).fetchone()}
    old_shapes = {k for k in d["shape"].unique() if db.execute(
        "SELECT 1 FROM prior WHERE template=?", (prior["digest"](k),)).fetchone()}
    # A test occurrence takes precedence over any training copy.
    eligible = d[valid & ~mixed & ~d.key.isin(seen)].copy()
    eligible["priority"] = eligible.part.map({"external_test": 0, "test": 1, "val": 2, "train": 3})
    if eligible.priority.isna().any():
        raise ValueError("Unexpected partition")
    unique = eligible.sort_values("priority", kind="stable").drop_duplicates("key")
    selected = unique[~unique["shape"].isin(old_shapes)].copy()
    selected["family_hint"] = [attack_type(s, y) for s, y in zip(selected.text, selected.label)]
    # Even discarded test/validation rows reserve their structures.
    reserved = set(d.loc[d.part.ne("train"), "shape"])
    ambiguous = set(d.loc[d.groupby("shape").label.transform("nunique").gt(1), "shape"])
    selected["train_candidate"] = (selected.part.eq("train") &
                                   ~selected["shape"].isin(reserved | ambiguous))
    candidates = selected.loc[selected.train_candidate]
    stats = dict(train_candidates=len(candidates), train_templates=candidates["shape"].nunique(),
                 train_hints=candidates.family_hint.value_counts().to_dict(),
                 train_positive=int(candidates.label.sum()), raw=len(d), invalid=int((~valid).sum()), mixed=int(mixed.sum()),
                 prior_rows=int(d.key.isin(seen).sum()), new_keys=len(unique), retained=len(selected),
                 templates=selected["shape"].nunique(), positive=int(selected.label.sum()),
                 hints=selected.family_hint.value_counts().to_dict(),
                 partitions=selected.groupby(["archive", "part", "label"]).size().reset_index(
                     name="n").to_dict("records"))
    return selected, stats


def main():
    data = pd.concat(sources(), ignore_index=True)
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        count = db.execute("SELECT COUNT(*) FROM prior").fetchone()[0]
        if count != 2715700:
            raise ValueError("Rebuild prior index with script 101")
        selected, report = screen(data, db)
    report.update(md5=ARCHIVES, prior_keys=count)
    selected[["archive", "part", "row", "label", "family_hint", "train_candidate"]].to_csv(
        ROOT / "data/interim/zenodo_candidates.csv", index=False)
    print(report)
    (ROOT / "reports/zenodo_inventory.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
