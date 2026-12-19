"""Kiểm tra đầu ra bước 10 và tạo danh sách rà tay dạng JSON Lines."""
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sqliguard.audit import audit_kaggle
from sqliguard.dataio import read_kaggle


def main():
    interim = ROOT / "data/interim"
    frames = [
        pd.read_csv(interim / f"kaggle_{name}.csv", keep_default_na=False,
                    dtype={"Sentence": str})
        for name in ("clean", "dropped", "quarantine")
    ]
    summary, review = audit_kaggle(read_kaggle(ROOT / "data/raw/sqli.csv"), *frames)
    review.to_json(interim / "kaggle_review.jsonl", orient="records",
                   lines=True, force_ascii=False)
    report = json.dumps(summary, indent=2)
    (ROOT / "reports/audit_groups.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
