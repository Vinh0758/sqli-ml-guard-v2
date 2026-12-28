"""Offline paired retraining of V43 with fixed partition and three SGD seeds."""
import importlib
import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

v = importlib.import_module("201_train_v43")


def clean(frame, blocked):
    d = frame.assign(key=frame.Sentence.map(v.group_key))
    d = d[d.key.ne("") & ~d.key.isin(blocked)]
    return d[d.groupby("key").Label.transform("nunique").eq(1)].drop_duplicates("key")


def compare(y, a, b):
    result = {}
    for name, pred in (("baseline", a), ("v43", b)):
        result[name] = dict(zip(("tn", "fp", "fn", "tp"),
                                np.bincount(2*y+pred, minlength=4).tolist()))
    result["fixed"] = int(((a != y) & (b == y)).sum())
    result["regressed"] = int(((a == y) & (b != y)).sum())
    return result


@threadpool_limits.wrap(limits=2)
def prepare(excluded=None):
    raw = v.ROOT / "data/raw"
    files = dict(train=v.DATA/"v7/train.csv", kaggle=v.DATA/"kaggle_val.csv",
                 weak=raw/"user_dataset/sqli_hard.csv",
                 mendeley=v.ROOT/"data/interim/mendeley_candidates.csv",
                 viquad=raw/"viquad.parquet", banking=raw/"banking77.csv")
    hashes = {k: v.sha(p) for k, p in files.items()}
    prev = json.loads((v.REPORT/"v43_results.json").read_text())
    if hashes["weak"] != prev["source_sha256"] or hashes["train"] != json.loads(
            (v.REPORT/"v8_training.json").read_text())["train_sha256"]:
        raise ValueError("Training input changed")
    train, val, men = [pd.read_csv(files[k], keep_default_na=False)
                       for k in ("train", "kaggle", "mendeley")]
    known = set(train.Sentence.map(v.group_key))
    val_keys = set(val.Sentence.map(v.group_key))
    if known & val_keys:
        raise ValueError("Kaggle overlap")
    payload = pd.read_csv(files["weak"], usecols=["payload"], engine="python",
                          keep_default_na=False).payload
    add, hold = v.partition(payload, known | val_keys | set(men.Sentence.map(v.group_key)))
    if (len(add), len(hold)) != (prev["weak_train"], prev["weak_test"]):
        raise ValueError("V43 split changed")
    blocked = known | val_keys | set(add.key) | set(hold.key)
    men["Label"] = men.source_label.map({"Normal": 0, "Malicious": 1})
    if men.Label.isna().any():
        raise ValueError("Unknown label")
    sources = dict(mendeley=men,
                   viquad=pd.DataFrame(dict(Sentence=pd.read_parquet(
                       files["viquad"], columns=["question"]).question, Label=0)),
                   banking=pd.DataFrame(dict(Sentence=pd.read_csv(
                       files["banking"], keep_default_na=False).text, Label=0)))
    vec = v.HashingVectorizer(analyzer="char", ngram_range=(3, 5), n_features=2**19,
                              dtype=np.float32)

    def features(series):
        return vec.transform(series.map(v.normalize))

    sets = {"kaggle": (features(val.Sentence), val.Label.to_numpy())}
    for name, frame in sources.items():
        d = clean(frame, blocked)
        if name == "mendeley":
            men_keys = d.key.reset_index(drop=True)
        blocked.update(d.key)
        sets[name] = features(d.Sentence), d.Label.to_numpy()
        print(name, len(frame), len(d), flush=True)
    if excluded is not None:
        excluded.update(blocked)
    x, y = features(train.Sentence), train.Label.to_numpy()
    xx = v.vstack([x, features(add.text)])
    yy = np.r_[y, np.ones(len(add), dtype=int)]
    return hashes, sets, men_keys, x, y, xx, yy


@threadpool_limits.wrap(limits=2)
def main():
    hashes, sets, _, x, y, xx, yy = prepare()
    prev = json.loads((v.REPORT/"v43_results.json").read_text())
    weights = np.r_[np.ones(len(y)), np.full(len(yy)-len(y), .5)].astype(np.float32)
    runs = {}
    for seed in (42, 7, 2026):
        preds = []
        for matrix, labels, w in [(x, y, None), (xx, yy, weights)]:
            clf = v.SGDClassifier(loss="log_loss", alpha=1e-5, max_iter=25,
                                  tol=None, random_state=seed)
            clf.fit(matrix, labels, sample_weight=w)
            preds.append({k: clf.predict(m) for k, (m, _) in sets.items()})
        runs[seed] = {k: compare(truth, preds[0][k], preds[1][k])
                      for k, (_, truth) in sets.items()}
        for key in ("baseline", "v43"):
            if seed == 42 and runs[seed]["kaggle"][key] != prev[key]["kaggle"]:
                raise ValueError("V43 reproduction failed")
        print(seed, runs[seed], flush=True)
    (v.REPORT/"v44_results.json").write_text(
        json.dumps(dict(sha256=hashes, runs=runs), indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
