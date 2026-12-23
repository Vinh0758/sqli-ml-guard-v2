"""Train an IDF-weighted character SVM and lock its threshold on development."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
v18 = runpy.run_path(str(ROOT / "scripts/135_train_v18.py"))
cache = runpy.run_path(str(ROOT / "scripts/160_scores_v26.py"))
from sqliguard.stack28 import cutoff

OUT = ROOT / "models/v29"


def scores(model, rows):
    fields = [t for a, _ in rows for t in a]
    starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
    return np.maximum.reduceat(model.decision_function(fields), starts)


@threadpool_limits.wrap(limits=2)
def main():
    path = v18["v"]["ev"]["v8"]["TRAIN"]
    ref = json.loads((ROOT / "reports/v8_training.json").read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref["train_sha256"]:
        raise ValueError("Unexpected train")
    df = pd.read_csv(path, keep_default_na=False)
    model = make_pipeline(
        HashingVectorizer(analyzer="char", ngram_range=(2, 5), norm=None,
                          n_features=2**19, alternate_sign=False, dtype=np.float32),
        TfidfTransformer(sublinear_tf=True),
        LinearSVC(C=2., dual=True, random_state=42, max_iter=2000))
    model.fit(df.Sentence, df.Label)
    _, dev = next(cache["datasets"]())
    p = scores(model, dev)
    y = np.array([label for _, label in dev])
    threshold = cutoff(p, y, 6)
    OUT.mkdir(parents=True, exist_ok=True)
    artifact = OUT / "svm.joblib"
    joblib.dump(model, artifact)
    report = dict(train_sha256=ref["train_sha256"], n=len(df), threshold=threshold,
                  sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
                  tp=int(sum(p[y == 1] >= threshold)), fp=int(sum(p[y == 0] >= threshold)))
    print(report)
    (ROOT / "reports/v29_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
