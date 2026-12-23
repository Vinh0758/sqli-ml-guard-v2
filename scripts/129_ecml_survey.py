"""Read pinned XML as data only. Evaluate query values at request level."""
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
from urllib.parse import parse_qsl
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
index = runpy.run_path(str(ROOT / "scripts/128_ecml_index.py"))
micro = index["micro"]
prior = micro["prior"]
from sqliguard.field_context import tagged
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_CHARS, MAX_FIELDS

BLOB = "2cd9422fd0b953833056eafc0da94a5bb00790fd"


def records(stream):
    for _, node in ET.iterparse(stream):
        if node.tag.rsplit("}", 1)[-1] != "sample":
            continue
        labels = {(e.text or "").strip() for e in node.findall("./{*}class/{*}type")}
        query = node.findtext("./{*}request/{*}query") or ""
        yield labels, query
        node.clear()


def collect(samples, seen):
    groups, counts = {}, Counter()
    for labels, query in samples:
        counts["raw"] += 1
        if labels not in ({"SqlInjection"}, {"Valid"}):
            counts["other_or_mixed"] += 1
            continue
        y = int("SqlInjection" in labels)
        counts["sqli" if y else "valid"] += 1
        try:
            values = [tagged(k, v) for k, v in parse_qsl(query.lstrip("?"), errors="strict",
                                              max_num_fields=MAX_FIELDS) if v]
        except ValueError:
            values = []
        keys = tuple(sorted(map(group_key, values)))
        if not keys or not all(keys) or any(len(v) > MAX_CHARS for v in values):
            counts["out_of_scope"] += 1
        elif any(seen(k) for k in keys):
            counts["overlap"] += 1
        elif keys not in groups:
            groups[keys] = (values, y)
        else:
            counts["repeat"] += 1
            if groups[keys][1] != y:
                groups[keys] = ([], -1)
    counts["conflicts"] = sum(y < 0 for _, y in groups.values())
    rows = [(v, y) for v, y in groups.values() if y >= 0]
    counts.update("kept_sqli" if y else "kept_valid" for _, y in rows)
    return rows, counts


def screened():
    path = ROOT / "data/raw/ecml_blob.zip"
    data = path.read_bytes()
    if hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest() != BLOB:
        raise ValueError("Different archive")
    extra = set(index["INDEX"].read_text(encoding="ascii").splitlines())
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("SELECT COUNT(*) FROM prior").fetchone()[0] != 2715700 or not extra:
            raise ValueError("Missing inventory")

        def seen(k):
            h = prior["digest"](k)
            return h.hex() in extra or db.execute("SELECT 1 FROM prior WHERE k=?", (h,)).fetchone()

        with ZipFile(path) as z, z.open("learning_dataset.xml") as stream:
            rows, counts = collect(records(stream), seen)
    print(counts, flush=True)
    if not counts["sqli"] or not counts["valid"]:
        raise ValueError("Unexpected class names")
    report = dict(counts=counts, sha256=hashlib.sha256(data).hexdigest(), extra_keys=len(extra))
    return rows, report


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    rows, report = screened()
    micro["evaluate"](rows, report)
    (ROOT / "reports/ecml_survey.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
