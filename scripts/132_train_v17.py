"""Learn a complementary structural classifier on the original training split."""
import hashlib
import json
from pathlib import Path
import re
import runpy

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
base = runpy.run_path(str(ROOT / "scripts/126_train_v14.py"))
v = base["v"]
OUT = ROOT / "models/v17"
PATTERNS = [re.compile(p) for p in (r"[a-zA-Z]+", r"\d+", r"\s+", r"[^\w\s]+", r"[^\x00-\x7f]+")]


def features(texts):
    def row(t):
        counts = [len(t), len(set(t)), sum(c.isupper() for c in t)]
        for pattern in PATTERNS:
            runs = pattern.findall(t)
            lengths = list(map(len, runs))
            counts.extend([len(runs), len(set(runs)), sum(lengths), max(lengths, default=0)])
        counts.extend(t.count(c) for c in "'\"%+()=<>!*/-.,:;_&|#")
        return counts
    return np.asarray([row(t) for t in texts], dtype=np.float32)


@threadpool_limits.wrap(limits=2)
def main():
    path = v["ev"]["v8"]["TRAIN"]
    ref = json.loads((ROOT / "reports/v8_training.json").read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref["train_sha256"]:
        raise ValueError("Training split changed")
    df = pd.read_csv(path, keep_default_na=False)
    x, y = features(df.Sentence), df.Label.to_numpy()
    OUT.mkdir(parents=True, exist_ok=True)
    for leaves in (7, 31, 63):
        model = HistGradientBoostingClassifier(max_leaf_nodes=leaves, max_iter=140,
            early_stopping=False, l2_regularization=2, random_state=42)
        model.fit(x, y)
        joblib.dump(model, OUT / f"{leaves}.joblib")
        print(leaves, len(y), flush=True)


if __name__ == "__main__":
    main()
