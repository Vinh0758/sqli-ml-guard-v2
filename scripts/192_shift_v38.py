"""Separate out-of-domain survey on labeled query strings, never executed."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import runpy
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
speed = runpy.run_path(str(ROOT / "scripts/191_benchmark_v38.py"))
http = runpy.run_path(str(ROOT / "scripts/185_http_v36.py"))
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_CHARS

RAW = ROOT / "data/raw"
HASHES = dict(boolean="2d59293d0c4aff3b45b4be17f8233282c28eefcdf4e0236e29ffed354136a792",
              error="4839ba29cece4d94228b03de8880b70d59dacd5172a097480e715c70e8ec42c8",
              union="fd2a52de9af9f393bbf7545eb0849b6e48d712fcae3d362529d2696610a38784")


def queries(name):
    path = ROOT / "Tai_lieu/Excel" / f"v38_{name}.xlsx"
    if not path.exists():
        path = RAW / f"v38_{name}.xlsx"
    if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[name]:
        raise ValueError("Workbook changed")
    with ZipFile(path) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            strings = ["".join(i.itertext()) for i in ElementTree.fromstring(z.read("xl/sharedStrings.xml"))]
        sheet = ElementTree.fromstring(z.read("xl/worksheets/sheet1.xml"))
    values = []
    for cell in sheet.iterfind(".//{*}c"):
        if not re.fullmatch(r"B\d+", cell.get("r", "")):
            continue
        value = "".join(cell.itertext())
        if value:
            values.append(strings[int(value)] if cell.get("t") == "s" else value)
    if len(values) != 151 or values[0] != "Queries":
        raise ValueError("Unexpected query column")
    return values[1:]


def screen(seen):
    urls = pd.read_csv(RAW / "ojs36.csv", usecols=["uri"]).uri.dropna()
    used = {group_key(t) for u in urls for t in http["old"]["url"]["values"](u)}
    groups = defaultdict(dict)
    counts = Counter()
    for name in HASHES:
        for text in queries(name):
            counts["raw"] += 1
            counts["statement_prefix"] += int(bool(re.match(r"(?i)^\s*(select|insert|update|delete)\b", text)))
            key = group_key(text)
            if not key or len(text) > MAX_CHARS:
                counts["outside"] += 1
            elif key in used or seen(key):
                counts["prior"] += 1
            else:
                if groups[key]:
                    counts["repeat"] += 1
                groups[key].setdefault(name, text)
    rows = []
    for members in groups.values():
        if len(members) > 1:
            counts["mixed_groups"] += 1
        else:
            rows.append(next(iter(members.items())))
    yield "shift", rows, counts


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    for name, rows, counts in http["prev"]["surveys"](after=screen):
        if name != "shift":
            continue
        out = dict(filters=counts, kept=len(rows), by_family={})
        if rows:
            texts = [t for _, t in rows]
            margin = speed["old"]["bench"]["load"]()
            _, svm = http["old"]["cache"]["models"]()
            x = np.column_stack([margin(i, texts) for i in range(5)] + [svm.decision_function(texts)])
            models = speed["load"]()
            for family in HASHES:
                mask = np.array([k == family for k, _ in rows])
                if mask.any():
                    out["by_family"][family] = speed["check"](x[mask], models)
        print(out)
        (ROOT / "reports/v38_shift.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
