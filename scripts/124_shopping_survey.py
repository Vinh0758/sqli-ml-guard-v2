"""Survey shopping search text only. No product or user data in outputs."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3

import pandas as pd
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
micro = runpy.run_path(str(ROOT / "scripts/123_micro_validation.py"))
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_CHARS

FILES = {
    "wands.csv": "63b61660560fecc33ec490804c7e2b81402ee3e7c31a9cbb5e03736639f68e95",
    "esci.parquet": "4a735b693b4a424a6fc67f5be6e4c811495c488bbf66d02a602d308b2744263a",
}


def clean(series, seen):
    unique = {}
    for value in series.dropna().unique():
        if isinstance(value, str) and len(value) <= MAX_CHARS:
            key = group_key(value)
            if key:
                unique.setdefault(key, value)
    return len(unique), {k: t for k, t in unique.items() if not seen(k)}


def datasets(screened=None):
    extra, used, _, previous, _ = micro["screening"]() if screened is None else screened
    extra.update(group_key(t) for fields, _ in previous for t in fields)
    prior = micro["prior"]
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        def seen(k):
            h = prior["digest"](k)
            return k in extra or h.hex() in used or db.execute(
                "SELECT 1 FROM prior WHERE k=?", (h,)).fetchone()

        for name, digest in FILES.items():
            path = ROOT / "data/raw" / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("Unexpected source file")
            if name.endswith(".csv"):
                df = pd.read_csv(path, sep="\t", keep_default_na=False)
                df["product_locale"] = "WANDS"
            else:
                df = pd.read_parquet(path, columns=["query", "product_locale"])
            for locale, part in df.groupby("product_locale", sort=True, observed=True):
                n, values = clean(part["query"], seen)
                extra.update(values)
                result = dict(file=name, raw=len(part), distinct=int(part["query"].nunique()),
                              normalized=n, kept=len(values))
                print(locale, result, flush=True)
                yield locale, values, result


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    report = {}
    for locale, values, result in datasets():
        micro["evaluate"]([([t], 0) for t in values.values()], result)
        report[locale] = result
        print(result.get("v13"), flush=True)
    (ROOT / "reports/shopping_survey.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
