"""Index external HTTP test rows offline. Never send requests or export raw values."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
from urllib.parse import parse_qsl

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.field_context import tagged, json_fields
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_CHARS, MAX_FIELDS

http = runpy.run_path(str(ROOT / "scripts/78_http_v3.py"))
FILES = ["micro_test0.parquet", "micro_test1.parquet", "waf_bench.jsonl", "waf_v2_test.parquet"]


def prior_keys():
    split = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))
    keys = split["reserved"]()
    dev = split["read"]("processed/v2/rb_dev.csv")
    dev["key"] = dev.Sentence.map(group_key)
    runpy.run_path(str(ROOT / "scripts/85_expand_v5.py"))["reserve_evaluation"](
        keys, dev, split["read"], group_key)
    keys.update(split["read"]("processed/v6/train.csv").Sentence.map(group_key))
    survey = runpy.run_path(str(ROOT / "scripts/95_external_superviz.py"))["sample"]()
    keys.update(survey.full_query.map(group_key))
    return keys


def records(stats):
    for file in FILES[:2]:
        for i, row in enumerate(pd.read_parquet(RAW / file).itertuples(index=False)):
            c = stats["micro"]
            c["raw"] += 1
            if row.source == "ai-waf-dataset":
                c["previous_source"] += 1
                continue
            if (row.family, row.label) not in {("benign", 0), ("sqli", 1)}:
                c["other_label"] += 1
                continue
            try:
                values = http["fields"](base64.b64decode(row.raw_bytes_b64, validate=True).decode())
            except (ValueError, IndexError, RecursionError):
                c["parse_error"] += 1
                continue
            yield "micro", file, i, row.family, values
    with (RAW / FILES[2]).open(encoding="utf8") as stream:
        for i, line in enumerate(stream):
            c = stats["bench"]
            c["raw"] += 1
            row = json.loads(line)
            if (row["category"], row["label"]) not in {("benign", "benign"), ("sqli", "malicious")}:
                c["other_label"] += 1
                continue
            values = [tagged(k, v) for k, v in (row["query"] or {}).items()]
            if row["body"] and any(k.lower() == "content-type" and "application/json" in v.lower()
                                   for k, v in row["headers"].items()):
                try:
                    values.extend(json_fields(row["body"]))
                except (ValueError, RecursionError):
                    c["parse_error"] += 1
                    continue
            yield "bench", FILES[2], i, row["category"], values
    data = pd.read_parquet(RAW / FILES[3], columns=["url", "label"])
    for i, (url, label) in enumerate(data.itertuples(index=False, name=None)):
        c = stats["waf_v2"]
        c["raw"] += 1
        if not isinstance(url, str):
            c["missing_url"] += 1
            continue
        if label != "normal":
            c["other_label"] += 1
            continue
        try:
            values = [tagged(k, v) for k, v in parse_qsl(url.partition("?")[2], max_num_fields=MAX_FIELDS) if v]
        except ValueError:
            c["parse_error"] += 1
            continue
        yield "waf_v2", FILES[3], i, "benign", values


def select(rows, prior, stats):
    groups = {}
    for source, file, i, label, values in rows:
        c = stats[source]
        if not values or len(values) > MAX_FIELDS or any(
                not isinstance(v, str) or len(v) > MAX_CHARS for v in values):
            c["unusable"] += 1
            continue
        keys = tuple(sorted(group_key(v) for v in values))
        if not all(keys) or prior.intersection(keys):
            c["empty_or_prior"] += 1
            continue
        groups.setdefault(keys, []).append((source, file, i, label))
    for keys, group in groups.items():
        if len({r[3] for r in group}) != 1:
            for source, *_ in group:
                stats[source]["mixed"] += 1
            continue
        for source, *_ in group[1:]:
            stats[source]["duplicate"] += 1
        source, file, i, label = group[0]
        stats[source]["kept_" + label] += 1
        yield file, i, label, len(keys)


def main():
    stats = {k: Counter() for k in ("micro", "bench", "waf_v2")}
    prior = prior_keys()
    print("Prior keys", len(prior), flush=True)
    chosen = list(select(records(stats), prior, stats))
    out = ROOT / "data/processed/http_external"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(chosen, columns=["file", "index", "request_label", "fields"]).to_csv(
        out / "index.csv", index=False)
    for c in stats.values():
        if sum(c.values()) != 2*c["raw"]:
            raise ValueError("Unaccounted rows")
    report = dict(sources=stats, retained=len(chosen), prior_keys=len(prior),
                  sha256={f: hashlib.sha256((RAW / f).read_bytes()).hexdigest() for f in FILES})
    print(stats)
    (ROOT / "reports/http_external.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
