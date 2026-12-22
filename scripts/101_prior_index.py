"""Local fingerprints for previous data, including unverified candidates."""
import hashlib
from pathlib import Path
import runpy
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
previous = runpy.run_path(str(ROOT / "scripts/100_rb_inventory.py"))
inventory = previous["inventory"]
shape = previous["split"]["shape"]
from sqliguard.dataio import group_key

DB = ROOT / "data/interim/previous_100.db"


def digest(value):
    return hashlib.sha256(value.encode()).digest()


def main():
    keys = inventory["prior_keys"]()
    keys.update(inventory["sources"]().text.map(group_key))
    for file in ("v2_rb.csv", "v6_rb.csv", "rb_candidate.csv"):
        print(file, flush=True)
        for chunk in pd.read_csv(ROOT / "data/interim" / file, usecols=["SQL_Query"],
                                 keep_default_na=False, dtype=str, chunksize=50000):
            keys.update(chunk.SQL_Query.map(group_key))
    db = sqlite3.connect(DB)
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS prior(k BLOB PRIMARY KEY, template BLOB) WITHOUT ROWID")
        db.execute("DELETE FROM prior")
        db.executemany("INSERT INTO prior VALUES (?,?)", ((digest(k), digest(shape(k))) for k in keys))
        db.execute("CREATE INDEX IF NOT EXISTS templates ON prior(template)")
    db.close()
    print(len(keys))


if __name__ == "__main__":
    main()
