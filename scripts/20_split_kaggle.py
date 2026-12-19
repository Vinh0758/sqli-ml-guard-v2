"""Xem trước mặc định. Dùng --write sau khi đã rà tay."""
import argparse
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sqliguard.split import split_kaggle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    df = pd.read_csv(ROOT / "data/interim/kaggle_clean.csv", keep_default_na=False,
                     dtype={"Sentence": str})
    parts, summary = split_kaggle(df)
    report = json.dumps(summary, indent=2)
    print(report)
    if args.write:
        out = ROOT / "data/processed"
        out.mkdir(parents=True, exist_ok=True)
        for name, part in parts.items():
            part.to_csv(out / f"kaggle_{name}.csv", index=False)
        (out / "kaggle_split.json").write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
