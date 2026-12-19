"""Ibrahim & Alyasiri (2026), CC BY 4.0, https://doi.org/10.17632/sx84kj3xfz.1
Source ZIP https://data.mendeley.com/public-api/zip/sx84kj3xfz/download/1
Candidates only. Preserve source labels and exclude all Kaggle raw groups.
"""
from pathlib import Path
import sys
import hashlib
import zipfile
import io
import json
import pandas as pd

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from sqliguard.dataio import read_kaggle, group_key
from sqliguard.normalize import normalize


def main():
    raw = root / "data/raw"
    with zipfile.ZipFile(raw / "mendeley_v1.zip") as z:
        content = z.read("Normal &Malicious SQLi/Normal &Malicious SQLi.csv")
    if hashlib.sha256(content).hexdigest() != "0cbe84d443ae3c9b0cbf364c796ab255a72b7ca7137688e79c9a751be092bb95":
        raise ValueError("Unexpected CSV hash")
    d = pd.read_csv(io.BytesIO(content), usecols=["Query", "Type Attack"],
                    keep_default_na=False, dtype=str)
    d.columns = ["Sentence", "source_label"]
    d["source"] = "10.17632/sx84kj3xfz.1"
    d["norm"] = d.Sentence.map(normalize)
    d["key"] = d.Sentence.map(group_key)
    existing = set(read_kaggle(raw / "sqli.csv").Sentence.map(group_key))
    mixed = d.groupby("key").source_label.transform("nunique").gt(1)
    overlap = d.key.isin(existing)
    subset = d[~mixed & ~overlap & d.norm.ne("")].drop_duplicates("norm")
    from sqliguard.labeling import has_sql_structure, MAX_LEN
    profile = {}
    for label, block in subset.groupby("source_label"):
        profile[label] = {
            "starts_select": int(block.Sentence.str.match(r"(?i)^select\b").sum()),
            "over_limit": int(block.Sentence.str.len().gt(MAX_LEN).sum()),
            "sql_structure": int(block.Sentence.map(has_sql_structure).sum()),
            "median_chars": float(block.Sentence.str.len().median()),
        }
    stats = dict(raw=len(d), overlapping_rows=int(overlap.sum()),
                 mixed_rows=int(mixed.sum()), candidates=len(subset),
                 groups=subset.key.nunique(), labels=subset.source_label.value_counts().to_dict(),
                 profile=profile)
    subset.iloc[:, :3].to_csv(root / "data/interim/mendeley_candidates.csv", index=False)
    report = json.dumps(stats, indent=2)
    (root / "reports/mendeley_audit.json").write_text(report, encoding="utf8")
    print(report)


if __name__ == "__main__":
    main()
