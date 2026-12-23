"""Learn a complementary character classifier on the original training split."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/126_train_v14.py"))
v = base["v"]
OUT = ROOT / "models/v18"


@threadpool_limits.wrap(limits=2)
def main():
    path = v["ev"]["v8"]["TRAIN"]
    ref = json.loads((ROOT / "reports/v8_training.json").read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref["train_sha256"]:
        raise ValueError("Training split changed")
    df = pd.read_csv(path, keep_default_na=False)
    for analyzer, grams in (("char", (2, 5)), ("char_wb", (2, 5))):
        vectorizer = HashingVectorizer(analyzer=analyzer, ngram_range=grams, n_features=2**19,
                                       alternate_sign=False, binary=True, dtype=np.float32)
        x = vectorizer.transform(df.Sentence)
        model = LinearSVC(C=2., dual=True, random_state=42, max_iter=2000)
        model.fit(x, df.Label)
        OUT.mkdir(parents=True, exist_ok=True)
        joblib.dump((vectorizer, model), OUT / f"{analyzer}.joblib")
        print(analyzer, x.shape, flush=True)
        del x


if __name__ == "__main__":
    main()
