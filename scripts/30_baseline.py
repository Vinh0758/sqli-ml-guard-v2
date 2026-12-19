"""Đối chứng Kaggle trên validation nội bộ, không đọc frozen."""
from pathlib import Path
import json
import sys

import joblib
import pandas as pd
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sqliguard.baseline import baselines, evaluate
from sqliguard.dataio import group_key
from sqliguard.labeling import has_sql_structure
from sqliguard.split import split_kaggle


def read(path):
    return pd.read_csv(ROOT / path, keep_default_na=False, dtype={"Sentence": str})


def main():
    parts, summary = split_kaggle(read("data/interim/kaggle_clean.csv"))
    for name, part in parts.items():
        pd.testing.assert_frame_equal(part.reset_index(drop=True),
                                      read(f"data/processed/kaggle_{name}.csv"))
    train, val = parts["train"], parts["val"]
    keys = val.Sentence.map(group_key)
    report = {"dataset": "Kaggle validation", "split": summary,
              "sklearn": sklearn.__version__, "bootstrap_groups": 2000,
              "bootstrap_seed": 42, "char_ngram": [3, 5]}
    (ROOT / "models").mkdir(exist_ok=True)
    report["structure_check"] = evaluate(
        val.Label, val.Sentence.map(has_sql_structure).astype(int), keys)
    for name, model in baselines():
        model.fit(train.Sentence, train.Label)
        pred = model.predict(val.Sentence)
        report[name] = evaluate(val.Label, pred, keys)
        joblib.dump(model, ROOT / f"models/kaggle_{name}.joblib")
    output = json.dumps(report, indent=2)
    (ROOT / "reports/kaggle_baseline.json").write_text(output + "\n", encoding="utf8")
    print(output)


if __name__ == "__main__":
    main()
