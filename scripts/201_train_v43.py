"""Offline weak-label ablation on grouped text. No event metadata as features."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import vstack
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.model_selection import GroupShuffleSplit
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
shape = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))["shape"]
from sqliguard.dataio import group_key
from sqliguard.normalize import normalize

DATA = ROOT / "data/processed"
REPORT = ROOT / "reports"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def partition(payload, known):
    d = pd.DataFrame({"text": payload})
    d["key"] = d.text.map(group_key)
    d = d.drop_duplicates("key")
    d["shape"] = d.key.map(shape)
    prior = {shape(k) for k in known}
    d = d.loc[d.key.ne("") & ~d["shape"].isin(prior)]
    split = GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42)
    a, b = next(split.split(d, groups=d["shape"]))
    return d.iloc[a], d.iloc[b]


@threadpool_limits.wrap(limits=2)
def main():
    src = ROOT / "data/raw/user_dataset/sqli_hard.csv"
    ref = json.loads((REPORT / "v43_inventory.json").read_text())
    base = DATA / "v7/train.csv"
    if sha(src) != ref["sha256"] or sha(base) != json.loads(
            (REPORT / "v8_training.json").read_text())["train_sha256"]:
        raise ValueError("Data changed")
    train = pd.read_csv(base, keep_default_na=False)
    val = pd.read_csv(DATA / "kaggle_val.csv", keep_default_na=False)
    known = set(train.Sentence.map(group_key))
    if known.intersection(val.Sentence.map(group_key)):
        raise ValueError("Kaggle overlap")
    known.update(val.Sentence.map(group_key))
    known.update(pd.read_csv(ROOT / "data/interim/mendeley_candidates.csv",
                             keep_default_na=False).Sentence.map(group_key))
    payload = pd.read_csv(src, usecols=["payload"], keep_default_na=False, engine="python").payload
    if sum(ref["overlap"][s] for s in ref["overlap"] if s not in
           {"base", "kaggle_val", "kaggle_fit", "kaggle_tune", "mendeley_fit", "mendeley_tune"}):
        raise ValueError("Review additional overlap")
    add, test = partition(payload, known)
    out = dict(weak_train=len(add), weak_test=len(test), train_shapes=add["shape"].nunique(),
               test_shapes=test["shape"].nunique(), source_sha256=ref["sha256"])
    print(out, flush=True)
    vec = HashingVectorizer(analyzer="char", ngram_range=(3, 5), n_features=2**19, dtype=np.float32)
    def features(text):
        return vec.transform(text.map(normalize))
    x = features(train.Sentence)
    extra = features(add.text)
    sets = {"kaggle": (features(val.Sentence), val.Label.to_numpy()),
            "weak": (features(test.text), np.ones(len(test), dtype=int))}
    y = train.Label.to_numpy()
    for name in ("baseline", "v43"):
        clf = SGDClassifier(loss="log_loss", alpha=1e-5, max_iter=25, tol=None, random_state=42)
        if name == "baseline":
            clf.fit(x, y)
        else:
            clf.fit(vstack([x, extra]), np.r_[y, np.ones(len(add), dtype=int)],
                    sample_weight=np.r_[np.ones(len(y)), np.full(len(add), .5)].astype(np.float32))
        out[name] = {}
        for key, (matrix, truth) in sets.items():
            p = clf.predict(matrix)
            tn, fp, fn, tp = np.bincount(2*truth+p, minlength=4).tolist()
            out[name][key] = dict(tp=tp, fn=fn, fp=fp, tn=tn)
        print(name, out[name], flush=True)
    path = ROOT / "models/v43/text.joblib"
    path.parent.mkdir(exist_ok=True, parents=True)
    joblib.dump(dict(vectorizer=vec, classifier=clf, preprocessing="sqliguard.normalize.normalize"), path)
    out["model_sha256"] = sha(path)
    (REPORT / "v43_results.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
