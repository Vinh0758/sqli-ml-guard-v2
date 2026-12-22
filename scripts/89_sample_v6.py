"""Draw an adjacent, non-overlapping random interval after the original 3%."""
import hashlib
import runpy
from zipfile import ZipFile

import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def draw_sample(output, low, high):
    ref = runpy.run_path(str(ROOT / "scripts/71_sample_v2.py"))
    rng = np.random.default_rng(42)
    if not 0 <= low < high <= 1:
        raise ValueError("Invalid interval")
    with ZipFile(ref["RAW"] / "rbsqli_v3.zip") as archive:
        member = next(n for n in archive.namelist() if n.endswith("sqli_dataset.csv"))
        with archive.open(member) as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != ref["SHA"]:
                raise ValueError("Source changed")
        total = 0
        with archive.open(member) as stream, output.open("w", encoding="utf8", newline="") as out:
            for i, frame in enumerate(pd.read_csv(stream, chunksize=100000, keep_default_na=False, dtype=str)):
                draw = rng.random(len(frame))
                block = frame.loc[(draw >= low) & (draw < high),
                                  ["SQL_Query", "Vulnerability_Status", "Injection_Type"]]
                block.to_csv(out, header=i == 0, index=False)
                total += len(block)
                if i % 20 == 0:
                    print(i, total, flush=True)
    print(total, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    draw_sample(ROOT / "data/interim/v6_rb.csv", .03, .13)
