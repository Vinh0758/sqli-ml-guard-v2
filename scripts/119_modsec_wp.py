"""Offline GET query survey only. Never export or replay transaction data."""
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import runpy
import sqlite3
from urllib.parse import parse_qsl
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
dev = runpy.run_path(str(ROOT / "scripts/113_http_v10.py"))
prior, v8 = dev["prior"], dev["v8"]
from sqliguard.field_context import tagged
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_FIELDS


def rows(path):
    if hashlib.md5(path.read_bytes()).hexdigest() != "6d02547829e0b460ef6473d5603a84db":
        raise ValueError("Unexpected ModSec-WP release")
    with ZipFile(path) as z:
        sheet = z.read("xl/worksheets/sheet1.xml")
    # Only read method, URL and label in this pinned inline-string workbook.
    cells = re.compile(rb'<c r="([GHZ])\d+" t="inlineStr"><is>(.*?)</is></c>', re.S)
    for row in re.finditer(rb"<row .*?</row>", sheet, re.S):
        values = {k: ElementTree.fromstring(t).text or "" for k, t in cells.findall(row.group())}
        if values.get(b"Z") != "label":
            yield (values.get(b"G"), values.get(b"H", ""), values.get(b"Z"))


def collect(records):
    counts, groups = Counter(), {}
    for method, url, label in records:
        counts["rows"] += 1
        if label not in ("sqli", "normal"):
            continue
        counts[label] += 1
        if method != "GET":
            continue
        try:
            pairs = parse_qsl(url.partition("?")[2], max_num_fields=MAX_FIELDS, errors="strict")
        except ValueError:
            continue
        fields = [tagged(k, v) for k, v in pairs if group_key(v)]
        if not fields:
            continue
        counts[label+"_query"] += 1
        key = tuple(sorted(map(group_key, fields)))
        if key not in groups:
            groups[key] = (fields, label)
        elif groups[key][1] != label:
            groups[key] = ([], "mixed")
    return counts, groups


def screened():
    workbook = ROOT / "Tai_lieu/Excel/modsec_wp.xlsx"
    if not workbook.exists():
        workbook = ROOT / "data/raw/modsec_wp.xlsx"
    counts, groups = collect(rows(workbook))
    print(counts, len(groups), flush=True)
    if (counts["rows"], counts["sqli"], counts["normal"]) != (108883, 69631, 12597):
        raise ValueError("Incomplete sheet")
    extra = dev["exclude"]()
    with np.load(ROOT / "data/processed/v10/dev.npz") as f:
        keys = set(f["keys"])
    keep = []
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("SELECT COUNT(*) FROM prior").fetchone()[0] != 2715700:
            raise ValueError("Unexpected inventory")
        for key, (fields, label) in groups.items():
            if label == "mixed":
                counts["mixed"] += 1
                continue
            if any(k in extra or prior["digest"](k).hex() in keys or db.execute(
                    "SELECT 1 FROM prior WHERE k=?", (prior["digest"](k),)).fetchone() for k in key):
                counts["overlap"] += 1
                continue
            counts[label+"_kept"] += 1
            keep.append((fields, int(label == "sqli")))
    print(counts, flush=True)
    return counts, len(groups), keep


def main():
    torch.set_num_threads(2)
    counts, size, keep = screened()
    report = dict(source="https://zenodo.org/records/21872151", license="CC BY 4.0",
                  counts=counts, groups=size)
    if keep:
        evaluation = runpy.run_path(str(ROOT / "scripts/118_evaluate_v11.py"))
        bundle = v8["models"]()
        cnn, lr = v8["score"]([t for a, _ in keep for t in a], bundle)
        starts = np.cumsum([0]+[len(a) for a, _ in keep[:-1]])
        templates = [json.dumps(sorted(prior["shape"](group_key(t)) for t in a)) for a, _ in keep]
        report["survey"] = evaluation["compare"](cnn, lr, starts, np.array([y for _, y in keep]),
            np.unique(templates, return_inverse=True)[1], np.array(bundle[-1]))
    (ROOT / "reports/v11_modsec.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
