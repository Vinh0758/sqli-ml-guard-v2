"""Stream and sample research corpora for V2. No network calls."""
import gzip
import hashlib
from pathlib import Path
import json
import zipfile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "data/interim"
SHA = "d3df3abe1c33c5dd02b06843c22b1d58a5ba982ebfa457671a67ad7aa691660e"


def main():
    rng = np.random.default_rng(42)
    wiki = RAW / "viwiki_titles.gz"
    with gzip.open(wiki, "rt", encoding="utf8") as stream:
        if next(stream).strip() != "page_title":
            raise ValueError("Unknown Wikimedia schema")
        titles = [s.strip().replace("_", " ") for s in stream]
    sample = rng.choice(len(titles), size=200000, replace=False)
    pd.DataFrame({"Sentence": [titles[i] for i in sample]}).to_csv(
        OUT / "v2_titles.csv", index=False)
    stats = dict(wiki_rows=len(titles), wiki_sample=len(sample),
                 wiki_sha256=hashlib.sha256(wiki.read_bytes()).hexdigest(), rb_sha256=SHA)
    del titles
    with zipfile.ZipFile(RAW / "rbsqli_v3.zip") as archive:
        member = next(n for n in archive.namelist() if n.endswith("sqli_dataset.csv"))
        with archive.open(member) as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
                raise ValueError("Unexpected RbSQLi checksum")
        rng = np.random.default_rng(42)
        total, blocks = 0, []
        with archive.open(member) as f:
            for frame in pd.read_csv(f, chunksize=100000, keep_default_na=False, dtype=str):
                total += len(frame)
                blocks.append(frame[rng.random(len(frame)) < .03].copy())
    rb = pd.concat(blocks, ignore_index=True)
    stats.update(rb_rows=total, rb_sample=len(rb))
    print(stats, rb.groupby(["Injection_Type","Vulnerability_Status"]).size())
    rb.to_csv(OUT / "v2_rb.csv", index=False)
    (ROOT / "reports/v2_sampling.json").write_text(json.dumps(stats, indent=2)+"\n", "utf8")


if __name__ == "__main__":
    main()
