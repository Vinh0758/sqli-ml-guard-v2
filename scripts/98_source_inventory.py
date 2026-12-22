"""Index research candidates only. No SQL execution, no training or data export."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tarfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.dataio import group_key

FILES = {
    "multi_sqli.zip": "d0eeb8ffbc1020ae030afeacc6075307e3ce9f9e281478a2e42442c536527816",
    "sql_context.json": "280961458ccb74731104ae9af715797a0332327a33a210120a6884085a5c03f0",
    "massive.tar.gz": "7df623fd2d300a4d235d6ee5bd396c9a28258d3a0ccb29abdb054506eba153f8",
}


def prior_keys():
    http = runpy.run_path(str(ROOT / "scripts/96_http_sources.py"))
    keys = http["prior_keys"]()
    counts = {k: Counter() for k in ("micro", "bench", "waf_v2")}
    for *_, values in http["records"](counts):
        keys.update(group_key(s) for s in values if isinstance(s, str))
    keys.update(pd.read_csv(RAW / "web_attacks.csv", keep_default_na=False).Payload.map(group_key))
    return keys


def sources():
    for name, digest in FILES.items():
        with (RAW / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected file: {name}")
    multi = pd.read_csv(RAW / "multi_sqli.zip", keep_default_na=False)
    sql = pd.read_json(RAW / "sql_context.json")
    with tarfile.open(RAW / "massive.tar.gz") as tar:
        vi = pd.DataFrame([json.loads(line) for line in tar.extractfile("1.0/data/vi-VN.jsonl")])
    if not vi.locale.eq("vi-VN").all():
        raise ValueError("Unexpected locale")
    return pd.concat([
        pd.DataFrame(dict(source="multi", text=multi.Query, family=multi["Type Attack"], split="unspecified")),
        pd.DataFrame(dict(source="reference", text=sql.answer, family="reference_sql", split="unspecified")),
        pd.DataFrame(dict(source="vietnamese", text=vi.utt, family="utterance", split=vi.partition)),
    ]).rename_axis("row").reset_index()


def screen(data, prior, shape):
    frame = data.copy()
    frame["key"] = frame.text.map(group_key)
    frame["template"] = frame.key.map(shape)
    valid = frame.text.str.len().between(1, 1000) & frame.key.ne("")
    mixed = frame.groupby("key").family.transform("nunique").gt(1)
    seen = frame.key.isin(prior)
    frame["known_template"] = frame.template.isin(set(map(shape, prior)))
    use = valid & ~mixed & ~seen
    clean = frame[use].drop_duplicates("key").copy()
    stats = {}
    for source, rows in frame.groupby("source"):
        part = clean[clean.source.eq(source)]
        stats[source] = dict(raw=len(rows), invalid=int((~valid.loc[rows.index]).sum()),
            prior_rows=int(seen.loc[rows.index].sum()), conflict_rows=int(mixed.loc[rows.index].sum()),
            retained=len(part), by_family=part.family.value_counts().to_dict(),
            by_split=part.split.value_counts().to_dict(),
            outside_prior_templates=int((~part.known_template).sum()),
            distinct_templates=part.template.nunique())
    return clean, stats


def main():
    shape = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))["shape"]
    data = sources()
    prior = prior_keys()
    clean, stats = screen(data, prior, shape)
    if clean.key.duplicated().any() or prior.intersection(clean.key):
        raise ValueError("Duplicate keys")
    out = ROOT / "data/interim/source_inventory.csv"
    clean[["source", "row", "family", "split", "known_template"]].to_csv(out, index=False)
    report = dict(sha256=FILES, prior_keys=len(prior), raw=len(data), retained=len(clean), sources=stats)
    print(stats)
    (ROOT / "reports/source_inventory.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
