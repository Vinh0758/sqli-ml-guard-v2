"""Offline exploratory audit. Never replay requests or assign ground truth."""
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs
from zipfile import ZipFile

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.dataio import group_key, read_kaggle
from sqliguard.normalize import normalize

RAW = ROOT / "data/raw"


def matched_values(record):
    request = re.search(rb"^GET ([^ ]+) HTTP/", record, re.M)
    if not request or b"?" not in request[1]:
        return
    names = set()
    for line in record.splitlines():
        if line.startswith(b"Message:") and re.search(rb'\[id "942[0-9]{3}"\]', line):
            names.update(re.findall(rb"found within ARGS:([A-Za-z0-9_.-]+):", line))
    try:
        params = parse_qs(request[1].split(b"?", 1)[1].decode(), keep_blank_values=True,
                          errors="strict", max_num_fields=1000)
    except ValueError:
        return
    for name in sorted(names):
        values = params.get(name.decode(), [])
        if len(values) == 1:
            yield values[0]


def logs(path, stats):
    with ZipFile(path) as archive:
        for item in archive.infolist():
            if not item.filename.endswith(".anon.log"):
                continue
            for block in re.split(rb"(?m)^--[\da-fA-F]+-A--\r?\n", archive.read(item)):
                if not re.search(rb'(?m)^Message: .*?\[id "942\d{3}"\]', block):
                    continue
                stats["alerts_transactions"] += 1
                yield from matched_values(block)


def candidates(values, known):
    df = pd.DataFrame({"s": list(values)})
    stats = {"rows": len(df)}
    df = df[df.s.map(lambda s: isinstance(s, str) and 0 < len(s) <= 1000)].copy()
    df["norm"] = df.s.map(normalize)
    df = df[df.norm.ne("")].drop_duplicates("norm").copy()
    df["key"] = df.s.map(group_key)
    stats["distinct_in_scope"] = len(df)
    df = df[~df.key.isin(known)]
    stats.update(rows_outside_kaggle=len(df), groups=df.key.nunique())
    return df, stats


def profile(values, known, models):
    df, stats = candidates(values, known)
    if len(df):
        lr, svm = [m.predict(df.s) == 1 for m in models]
        stats.update(both_flag=int((lr & svm).sum()), lr_only=int((lr & ~svm).sum()),
                     svm_only=int((~lr & svm).sum()), neither=int((~lr & ~svm).sum()))
    return stats, set(df.key)


def main():
    archive = RAW / "zenodo_17178461.zip"
    reviews = RAW / "lazada_babies_toys.json"
    if hashlib.md5(archive.read_bytes()).hexdigest() != "95b7a8237abc163d8ca31e49f7318efd":
        raise ValueError("Unexpected archive")
    known = set(read_kaggle(RAW / "sqli.csv").Sentence.map(group_key))
    models = [joblib.load(ROOT / f"models/kaggle_{key}.joblib") for key in ("lr", "svm")]
    report = {"usage": "exploratory only, no ground truth", "alerts_transactions": 0,
              "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in (archive, reviews)}}
    report["zenodo_get"], a = profile(logs(archive, report), known, models)
    products = json.loads(reviews.read_text("utf8"))
    comments = (r["comment"] for p in products for r in p["reviews"])
    report["lazada"], b = profile(comments, known, models)
    report["shared_groups"] = len(a & b)
    result = json.dumps(report, indent=2)
    (ROOT / "reports/external_audit.json").write_text(result + "\n", encoding="utf8")
    print(result)


if __name__ == "__main__":
    main()
