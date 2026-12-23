"""Screen the pinned WAMM archive in memory. Never replay requests."""
from collections import Counter
from contextlib import closing
from functools import lru_cache
import hashlib
from pathlib import Path
import runpy
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
external = runpy.run_path(str(ROOT / "scripts/139_evaluate_v19.py"))
micro = external["micro"]
from sqliguard.dataio import group_key

SHA = "aa23dcba478562eb87f521ae19d43c4e8385b990286565ba169a53ae2a45c748"


def clean(records, seen):
    counts, groups = Counter(), {}
    for raw, label in records:
        counts["rows"] += 1
        if label not in ("Normal", "SQL Injection"):
            continue
        counts[label] += 1
        try:
            values = micro["dev"]["http"]["http"]["fields"](raw)
        except (ValueError, RecursionError, IndexError):
            values = []
        keys = tuple(sorted(map(group_key, values)))
        if not keys or not all(keys):
            counts["out_of_scope"] += 1
        elif any(seen(k) for k in keys):
            counts["overlap"] += 1
        else:
            y = int(label == "SQL Injection")
            if keys not in groups:
                groups[keys] = (values, y)
            else:
                counts["repeat"] += 1
                if groups[keys][1] != y:
                    groups[keys] = ([], -1)
    counts["mixed"] = sum(y < 0 for _, y in groups.values())
    rows = [(a, y) for a, y in groups.values() if y >= 0]
    counts.update("positive" if y else "negative" for _, y in rows)
    return rows, counts


def screened():
    source = ROOT / "data/raw/wamm_base.zip"
    if hashlib.sha256(source.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected archive")
    survey = external["survey"]
    ecml = survey["ecml"]
    old = ecml["screened"]()[0]
    previous = old + survey["new_rows"](old)[0]
    for _, rows, _ in external["external"]():
        previous.extend(rows)
    extra = set(ecml["index"]["INDEX"].read_text().splitlines())
    prior = micro["prior"]
    extra.update(prior["digest"](group_key(t)).hex() for a, _ in previous for t in a)
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        @lru_cache(maxsize=100000)
        def seen(k):
            digest = prior["digest"](k)
            return digest.hex() in extra or db.execute(
                "SELECT 1 FROM prior WHERE k=?", (digest,)).fetchone() is not None

        with pd.read_csv(source, keep_default_na=False, chunksize=20000) as chunks:
            return clean((pair for df in chunks for pair in
                          df[["Full_request", "class"]].itertuples(index=False, name=None)), seen)


if __name__ == "__main__":
    print(screened()[1])
