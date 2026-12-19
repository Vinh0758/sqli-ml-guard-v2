"""Compare fixed routing bands without changing deployed settings."""
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import joblib
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.baseline import evaluate
from sqliguard.cascade import Cascade
from sqliguard.charcnn import encode, load_checkpoint, predict
from sqliguard.dataio import group_key
from sqliguard.split import split_kaggle


def read(name):
    return pd.read_csv(ROOT / "data" / name, keep_default_na=False, dtype={"Sentence": str})


def benchmark(fn, texts, expected):
    for text in texts[:20]:
        fn(text)
    times = []
    for i in np.random.default_rng(42).permutation(len(texts)):
        start = perf_counter_ns()
        value = fn(texts[i])
        times.append((perf_counter_ns() - start) / 1e6)
        if value != expected[i]:
            raise ValueError("Single and batch decisions disagree")
    return dict(zip(("p50", "p95"), np.percentile(times, [50, 95]).tolist()))


def main():
    torch.set_num_threads(2)
    parts, split = split_kaggle(read("interim/kaggle_clean.csv"))
    for name, part in parts.items():
        pd.testing.assert_frame_equal(part.reset_index(drop=True),
                                      read(f"processed/kaggle_{name}.csv"))
    val = parts["val"]
    keys = val.Sentence.map(group_key)
    texts = val.Sentence.tolist()
    y = val.Label.to_numpy()
    lr, svm = [joblib.load(ROOT / f"models/kaggle_{k}.joblib") for k in ("lr", "svm")]
    cnn, vocab = load_checkpoint(ROOT / "models/kaggle_charcnn.pt")
    report = {"split": split, "bootstrap_groups": 2000, "seed": 42,
              "latency": "ms per input, CPU, 20 warmups, one shuffled pass, no HTTP"}
    first = lr.predict(texts)
    for name, clf in [("lr", lr), ("svm", svm)]:
        pred = clf.predict(texts)
        report[name] = dict(metrics=evaluate(y, pred, keys),
                            ms=benchmark(lambda s: clf.predict([s])[0], texts, pred))

    def neural(batch):
        return predict(cnn, [encode(s, vocab) for s in batch])[0].ge(.5).long().numpy()

    pred = neural(texts)
    report["cnn"] = dict(metrics=evaluate(y, pred, keys),
                         ms=benchmark(lambda s: neural([s])[0], texts, pred))
    for low, high in [(.1, .9), (.2, .8), (.3, .7)]:
        cascade = Cascade(lr, cnn, vocab, low, high)
        results = cascade.classify(texts)
        decisions = np.array([r.label for r in results])
        routed = np.array([r.source == "cnn" for r in results])
        np.testing.assert_array_equal(decisions, np.where(routed, pred, first))
        report[f"cascade_{low}_{high}"] = dict(
            cnn_calls=int(routed.sum()), fixed=int(((first != y) & (decisions == y)).sum()),
            introduced=int(((first == y) & (decisions != y)).sum()),
            metrics=evaluate(y, decisions, keys),
            ms=benchmark(lambda s: cascade.classify([s])[0].label, texts, decisions))
    for name, item in report.items():
        if isinstance(item, dict) and "metrics" in item:
            m = item["metrics"]
            print(name, item.get("cnn_calls"), m["fp"], m["fn"], m["f1"], item["ms"])
    (ROOT / "reports/kaggle_cascade.json").write_text(json.dumps(report, indent=2)+"\n", "utf8")


if __name__ == "__main__":
    main()
